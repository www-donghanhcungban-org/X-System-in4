"""`xt.py tmp-clean` (D-729): dọn thư mục tạm theo tiền tố của CHÍNH dự án, thay cho `rm -rf /tmp/...` mà settings cấm.

Chỉ xét con trực tiếp của thư mục tạm (`tempfile.gettempdir()`) có tên bắt đầu bằng tiền tố (`tmp_prefix` ở xt.yaml,
mặc định `xt-`; dạng `^[a-z][a-z0-9]*-$`). CLI từ chối `--prefix` khác tiền tố của dự án: dự án nào chỉ xoá mục của
dự án đó. Chỉ xoá mục cùng chủ, cũ hơn ngưỡng (mtime mới nhất trong cả cây, không chỉ của gốc), realpath còn trong thư
mục tạm; symlink bị `unlink` chính nó, không bao giờ đi theo. Lỗi xoá một mục được ghi lại, lệnh vẫn chạy tiếp rồi exit 1 nếu còn mục lỗi (exit 2: tiền tố sai/chưa khai;
dự án đích có `.xtemplates/` phải khai `tmp_prefix`). Thư mục con cùng chủ thiếu u+rwx được chmod trước khi xoá.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import stat
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Optional

PREFIX_DEFAULT = "xt-"
PREFIX_RE = re.compile(r"[a-z][a-z0-9]*-")
MIN_AGE_DEFAULT = 60  # phút
CONFIG_KEY = "tmp_prefix"
# Tiền tố quá chung — công cụ/hệ thống khác cũng dùng, dọn theo nó dễ xoá của người khác (chủ dự án, D-729):
GENERIC = frozenset(
    "tmp temp test tests claude pip py python node npm go user cache build systemd snap ssh vscode".split()
)


@dataclass
class Report:
    removed: list[str] = field(default_factory=list)
    freed: int = 0
    skipped: list[tuple[str, str]] = field(default_factory=list)
    errors: list[tuple[str, str]] = field(default_factory=list)


def prefix_error(prefix: str) -> str:
    """Lý do tiền tố bị từ chối, rỗng khi hợp lệ: đúng dạng, thân ≥ 2 ký tự, không thuộc danh sách quá chung."""
    if not PREFIX_RE.fullmatch(prefix):
        return f"tiền tố {prefix!r} không hợp lệ — cần dạng ^[a-z][a-z0-9]*-$ (ví dụ `xt-`)"
    if len(prefix) < 3 or prefix[:-1] in GENERIC:
        return f"tiền tố {prefix!r} quá chung — đặt tiền tố riêng của dự án (ví dụ `xw-`)"
    return ""


def _tree(path: Path, st: os.stat_result) -> tuple[float, int]:
    """(mtime mới nhất, tổng byte) của `path` và mọi con, theo `lstat` — không đi theo symlink."""
    newest, size = st.st_mtime, st.st_size
    if not stat.S_ISDIR(st.st_mode):
        return newest, size
    for root, dirs, files in os.walk(path):
        for name in dirs + files:
            try:
                child = os.lstat(os.path.join(root, name))
            except OSError:
                continue
            newest, size = max(newest, child.st_mtime), size + child.st_size
    return newest, size


def _verdict(path: Path, st: os.stat_result, real_base: str, cutoff: float) -> tuple[str, int]:
    """(lý do bỏ qua hoặc rỗng, byte) cho một mục con trực tiếp."""
    if st.st_uid != os.getuid():
        return "khác chủ", 0
    if stat.S_ISLNK(st.st_mode):
        return ("", 0) if st.st_mtime <= cutoff else ("mới hơn ngưỡng", 0)
    real = os.path.realpath(path)
    if os.path.dirname(real) != real_base:
        return "realpath rời thư mục tạm", 0
    newest, size = _tree(path, st)
    return ("", size) if newest <= cutoff else ("mới hơn ngưỡng", 0)


def _unlock(path: Path) -> None:
    """Thêm u+rwx cho mọi thư mục CÙNG CHỦ trong cây (cache module Go quyền 555...) để `rmtree` xoá được; không theo symlink."""
    stack = [str(path)]
    while stack:
        cur = stack.pop()
        st = os.lstat(cur)
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
            continue
        if stat.S_IMODE(st.st_mode) & 0o700 != 0o700:
            os.chmod(cur, stat.S_IMODE(st.st_mode) | 0o700)
        with os.scandir(cur) as entries:
            stack.extend(e.path for e in entries if e.is_dir(follow_symlinks=False))


def _remove(path: Path, st: os.stat_result) -> None:
    if stat.S_ISDIR(st.st_mode):
        _unlock(path)
        shutil.rmtree(path)  # rmtree tự từ chối symlink ở gốc và không đi theo symlink bên trong
    else:
        os.unlink(path)


def clean(
    base: Path, prefix: str, min_age_minutes: int, dry_run: bool, now: Optional[Callable[[], float]] = None
) -> Report:
    """Dọn con trực tiếp của `base` theo `prefix`; `base` tách riêng để test không đụng thư mục tạm thật."""
    report, cutoff = Report(), (now or time.time)() - min_age_minutes * 60
    real_base = os.path.realpath(base)
    for path in sorted(Path(base).iterdir()):
        if not path.name.startswith(prefix):
            continue
        try:
            st = os.lstat(path)
            reason, size = _verdict(path, st, real_base, cutoff)
            if reason:
                report.skipped.append((path.name, reason))
                continue
            if not dry_run:
                _remove(path, st)
        except OSError as exc:
            report.errors.append((path.name, f"{type(exc).__name__}: {exc}"))
            continue
        report.removed.append(path.name)
        report.freed += size
    return report


def _human(n: int) -> str:
    size, units = float(n), ["KiB", "MiB", "GiB"]
    if n < 1024:
        return f"{n} B"
    while units:
        size /= 1024
        unit = units.pop(0)
        if size < 1024:
            break
    return f"{size:.1f} {unit}"


def _printable(text: str) -> str:
    """Tên tệp Unix có thể chứa byte không giải mã được (surrogate): in dạng `\\udcff` thay vì văng UnicodeEncodeError."""
    return text.encode("utf-8", "backslashreplace").decode("utf-8")


def render(report: Report, base: Path, prefix: str, dry_run: bool) -> str:
    verb = "sẽ xoá" if dry_run else "đã xoá"
    lines = [f"tmp-clean {base}/{prefix}*: {verb} {len(report.removed)} mục, {_human(report.freed)}"]
    lines += [f"  - {name}" for name in report.removed]
    lines += [f"  bỏ qua {name}: {why}" for name, why in report.skipped]
    lines += [f"  lỗi {name}: {why}" for name, why in report.errors]
    return _printable("\n".join(lines))


def _nonneg(raw: str) -> int:
    value = int(raw)
    if value < 0:
        raise argparse.ArgumentTypeError("cần số phút ≥ 0")
    return value


def project_prefix(core: ModuleType) -> str:
    """Tiền tố của dự án: `tmp_prefix` ở xt.yaml. Vắng/rỗng → `xt-` CHỈ ở repo khung; dự án đích (có `.xtemplates/`)
    → rỗng, tức chưa khai: `xt-` là tiền tố của chính khung nên không tự dọn thay dự án (AUD-HAR-725)."""
    root = core.project_dir()
    declared = str(core._xt_keys(root).get(CONFIG_KEY) or "")
    return declared or ("" if (Path(root) / ".xtemplates").exists() else PREFIX_DEFAULT)


def config_error(keys: dict[str, str]) -> str:
    """Cho `doctor`: `tmp_prefix` đã khai ở xt.yaml mà không hợp lệ/quá chung → lời cảnh báo; vắng/rỗng → rỗng."""
    raw = keys.get(CONFIG_KEY) or ""
    return f"{CONFIG_KEY}: {prefix_error(raw)} — `tmp-clean` từ chối chạy" if raw and prefix_error(raw) else ""


def command(core: ModuleType, args: argparse.Namespace, base: Optional[Path] = None) -> int:
    own = project_prefix(core)
    if not own:
        print(
            f"✗ chưa khai `{CONFIG_KEY}` ở xt.yaml — đặt tiền tố riêng (vd `xw-`; `xt-` là của khung)", file=sys.stderr
        )
        return 2
    prefix = own if args.prefix is None else args.prefix
    err = prefix_error(prefix) or (
        f"tiền tố {prefix!r} không phải của dự án này ({CONFIG_KEY}: {own!r}) — chỉ dọn mục của chính dự án"
        if prefix != own
        else ""
    )
    if err:
        print(f"✗ {err}", file=sys.stderr)
        return 2
    root = Path(base or tempfile.gettempdir())
    report = clean(root, prefix, args.min_age_minutes, args.dry_run)
    print(render(report, root, prefix, args.dry_run))
    return 1 if report.errors else 0


def add_parsers(sub: Any, core: ModuleType) -> None:
    p = sub.add_parser("tmp-clean", help="dọn thư mục tạm theo tiền tố của dự án (`tmp_prefix`, mặc định xt-; D-729)")
    p.add_argument("--prefix", help="phải trùng tiền tố của dự án (xác nhận); mặc định đọc `tmp_prefix` ở xt.yaml")
    p.add_argument(
        "--min-age-minutes",
        type=_nonneg,
        default=MIN_AGE_DEFAULT,
        help=f"chỉ xoá mục không đổi trong từng này phút (mặc định {MIN_AGE_DEFAULT}; 0 = mọi mục)",
    )
    p.add_argument("--dry-run", action="store_true", help="chỉ in, không xoá")
    p.set_defaults(fn=lambda a: command(core, a))
