"""Chờ việc nền trong vòng autopilot (ADR-0120, D-671): `xt.py loop wait` và lượt Stop được cho dừng khi chờ.

Stop hook chặn mọi lượt dừng khi verdict còn `continue`/`verify` và tăng `iterations`, nên phiên dừng để CHỜ CI,
subagent hay `merge-watch` tốn một vòng và một lượt model rỗng. `loop wait --reason …` ghi khoá `wait` vào state;
lượt Stop kế (kể cả lượt do chính Stop hook kích — D-677) được cho dừng, không tính vòng, khi khoá còn hạn, tiến trình `--pid`
(nếu khai) còn sống và chưa vượt `max_waits` lần cho dừng mỗi vòng. Lệnh tiến triển (`PROGRESS_CMDS`: record, decide, decide-prod,
defer, block, resolve, unblock, resume, verify, stop) xoá khoá. `core` là module `xt` (state, khoá, giờ), truyền vào để không import vòng.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import os
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Optional

Doc = dict[str, Any]
Handler = Callable[[argparse.Namespace, Path], int]
TTL_DEFAULT = 900  # giây; cũng là trần khi không khai `--pid`
TTL_HARD = 3600  # trần cứng khi có `--pid`
MAX_WAITS_DEFAULT = 60  # số lần cho dừng chờ mỗi vòng — đề xuất, chưa đo (D-671)
PROGRESS_CMDS = ("record", "decide", "decide-prod", "defer", "block", "resolve", "unblock", "resume", "verify", "stop")
POSIX = os.name == "posix"  # `os.kill(pid, 0)` chỉ là phép thử trên POSIX; Windows coi như không kiểm được


def _now() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0)


def alive(pid: int) -> bool:
    """Tiến trình `pid` còn sống: `os.kill(pid, 0)` không lỗi hoặc chỉ thiếu quyền. pid ≤ 0 (nhóm tiến trình) → False."""
    if not POSIX or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except (OSError, OverflowError):
        return False
    return True


def add_parser(sub: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    p = sub.add_parser("wait", help="cho Stop hook để phiên dừng khi chờ việc nền, không tính vòng (ADR-0120)")
    p.add_argument("--reason", metavar="TEXT", help="đang chờ gì (CI #N, subagent, merge-watch)")
    p.add_argument("--pid", type=int, help="tiến trình nền phải còn sống; chết → khoá hết hiệu lực")
    p.add_argument("--ttl", type=int, default=TTL_DEFAULT, help=f"giây, mặc định {TTL_DEFAULT}; trần {TTL_HARD}")
    p.add_argument("--clear", action="store_true", help="xoá khoá chờ")


def handler(core: ModuleType, cmd: str) -> Optional[Handler]:
    """Hàm xử lý `loop <cmd>`: `wait` → `command`; lệnh tiến triển → xoá khoá rồi chạy lệnh gốc; còn lại → bảng gốc."""
    base: Optional[Handler] = core.LOOP_HANDLERS.get(cmd)
    if cmd == "wait":
        return lambda args, root: command(core, args, root)
    if cmd not in PROGRESS_CMDS or base is None:
        return base
    inner: Handler = base

    def run(args: argparse.Namespace, root: Path) -> int:
        clear(core, core.project_dir())  # khoá nằm ở gốc Stop hook đọc, không ở worktree của cwd
        return inner(args, root)

    return run


def clear(core: ModuleType, root: Path) -> None:
    """Xoá khoá `wait` nếu có; không có state/khoá → không ghi. Lỗi khoá/I/O chỉ cảnh báo: lệnh tiến triển vẫn chạy."""
    if "wait" not in (core.read_state(root) or {}):
        return
    try:
        core.update_loop_state(root, lambda cur: cur if cur.pop("wait", None) is not None else None)
    except OSError as exc:
        print(f"⚠ không xoá được khoá chờ: {type(exc).__name__}: {exc}", file=sys.stderr)


def _ttl(args: argparse.Namespace) -> tuple[int, str]:
    """TTL sau khi kẹp và ghi chú kẹp ('' khi giữ nguyên)."""
    cap = TTL_HARD if args.pid is not None else TTL_DEFAULT
    ttl = min(args.ttl, cap)
    return ttl, (f" (--ttl {args.ttl} kẹp về {cap})" if ttl != args.ttl else "")


def _problem(args: argparse.Namespace, st: Optional[Doc]) -> str:
    """Lý do từ chối `loop wait`; '' = hợp lệ."""
    if not st or not st.get("active"):
        return "vòng autopilot không chạy — không có gì để chờ"
    if not (args.reason or "").strip():
        return "thiếu --reason (đang chờ gì)"
    if args.ttl <= 0:
        return "--ttl phải > 0"
    if args.pid is not None and not alive(args.pid):
        return f"--pid {args.pid} không phải tiến trình đang sống"
    used, cap = int(st.get("waits_granted") or 0), int(st.get("max_waits") or MAX_WAITS_DEFAULT)
    return f"vòng đã dùng {used}/{cap} lần cho dừng chờ — làm tiếp hoặc `loop defer`" if used >= cap else ""


def command(core: ModuleType, args: argparse.Namespace, root: Path) -> int:
    if args.clear:
        clear(core, root)
        print("✓ đã xoá khoá chờ")
        return 0
    why = _problem(args, core.read_state(root))
    if why:
        print(f"✗ loop wait: {why}", file=sys.stderr)
        return 2
    ttl, note = _ttl(args)
    now = _now()
    until = (now + _dt.timedelta(seconds=ttl)).isoformat()
    wait: Doc = {"reason": args.reason.strip(), "since": now.isoformat(), "until": until}
    if args.pid is not None:
        wait["pid"] = args.pid
    try:
        new = core.update_loop_state(root, lambda cur: {**cur, "wait": wait} if cur.get("active") else None)
    except OSError as exc:
        print(f"✗ loop wait: không ghi được state: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    if not new or new.get("wait") != wait:
        print("✗ loop wait: vòng vừa dừng — không ghi khoá", file=sys.stderr)
        return 2
    print(f"✓ chờ tới {wait['until']}{note}: {wait['reason']} — Stop hook cho dừng, không tính vòng")
    return 0


def _invalid(wait: Any, st: Doc) -> str:
    """Lý do khoá chờ không còn hiệu lực ở lượt Stop này; '' = cho dừng."""
    if not isinstance(wait, dict):
        return "khoá chờ hỏng"
    try:
        until = _dt.datetime.fromisoformat(str(wait.get("until")))
    except ValueError:
        return "khoá chờ hỏng"
    if until.tzinfo is None or _now() >= until:
        return f"khoá chờ hết hạn ({wait.get('until')})"
    pid = wait.get("pid")
    if pid is not None and (type(pid) is not int or not alive(pid)):
        return f"tiến trình chờ {pid} đã kết thúc"
    used, cap = int(st.get("waits_granted") or 0), int(st.get("max_waits") or MAX_WAITS_DEFAULT)
    return f"đã cho dừng chờ {used}/{cap} lần trong vòng" if used >= cap else ""


def grant(core: ModuleType, base: Path) -> bool:
    """Stop hook, verdict `continue`/`verify`: True → cho dừng, không tăng `iterations`, đếm `waits_granted`. Khoá hết
    hiệu lực → xoá, False (hook chặn như cũ). Lỗi khoá/I/O → False: đường chặn thường tự fail-open. Không xét
    `stop_hook_active` (D-677): trong vòng một phiên gần như mọi lượt Stop là lượt do hook kích; hạn, pid và
    `max_waits` đủ chặn vòng vô hạn."""
    st = core.read_state(base) or {}
    if "wait" not in st or not st.get("active"):
        return False
    verdict: list[str] = []

    def apply(cur: Doc) -> Optional[Doc]:
        if not cur.get("active") or "wait" not in cur:
            return None
        why = _invalid(cur["wait"], cur)
        verdict.append(why)
        if why:
            cur.pop("wait")
        else:
            cur["waits_granted"] = int(cur.get("waits_granted") or 0) + 1
        return cur

    try:
        new = core.update_state(base, apply)
    except OSError:
        return False
    if not verdict:
        return False
    line = f"bỏ khoá chờ: {verdict[0]}" if verdict[0] else f"cho dừng chờ ({new['waits_granted']}): {new['wait']}"
    with contextlib.suppress(OSError):
        core._append_line(base, core.STOP_LOG_FILE, f"{core.now_iso()} {line}")
    return not verdict[0]
