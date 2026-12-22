"""Loại `invisible-chars` (QA-STATIC-022, Trojan Source CVE-2021-42574): ký tự điều khiển bidi và ký tự vô hình trong MỌI
tệp văn bản do git theo dõi — mã đọc trên màn hình khác mã chạy. Thư mục nêu ra (mặc định `.`) được liệt kê bằng
`git ls-files -z`, không đi cây: tệp chưa theo dõi hay bị `.gitignore` không bị quét, tệp theo dõi ở thư mục ẩn vẫn bị quét;
thư mục ngoài repo git (hay máy không có git) → `CheckError`, mã thoát 2 (QA-STATIC-021). Tệp nêu đích danh được quét dù
không theo dõi. Bỏ liên kết tượng trưng, mục không phải tệp thường và tệp nhị phân — chỉ khi có NUL trong `SNIFF` byte đầu
(như git), xét TRƯỚC giới hạn kích thước. Mọi tệp văn bản giải UTF-8 với `errors="replace"` (byte lạ thành U+FFFD, ký tự
bidi quanh đó vẫn bị quét — một byte lạ không làm tệp lọt cổng); tệp có BOM UTF-16 (FF FE / FE FF) giải UTF-16 chặt được
thì quét thêm bản UTF-16 (BOM thêm vào đầu tệp UTF-8 không che được ký tự bidi), giải hỏng thì theo quy tắc NUL như trên.
Chưa quét: tệp UTF-16/UTF-32 không BOM khai bằng `working-tree-encoding` ở `.gitattributes` (chỉ thấy rác UTF-8).
`INV000` tệp theo dõi không đọc được hay quá `MAX_SCAN`, `INV001` điều khiển bidi, `INV002` ký tự vô hình/định
dạng, `INV003` khối Tag. BOM U+FEFF ở đầu tệp được phép (BOM của Windows), ở chỗ khác là `INV002`. Cột đếm theo điểm mã,
từ 1; dòng 1 tính cả BOM. Ngoại lệ có lý do qua tệp JSON `--opt allow=TỆP` (xem lại được trong diff, không có chú thích
tắt theo dòng): mảng `{"path": glob, "codepoints": ["U+200D"], "reason": "…"}`; `path` khớp theo đoạn
(`PurePosixPath.full_match`, `**` phủ thư mục con), so với đường dẫn theo đối số dòng lệnh; thiếu lý do hay điểm mã ngoài
danh sách quét → `CheckError`. `--opt ignore=INV001,…` tắt CẢ mã lỗi trên mọi tệp, không cần lý do — chỉ dùng tạm.
Chưa quét U+3164/U+115F/U+1160/U+FFA0 (Hangul filler) và variation selectors — danh sách mở rộng cần D-NNN.
Test cần các ký tự này viết dạng escape (`"\\u202e"`), không ghi ký tự thật."""

from __future__ import annotations

import codecs
import json
import os
import re
import stat
import subprocess
import unicodedata
from bisect import bisect_right
from pathlib import Path, PurePosixPath

from . import CheckError, Finding, _read_prefix

HELP = "ký tự bidi/vô hình (Trojan Source) trong mọi tệp văn bản git theo dõi"
SUFFIXES: tuple[str, ...] = ()
OPTS = ("allow", "ignore")
MAX_SCAN = 64 * 1024 * 1024
SNIFF = 8000  # đúng ngưỡng git (`FIRST_FEW_BYTES` của `buffer_is_binary`): NUL sau đó git vẫn diff như văn bản
UTF16 = {b"\xff\xfe": "utf-16-le", b"\xfe\xff": "utf-16-be"}
BOM = 0xFEFF
BIDI = frozenset([0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)])
INVISIBLE = frozenset(
    [0x00AD, 0x180E, 0x200B, 0x200C, 0x200D, 0x2028, 0x2029, *range(0x2060, 0x2065), *range(0x206A, 0x2070)]
    + [BOM, 0xFFF9, 0xFFFA, 0xFFFB]
)
TAGS = frozenset(range(0xE0000, 0xE0080))
SCANNED = BIDI | INVISIBLE | TAGS
PATTERN = re.compile("[" + "".join(re.escape(chr(c)) for c in sorted(SCANNED)) + "]")
CODEPOINT = re.compile(r"U\+([0-9A-F]{4,6})")
Allow = list[tuple[str, frozenset[int]]]


def _code(point: int) -> str:
    return "INV001" if point in BIDI else "INV003" if point in TAGS else "INV002"


def _name(point: int) -> str:
    return unicodedata.name(chr(point), "TAG (chưa gán)")


def _tracked(folder: str) -> list[Path]:
    """Tệp thường do git theo dõi trong `folder` (đường dẫn ghép với `folder`); tệp đã xoá khỏi cây làm việc, liên kết
    và submodule bị bỏ."""
    try:
        done = subprocess.run(["git", "-C", folder, "ls-files", "-z"], capture_output=True, check=False)
    except OSError as exc:
        raise CheckError(f"{folder}: không chạy được git ({exc.strerror}) — không đánh giá được") from exc
    if done.returncode != 0:
        raise CheckError(f"{folder}: không phải repo git — không đánh giá được")
    found: list[Path] = []
    for raw in done.stdout.split(b"\0"):
        path = Path(folder, os.fsdecode(raw))
        try:
            regular = stat.S_ISREG(os.lstat(path).st_mode) if raw else False
        except OSError:
            continue
        if regular:
            found.append(path)
    return found


