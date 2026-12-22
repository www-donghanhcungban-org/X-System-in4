"""Trích đúng mục liên quan từ cặp blueprint (tệp chính và `-BACKLOG`). Không sửa tệp, không đổi mức yêu cầu.

Mã thoát: 0 = tìm đủ mọi ID; 1 = thiếu ID (stdout vẫn in phần tìm được, stderr nêu ID thiếu); 2 = đầu vào sai
(không đọc được tệp, trùng ID giữa hai tệp, tín hiệu không phải tên nhóm cũng không có dạng ID).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import NamedTuple, Sequence

SIGNALS: dict[str, tuple[str, ...]] = {
    "site": ("PRF-STATIC-002", "PRF-STATIC-003", "PRF-STATIC-004", "UX-VISUAL-001"),
    "save": ("FE-STATE-003", "FE-STATE-008", "FE-STATE-009"),
    "retry": ("ARC-INT-002", "BE-API-008"),
    "mobile": ("PRF-MOB-005", "PRF-MOB-011", "PRF-MOB-012"),
    "desktop": ("PRF-DESK-004", "PRF-DESK-010", "PRF-DESK-013"),
}
# Cùng ô tick với `ITEM_RE` của scripts/xt.py: `[ ]`, `[x]`, `[X]`, `[~]`.
ITEM = re.compile(r"^- \[[ xX~]\] `([A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3})`")
ID = re.compile(r"[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}")
FENCE = re.compile(r"^(```|~~~)")


class Selection(NamedTuple):
    text: str
    missing: list[str]


def select(path: Path, signals: Sequence[str], base: Path | None = None) -> Selection:
    """Mục của các `signals` (tên nhóm trong SIGNALS hoặc ID chính xác) theo thứ tự xuất hiện, mỗi mục mở bằng dòng
    `<đường dẫn>:<số dòng>`. Đường dẫn in như người gọi truyền, hoặc tính từ `base`. Trùng ID ném ValueError."""
    if strange := [signal for signal in signals if signal not in SIGNALS and not ID.fullmatch(signal)]:
        raise ValueError(f"Tín hiệu không phải tên nhóm {list(SIGNALS)} và không có dạng ID: {strange}")
    needed = {name for signal in signals for name in SIGNALS.get(signal, (signal,))}
    found: dict[str, list[str]] = {}
    for file in (path, path.with_name(path.stem + "-BACKLOG.md")):
        if file != path and not file.exists():
            continue
        label = (file.relative_to(base) if base else file).as_posix()
        current: str | None = None
        fenced = False
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            if FENCE.match(line):
                fenced, current = not fenced, None
                continue
            match = None if fenced else ITEM.match(line)
            if match:
                current = match[1] if match[1] in needed else None
                if current:
                    if current in found:
                        raise ValueError(f"Trùng ID {current} ở {label}:{number}")
                    found[current] = [f"{label}:{number}", line]
            elif current and not fenced and line.startswith(("  ", "\t")):
                found[current].append(line)
            else:
                current = None
    return Selection("\n".join(line for lines in found.values() for line in lines), sorted(needed - found.keys()))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("blueprint", type=Path)
    parser.add_argument("signals", nargs="+", help=f"Tên nhóm {list(SIGNALS)} hoặc ID chính xác")
    args = parser.parse_args(argv)
    try:
        chosen = select(args.blueprint, args.signals)
    except (ValueError, OSError) as error:
        return parser.error(str(error))
    if chosen.text:
        print(chosen.text)
    if chosen.missing:
        print(
            f"Thiếu ID trong blueprint này: {', '.join(chosen.missing)}. Hồ sơ hoặc mức đang ghép không có mục đó, "
            "hoặc tên tín hiệu sai. Đối chiếu tệp gốc của khung trước khi bỏ qua.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
