"""Loại `ac-trace` (WF-SDD-003, WF-SDD-008): mỗi tiêu chí chấp nhận `AC-<số>` định nghĩa trong spec phải được ít nhất một test nhắc
(tên test, docstring, chú thích). Mã trực tiếp hoặc trong dấu backtick ở đầu dòng spec là định nghĩa. Các dấu `-`, `*`, `#`,
`|` và khoảng trắng có thể đứng trước mã. `ACT000` báo thư mục test không có, không truy cập được hay không quét được
(kèm lý do, vd liên kết tượng trưng bên trong), `ACT001` báo AC thiếu test, `ACT002` báo test nhắc AC lạ và `ACT003` báo AC
định nghĩa hai nơi. Tuỳ chọn gồm `--opt tests=<thư mục>` và `--opt test_suffixes=.py,.go,…`."""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path

from . import CheckError, Finding, collect, read_text

HELP = "tiêu chí AC-<số> trong spec chưa có test nhắc tới, test nhắc AC lạ, AC định nghĩa hai nơi"
SUFFIXES = (".md",)
OPTS = ("tests", "test_suffixes")
TEST_SUFFIXES = ".py,.js,.jsx,.ts,.tsx,.go,.rs,.java,.rb,.feature"
DEFINE = re.compile(
    r"^[\s\-*#|]*(?:"
    r"(?P<quote>`+)[ \t]*(?P<inline>AC-\d+)[ \t]*(?P=quote)(?!`)"
    r"|(?P<plain>AC-\d+)(?!\w|-\w))"
)
MENTION = re.compile(r"(?<![\w-])AC-\d+(?!\w|-\w)")


def _definitions(files: list[Path]) -> tuple[dict[str, tuple[str, int]], list[Finding]]:
    first: dict[str, tuple[str, int]] = {}
    found: list[Finding] = []
    for path in files:
        text = read_text(path)
        for number, line in enumerate((text or "").split("\n"), 1):
            match = DEFINE.match(line)
            if match is None:
                continue
            code = match["inline"] or match["plain"]
            if code in first:
                where = f"{first[code][0]}:{first[code][1]}"
                found.append(Finding(str(path), number, "ACT003", f"{code} đã định nghĩa ở {where}"))
            else:
                first[code] = (str(path), number)
    return first, found


def _folder_problem(folder: str) -> str | None:
    """Lý do thư mục test không dùng được: không có (hay không phải thư mục) khác với không truy cập được (vd cha không có
    quyền duyệt — `EACCES` ở `stat`), nêu `strerror` thật thay vì nói "không có"."""
    try:
        is_dir = stat.S_ISDIR(os.stat(folder).st_mode)
    except (FileNotFoundError, NotADirectoryError):
        is_dir = False
    except OSError as error:
        return f"không truy cập được thư mục test ({error.strerror})"
    return None if is_dir else "thư mục test không có hoặc không phải thư mục"


def check(files: list[Path], opts: dict[str, str]) -> list[Finding]:
    folder = opts.get("tests", "tests")
    suffixes = tuple(s.strip().lower() for s in opts.get("test_suffixes", TEST_SUFFIXES).split(",") if s.strip())
    problem = _folder_problem(folder)
    if problem is not None:
        return [Finding(folder, 0, "ACT000", problem)]
    try:
        tests = collect([folder], suffixes)
    except CheckError as error:  # nêu lý do thật (liên kết, quyền…), không quy hết về "không có thư mục"
        return [Finding(folder, 0, "ACT000", f"không quét được thư mục test: {error}")]
    defined, found = _definitions(files)
    mentioned: set[str] = set()
    for path in tests:
        text = read_text(path)
        for number, line in enumerate((text or "").split("\n"), 1):
            for code in sorted(set(MENTION.findall(line))):
                mentioned.add(code)
                if code not in defined:
                    found.append(Finding(str(path), number, "ACT002", f"test nhắc {code} nhưng spec không định nghĩa"))
    for code, (where, number) in defined.items():
        if code not in mentioned:
            found.append(Finding(where, number, "ACT001", f"{code} chưa có test nào nhắc tới"))
    return found
