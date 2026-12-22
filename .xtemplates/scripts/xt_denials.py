"""Sổ từ chối của bộ phân loại Auto (T-5261, D-721): hook `PermissionDenied` ghi mỗi lần một dòng siêu dữ liệu vào
`.autopilot/denials.jsonl` (Git bỏ qua). Chỉ quan sát: không bao giờ in `retry`, không chặn, mọi lỗi nuốt (fail-open).
Không lưu nguyên `tool_input` (lệnh bị chặn dễ chứa bí mật): chỉ tên chương trình và lệnh con đã che, cùng băm của lời
gọi. Số đếm là ước lượng chặn trên: sổ không thấy lần gọi được cho qua nên không biết chuỗi liên tiếp thật."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any

Doc = dict[str, Any]
SCHEMA = 1
FILE = "denials.jsonl"
LABEL_RE = re.compile(r"\[([^\[\]\n]{1,80})\]")  # nhãn đầu tiên trong `[...]` của lý do
UNAVAILABLE = "Classifier unavailable"
ASSIGN_RE = re.compile(r"\A[A-Za-z_][A-Za-z0-9_]*=")
SUBCMD_RE = re.compile(r"\A[a-z][a-z0-9-]{0,24}\Z")  # dạng lệnh con (`push`, `pr`, `s3`); khác → chỉ tên
# Stop hook đếm theo phiên hiện tại (cả hai ngưỡng hộp thoại của Auto tính trong phiên, không theo sổ cộng dồn mọi phiên):
REMIND_SESSION = 3  # nhắc từ 3 lần (ngưỡng hộp thoại: 3 liên tiếp; số của sổ là chặn trên của chuỗi liên tiếp)
REMIND_TOTAL = 20  # từ 20 lần lời nhắc nói rõ đã chạm ngưỡng 20 cộng dồn trong phiên
SCAN_CAP = 5000  # chỉ đọc 5000 dòng cuối của sổ


def _text(value: object, cap: int = 200) -> str:
    return value[:cap] if isinstance(value, str) else ""


def kind_of(reason: str) -> tuple[str, str]:
    """(loại, nhãn): `unavailable` khi bộ phân loại không chạy; `verdict` khi lý do có nhãn `[...]`; còn lại `no_verdict`."""
    if UNAVAILABLE in reason:
        return "unavailable", ""
    hit = LABEL_RE.search(reason)
    return ("verdict", hit.group(1).strip()) if hit else ("no_verdict", "")


def program_of(core: ModuleType, tool: str, tool_input: object) -> str:
    """Tên chương trình và lệnh con của lệnh Bash (bỏ gán biến đầu lệnh), đã che bí mật; tool khác → rỗng."""
    cmd = tool_input.get("command") if isinstance(tool_input, dict) else None
    if tool != "Bash" or not isinstance(cmd, str):
        return ""
    try:
        words = shlex.split(cmd.split("\n", 1)[0], comments=True)
    except ValueError:
        words = cmd.split()
    words = [w for w in words if not ASSIGN_RE.match(w)][:2]
    if not words:
        return ""
    name = str(core.redact(Path(words[0]).name))[:80]
    sub = words[1] if len(words) == 2 else ""
    return f"{name} {sub}" if _subcommand(core, sub) else name


def _subcommand(core: ModuleType, word: str) -> bool:
    """Từ thứ hai chỉ giữ khi có dạng lệnh con và không giống bí mật: bí mật trần (`sshpass <pw>`, `echo <pw> | sudo -S`)
    không có tiền tố mà `redact` nhận ra. Chữ số trong từ dài hơn 6 ký tự coi là bí mật (giữ `s3`, `ec2`, `k8s`)."""
    if not SUBCMD_RE.match(word) or core.redact(word) != word:
        return False
    return len(word) <= 6 or not any(c.isdigit() for c in word)


def digest(tool: str, tool_input: object) -> str:
    """Băm (16 ký tự hex) của tên tool và đầu vào — nhận ra lần thử lặp mà không lưu nội dung."""
    try:
        raw = json.dumps([tool, tool_input], sort_keys=True, ensure_ascii=False, default=str)
    except (ValueError, RecursionError):
        raw = repr(tool)
    return hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest()[:16]


def build(core: ModuleType, payload: Doc, at: str) -> Doc:
    """Bản ghi một lần từ chối từ payload `PermissionDenied` (hooks: `tool_name`, `tool_input`, `reason`, `session_id`,
    `agent_id`/`agent_type` khi trong subagent, `permission_mode`)."""
    tool = _text(payload.get("tool_name"), 120) or "?"
    kind, label = kind_of(_text(payload.get("reason"), 2000))
    agent = _text(payload.get("agent_id"), 80)
    return {
        "schema": SCHEMA,
        "at": at,
        "session": _text(payload.get("session_id"), 80),
        "agent": agent or "main",
        "agent_type": _text(payload.get("agent_type"), 80),
        "mode": _text(payload.get("permission_mode"), 40),
        "tool": tool,
        "kind": kind,
        "label": str(core.redact(label)),
        "program": program_of(core, tool, payload.get("tool_input")),
        "digest": digest(tool, payload.get("tool_input")),
    }


def record(core: ModuleType, base: Path, payload_text: str) -> None:
    """Ghi một dòng; payload rỗng, không phải object JSON, lỗi I/O hay lỗi mã hoá → bỏ qua (hook luôn exit 0, không in
    gì). Ghi `ensure_ascii` để surrogate lẻ trong payload vẫn thành dòng UTF-8 hợp lệ."""
    if not payload_text.strip():
        return
    try:
        payload = json.loads(payload_text)
    except (ValueError, RecursionError):
        return
    if not isinstance(payload, dict):
        return
    try:
        (base / ".autopilot").mkdir(exist_ok=True)
        line = json.dumps(build(core, payload, core.now_iso()), ensure_ascii=True, sort_keys=True)
        core._append_line(base, FILE, line)
    except (OSError, ValueError):  # ValueError: UnicodeEncodeError khi lớp ghi gặp ký tự không mã hoá được
        return


def read(base: Path) -> list[Doc]:
    """Các bản ghi hợp lệ của sổ (tối đa `SCAN_CAP` dòng cuối); thiếu/hỏng → rỗng."""
    try:
        lines = (base / ".autopilot" / FILE).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    rows = []
    for line in lines[-SCAN_CAP:]:
        try:
            row = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if isinstance(row, dict) and row.get("schema") == SCHEMA:
            rows.append(row)
    return rows


def summary(base: Path, session: str = "") -> Doc:
    """Tổng của sổ, số của phiên (`session`, mặc định phiên của dòng cuối) — chặn trên của chuỗi liên tiếp — và số theo
    nhãn. Không có `remaining`: ngưỡng thật đếm cả lần cho qua mà sổ không thấy."""
    rows = read(base)
    cur = session or (str(rows[-1].get("session") or "") if rows else "")
    labels: dict[str, int] = {}
    for row in rows:
        key = str(row.get("label") or row.get("kind") or "?")
        labels[key] = labels.get(key, 0) + 1
    in_session = [r for r in rows if cur and r.get("session") == cur]
    return {
        "total": len(rows),
        "session": cur,
        "session_total": len(in_session),
        "subagent_total": sum(1 for r in in_session if r.get("agent") != "main"),
        "labels": dict(sorted(labels.items(), key=lambda kv: (-kv[1], kv[0]))),
        "last_at": rows[-1].get("at") if rows else None,
        "upper_bound": True,
    }


def status_notes(base: Path, session: str = "") -> list[str]:
    """Một dòng cho `loop status`; sổ rỗng → không dòng."""
    s = summary(base, session)
    if not s["total"]:
        return []
    top = ", ".join(f"{k} ×{v}" for k, v in list(s["labels"].items())[:3])
    return [
        f"bộ phân loại Auto đã từ chối {s['total']} lần (phiên này ≤ {s['session_total']}, subagent "
        f"{s['subagent_total']}; ước lượng chặn trên, gần nhất {s['last_at']}): {top}"
    ]


def stop_reminder(base: Path, session: str = "") -> str:
    """Lời nhắc (có dấu cách đầu, nối sau lý do của Stop hook) khi phiên này có ≥ `REMIND_SESSION` lần bị chặn; rỗng khi
    chưa. Chỉ đếm phiên: lần chặn của phiên cũ không làm phiên mới bị nhắc."""
    n = summary(base, session)["session_total"]
    if n < REMIND_SESSION:
        return ""
    risk = (
        f"đã chạm ngưỡng {REMIND_TOTAL} lần cộng dồn trong phiên, Auto có thể đang treo ở hộp thoại"
        if n >= REMIND_TOTAL
        else f"Auto có thể treo ở hộp thoại sau {REMIND_SESSION} lần liên tiếp hoặc {REMIND_TOTAL} lần cộng dồn trong phiên"
    )
    return (
        f" ⚠ bộ phân loại Auto đã từ chối {n} lần trong phiên này — bị chặn là kết luận (LOOP-STOP-025): không thử biến "
        f"thể, `loop defer`/`loop block`; {risk}."
    )


def _events(text: str) -> list[Doc]:
    """Các dòng JSON-object của đầu ra stream-json; dòng hỏng/không phải object bị bỏ qua."""
    out = []
    for line in text.splitlines():
        try:
            ev = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if isinstance(ev, dict):
            out.append(ev)
    return out


def stream_denials(text: str) -> list[Doc]:
    """Từ chối quyền trong đầu ra stream-json của `claude -p` (T-5264): sự kiện `result` có `permission_denials`. Chỉ để
    giải thích lý do dừng, không quyết tiến triển."""
    found: list[Doc] = []
    for ev in _events(text):
        items = ev.get("permission_denials") if ev.get("type") == "result" else None
        if isinstance(items, list):
            found.extend(d for d in items if isinstance(d, dict))
    return found


def stream_result(text: str) -> str:
    """Lời kết của agent (`result` của sự kiện `result` cuối); không có → rỗng."""
    out = ""
    for ev in _events(text):
        if ev.get("type") == "result" and isinstance(ev.get("result"), str):
            out = str(ev["result"])
    return out


def _run_tag() -> str:
    """Nhãn phiên của một lần `loop run` (theo pid): các từ chối của lần chạy này gom dưới nhãn đó trong sổ."""
    return f"loop-run-{os.getpid()}"


def stall_note(base: Path) -> str:
    """Dòng (có xuống dòng) giải thích khi `loop run` dừng vì không tiến triển mà agent bị từ chối quyền; không có → rỗng."""
    rows = [r for r in read(base) if r.get("session") == _run_tag()]
    if not rows:
        return ""
    names = ", ".join(sorted({str(r.get("tool", "?")) for r in rows}))
    return f"  ⚠ bộ phân loại/quyền đã từ chối {len(rows)} lần ({names}) — bị chặn là kết luận (LOOP-STOP-025)\n"


def run_turn(core: ModuleType, cmd: list[str], base: Path, timeout: float | None) -> bool:
    """Một lượt `claude -p` ở stream-json: in lời kết, ghi mỗi từ chối vào sổ dưới nhãn của lần chạy. Trả True để nơi
    gọi biết lượt đã chạy (stub khi thiếu module trả None → nơi gọi tự chạy agent; AUD-HAR-733). Quá giờ: phần đầu ra đã
    nhận vẫn được xử lý rồi ném lại `TimeoutExpired` cho nơi gọi (AUD-HAR-732) — sự kiện `result` thường chưa tới nên
    thường không còn gì; từ chối giữa lượt do hook `PermissionDenied` ghi."""
    try:
        proc = subprocess.run(
            cmd, cwd=base, timeout=timeout, check=False, stdout=subprocess.PIPE, text=True, errors="replace"
        )
    except subprocess.TimeoutExpired as exc:
        _finish(core, base, _partial(exc.stdout))
        raise
    _finish(core, base, proc.stdout)
    return True


def _partial(raw: object) -> str:
    """Đầu ra dở của `TimeoutExpired` (POSIX: bytes chưa giải mã dù `text=True`; Windows: chuỗi; chưa có gì: None)."""
    if isinstance(raw, bytes):
        return raw.decode("utf-8", "replace")
    return raw if isinstance(raw, str) else ""


def _finish(core: ModuleType, base: Path, out: str) -> None:
    """In lời kết (nếu có) và ghi mỗi từ chối của đầu ra stream-json vào sổ dưới nhãn của lần chạy."""
    if text := stream_result(out):
        print(text, flush=True)
    for d in stream_denials(out):
        record(core, base, json.dumps({**d, "reason": "permission_denials (loop run)", "session_id": _run_tag()}))