def gather(paths: list[str]) -> list[Path]:
    """Thay `collect`: thư mục → tệp git theo dõi; tệp → chính nó; liên kết hay đường dẫn không có → `CheckError`."""
    out: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_symlink():
            raise CheckError(f"{raw}: liên kết tượng trưng — từ chối")
        if path.is_dir():
            out.extend(_tracked(raw))
        elif path.is_file():
            out.append(path)
        else:
            raise CheckError(f"không thấy: {raw}")
    if not out:  # 0 tệp để quét là "không đánh giá được", không phải xanh (QA-STATIC-021)
        raise CheckError("không có tệp nào để quét — không đánh giá được")
    return out


def _entry(item: object, where: str) -> tuple[str, frozenset[int]]:
    if not isinstance(item, dict):
        raise CheckError(f"{where}: cần object có path, codepoints, reason")
    glob, points, reason = item.get("path"), item.get("codepoints"), item.get("reason")
    if not isinstance(glob, str) or not glob or not isinstance(reason, str) or not reason.strip():
        raise CheckError(f"{where}: cần path và reason khác rỗng")
    if not isinstance(points, list) or not points:
        raise CheckError(f"{where}: codepoints cần mảng khác rỗng dạng U+XXXX")
    parsed: set[int] = set()
    for point in points:
        match = CODEPOINT.fullmatch(point) if isinstance(point, str) else None
        if match is None or int(match.group(1), 16) not in SCANNED:
            raise CheckError(f"{where}: {point!r} không phải điểm mã U+XXXX trong danh sách quét")
        parsed.add(int(match.group(1), 16))
    return glob, frozenset(parsed)


def load_allow(name: str) -> Allow:
    """Tệp ngoại lệ → [(glob, điểm mã)]; đọc lỗi hay sai dạng → `CheckError` (mã 2), không âm thầm bỏ ngoại lệ."""
    try:
        data = json.loads(Path(name).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise CheckError(f"--opt allow: không đọc được {name} ({type(exc).__name__})") from exc
    if not isinstance(data, list):
        raise CheckError(f"--opt allow: {name} cần mảng JSON")
    return [_entry(item, f"{name}[{index}]") for index, item in enumerate(data)]


def _allowed(path: Path, point: int, allow: Allow) -> bool:
    rel = PurePosixPath(path.as_posix())
    return any(point in points and rel.full_match(glob) for glob, points in allow)


def _scan(path: Path, text: str, allow: Allow) -> list[Finding]:
    starts = [m.end() for m in re.finditer("\n", text)]
    found: list[Finding] = []
    for match in PATTERN.finditer(text):
        point = ord(match.group())
        if (point == BOM and match.start() == 0) or _allowed(path, point, allow):
            continue
        line = bisect_right(starts, match.start())
        column = match.start() - (starts[line - 1] if line else 0) + 1
        message = f"cột {column}: U+{point:04X} {_name(point)}"
        found.append(Finding(str(path), line + 1, _code(point), message))
    return found


def check(files: list[Path], opts: dict[str, str]) -> list[Finding]:
    ignore = {c.strip() for c in opts.get("ignore", "").split(",") if c.strip()}
    allow = load_allow(opts["allow"]) if opts.get("allow") else []
    found: list[Finding] = []
    for path in files:
        texts = _texts(_read_prefix(path, MAX_SCAN + 1))
        if texts is None:
            found.append(Finding(str(path), 0, "INV000", "không đọc được hoặc quá lớn — chưa kiểm ký tự ẩn"))
            continue
        # Hai cách giải của cùng tệp: mỗi phát hiện giữ dòng/cột của cách giải ra nó; trùng hệt thì giữ một.
        found += dict.fromkeys(finding for text in texts for finding in _scan(path, text, allow))
    return [f for f in found if f.code not in ignore]


def _texts(data: bytes | None) -> list[str] | None:
    """Các bản giải cần quét; `[]` = nhị phân, bỏ qua; None = không đọc được hay quá `MAX_SCAN` (INV000).
    BOM UTF-16 chỉ là hai byte ai cũng thêm được: tệp UTF-8 có tiền tố FF FE vẫn chạy và git vẫn diff như văn bản,
    nên tệp giải UTF-16 hợp lệ được quét CẢ bản UTF-16 lẫn bản UTF-8; giải UTF-16 hỏng → về quy tắc của git."""
    if data is None:
        return None
    wide = _utf16(data)
    if wide is None and b"\0" in data[:SNIFF]:
        return []  # nhị phân như git; xét trước kích thước để tệp nhị phân lớn không bị báo INV000 oan
    if len(data) > MAX_SCAN:
        return None
    narrow = data.decode("utf-8", errors="replace")
    return [narrow] if wide is None else [wide, narrow]


def _utf16(data: bytes) -> str | None:
    """Giải chặt theo BOM (giữ BOM làm U+FEFF ở cột 1); không BOM hay hỏng (lẻ byte, nửa cặp thay thế) → None.
    Tệp quá `MAX_SCAN` chỉ xét phần đầu, cặp bị cắt ở cuối không tính là hỏng."""
    codec = UTF16.get(data[:2])
    if codec is None:
        return None
    decoder = codecs.getincrementaldecoder(codec)("strict")
    try:
        return str(decoder.decode(data[:MAX_SCAN], final=len(data) <= MAX_SCAN))
    except UnicodeDecodeError:
        return None
