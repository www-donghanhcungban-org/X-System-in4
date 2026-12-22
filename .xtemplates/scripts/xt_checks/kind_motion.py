"""Loại `motion` (UX-VISUAL-001..003, UX-A11Y-015, UX-STATE-020, FE-TEST-014): chuyển động CSS phải tôn trọng
`prefers-reduced-motion`, không chớp quá 3 lần/giây và dừng được. Quét bằng regex (heuristic: bỏ chú thích `/* */`, không
phân tích @import hay khai báo trải nhiều tệp). Báo: `MOT001` `transition: all`; `MOT002` tệp có chuyển động nhưng không có
khối `@media (prefers-reduced-motion: reduce)` (một phát hiện ở dòng chuyển động đầu tiên); `MOT003` hoạt ảnh `infinite` có
thời lượng < 0,34 giây (AUD-A11Y-012; mô hình cascade theo danh sách đóng ở `_rule_fast`); `MOT004` hoạt ảnh `infinite` mà
tệp không có `animation-play-state`. Bỏ một mã cho một dòng bằng `/* xt-allow: MOT00N */`; `--opt ignore=MOT002,…` bỏ mã
toàn cục."""

from __future__ import annotations

import bisect
import re
from pathlib import Path

from . import Finding, read_text

HELP = (
    "chuyển động CSS: transition all, thiếu prefers-reduced-motion, hoạt ảnh lặp vô hạn chớp nhanh hoặc không dừng được"
)
OPTS = ("ignore",)
SUFFIXES = (".css", ".scss")
MIN_SECONDS = 0.34
ALLOW = re.compile(r"xt-allow:\s*([A-Z0-9, ]+)")
TRANSITION_ALL = re.compile(r"\btransition(?:-property)?\s*:[^;}]{0,300}\ball\b")
# Neo lookbehind (cho phép tiền tố nhà cung cấp `-webkit-`): chỉ thử ở đầu mỗi tên thuộc tính; `\b` khớp sau mỗi dấu `-` nên
# `animation-animation-…` từng bậc hai (rà #776 lượt hai).
MOTION = re.compile(
    r"@keyframes\b|(?<![\w-])(?:-[a-z]+-)?(?:(?:animation|transition)[\w-]*+|view-transition-name)\s*:", re.IGNORECASE
)
REDUCED = re.compile(r"@media[^{]{0,300}prefers-reduced-motion\s*:\s*reduce")
ANIMATION = re.compile(r"\banimation(?:-iteration-count)?\s*:(?P<value>[^;}]{0,300})", re.IGNORECASE)
# Từ khoá CSS không phân biệt hoa thường; tên hoạt ảnh như `infinite-fade` không phải số lần lặp.
INFINITE = re.compile(r"(?<![\w-])infinite(?![\w-])", re.IGNORECASE)
TIME = re.compile(r"(?<![\w.-])(\d++(?:\.\d++)?|\.\d++)(ms|s)\b", re.IGNORECASE)
# Danh sách đóng (D-611) của cascade MOT003: chỉ các thuộc tính dưới đây (kèm tiền tố nhà cung cấp trong danh sách) đổi
# trạng thái hoạt ảnh; thuộc tính khác, kể cả biến `--…-animation…`, không ghi đè được khai báo thật.
FIELDS: dict[str, tuple[str, ...]] = {
    "": ("names", "durations", "loops"),  # shorthand `animation:` đặt lại cả ba longhand
    "-name": ("names",),
    "-duration": ("durations",),
    "-iteration-count": ("loops",),
}
DECLARATION = re.compile(
    r"(?<![\w-])(?P<prefix>-webkit-|-moz-|-o-)?animation(?P<prop>-name|-duration|-iteration-count)?\s*:"
    r"(?P<value>[^;{}]{0,300})",
    re.IGNORECASE,
)
CUSTOM = re.compile(r"(?<![\w-])(?P<name>--[\w-]+)\s*:(?P<value>[^;{}]{0,300})")
VAR = re.compile(r"var\(\s*(?P<name>--[\w-]+)\s*(?:,(?P<fallback>[^()]*))?\)")
IMPORTANT = re.compile(r"!\s*important\s*$", re.IGNORECASE)
BRACES = re.compile(r"[{}]")
INTERPOLATION = re.compile(r"#\{[^{}\n]{0,300}\}")  # nội suy Sass `#{…}`: không mở khối, không cắt giá trị

Declaration = tuple[str, list[str], bool]  # (đuôi thuộc tính trong FIELDS, các mục, !important)


def _blank_comments(text: str) -> str:
    """Thay nội dung bình luận `/* … */` bằng khoảng trắng (giữ xuống dòng để số dòng không lệch); bình luận không đóng kéo
    tới hết tệp như CSS. Vòng `find` tuyến tính — regex `.*?` thử lại từ mỗi `/*` nên bậc hai với tệp nhiều `/*` không đóng."""
    parts: list[str] = []
    pos = 0
    while (start := text.find("/*", pos)) != -1:
        end = text.find("*/", start + 2)
        stop = len(text) if end == -1 else end + 2
        parts.append(text[pos:start])
        parts.append(re.sub(r"[^\n]", " ", text[start:stop]))
        pos = stop
    parts.append(text[pos:])
    return "".join(parts)


def _seconds(match: re.Match[str]) -> float:
    value = float(match.group(1))
    return value / 1000 if match.group(2).lower() == "ms" else value


def _items(value: str) -> list[str]:
    """Danh sách cách nhau bởi dấu phẩy ở mức ngoài cùng: phẩy trong `steps(2, end)`/`cubic-bezier(…)` không tách."""
    items, depth, start = [], 0, 0
    for index, char in enumerate(value):
        depth += (char == "(") - (char == ")")
        if char == "," and depth <= 0:
            items.append(value[start:index])
            start = index + 1
    return [*items, value[start:]]


def _first_time(item: str) -> float | None:
    """Mốc thời gian đầu của một mục là thời lượng (CSS: mốc thứ hai là độ trễ), ở bất kỳ vị trí nào so với `infinite`."""
    found = TIME.search(item)
    return _seconds(found) if found else None


class _Rules:
    """Phân tệp thành quy tắc theo ngoặc nhọn trong MỘT lượt tuyến tính: mỗi quy tắc chỉ giữ khai báo của chính nó — khai
    báo của quy tắc con lồng (SCSS, CSS nesting, `@media` lồng) và phần đầu (bộ chọn) của chúng không thuộc quy tắc cha."""

    def __init__(self, clean: str) -> None:
        self.starts, self.owners = (
            [0],
            [-1],
        )  # đoạn thứ k bắt đầu ở starts[k], thuộc quy tắc mở ở owners[k] (-1: ngoài khối)
        self.own: dict[int, list[str]] = {-1: []}
        self.fast: dict[int, bool] = {}
        stack: list[int] = []
        pos = 0
        for brace in BRACES.finditer(clean):
            owner = stack[-1] if stack else -1
            piece = clean[pos : brace.start()]
            if brace.group() == "{":
                piece = piece[: piece.rfind(";") + 1]  # bỏ bộ chọn/điều kiện của quy tắc con
                stack.append(brace.start())
                self.own[brace.start()] = []
            elif stack:
                stack.pop()
            self.own[owner].append(piece)
            pos = brace.end()
            self.starts.append(pos)
            self.owners.append(stack[-1] if stack else -1)
        self.own[stack[-1] if stack else -1].append(clean[pos:])

    def too_fast(self, offset: int) -> bool:
        """Quy tắc chứa `offset` có hoạt ảnh lặp vô hạn quá nhanh; mỗi quy tắc chỉ tính một lần (nhiều hit cùng khối)."""
        owner = self.owners[bisect.bisect_right(self.starts, offset) - 1]
        if owner not in self.fast:
            self.fast[owner] = _rule_fast(";".join(self.own[owner]))
        return self.fast[owner]


def _resolve(value: str, custom: dict[str, str]) -> str:
    """Thế `var(--x[, dự phòng])` bằng giá trị `--x` khai trong cùng quy tắc (không có thì dự phòng); một tầng, không đệ quy."""

    def one(match: re.Match[str]) -> str:
        return custom.get(match["name"], match["fallback"] if match["fallback"] is not None else match.group())

    return VAR.sub(one, value)


def _rule_fast(text: str) -> bool:
    """Mô hình cascade MOT003 trên khai báo của một quy tắc, theo danh sách đóng `FIELDS`: khai báo sau thắng; `!important`
    thắng khai báo thường bất kể thứ tự (hai `!important` thì sau thắng); mỗi tiền tố nhà cung cấp là một họ riêng (họ nào
    nhanh cũng báo); biến tên `--…animation` là một shorthand đứng riêng; `var(--x)` lấy `--x` của cùng quy tắc."""
    custom = {match["name"]: match["value"] for match in CUSTOM.finditer(text)}
    families: dict[str, list[Declaration]] = {}
    for match in DECLARATION.finditer(text):
        value = _resolve(match["value"], custom)
        important = IMPORTANT.search(value) is not None
        declaration = ((match["prop"] or "").lower(), _items(IMPORTANT.sub("", value)), important)
        families.setdefault((match["prefix"] or "").lower(), []).append(declaration)
    tokens = [[("", _items(value), False)] for name, value in custom.items() if name.lower().endswith("animation")]
    return any(_family_fast(declarations) for declarations in [*families.values(), *tokens])


def _family_fast(declarations: list[Declaration]) -> bool:
    """Hoạt ảnh thứ i lấy tên, số lần lặp và thời lượng thứ i (danh sách ngắn lặp vòng như CSS, nên một `infinite` áp cho
    mọi hoạt ảnh); số hoạt ảnh theo danh sách tên, không có tên thì theo longhand dài nhất (tên có thể ở quy tắc khác)."""
    state: dict[str, tuple[list[str], bool]] = {}
    for prop, items, important in declarations:
        for field in FIELDS[prop]:
            if important or not state.get(field, ([], False))[1]:
                state[field] = (items, important)
    names = state["names"][0] if "names" in state else None
    durations = [_first_time(item) for item in state.get("durations", ([], False))[0]]
    loops = [INFINITE.search(item) is not None for item in state.get("loops", ([], False))[0]]
    if not durations or not loops:
        return False
    count = len(names) if names is not None else max(len(durations), len(loops))
    for i in range(count):
        seconds = durations[i % len(durations)]
        running = names is None or names[i].strip().lower() != "none"
        if running and loops[i % len(loops)] and seconds is not None and seconds < MIN_SECONDS:
            return True
    return False


def _looping(clean: str) -> list[re.Match[str]]:
    """Khai báo `animation`/`animation-iteration-count` có `infinite` trong giá trị."""
    return [hit for hit in ANIMATION.finditer(clean) if INFINITE.search(hit["value"])]


def _check_text(path: str, text: str, ignore: set[str]) -> list[Finding]:
    allow: dict[int, set[str]] = {}
    for number, raw in enumerate(text.split("\n"), 1):
        marker = ALLOW.search(raw)
        if marker:
            allow[number] = {c.strip() for c in marker.group(1).split(",")}
    clean = INTERPOLATION.sub(lambda match: "_" * len(match.group()), _blank_comments(text))  # giữ vị trí, số dòng
    seen: dict[tuple[int, str], Finding] = {}
    newlines = [m.start() for m in re.finditer("\n", clean)]  # một lần: đếm lại từ đầu tệp cho mỗi phát hiện là bậc hai
    pausable = "animation-play-state" in clean

    def add(offset: int, code: str, message: str) -> None:
        line = bisect.bisect_right(newlines, offset - 1) + 1  # số `\n` đứng trước offset
        if code not in ignore and code not in allow.get(line, set()):
            seen.setdefault((line, code), Finding(path, line, code, message))

    for hit in TRANSITION_ALL.finditer(clean):
        add(hit.start(), "MOT001", "`transition: all` — nêu rõ thuộc tính cần chuyển")
    first = MOTION.search(clean)
    if first and not REDUCED.search(clean):
        add(first.start(), "MOT002", "có chuyển động nhưng thiếu @media (prefers-reduced-motion: reduce)")
    rules = _Rules(clean)
    for hit in _looping(clean):
        if rules.too_fast(hit.start()):
            add(hit.start(), "MOT003", "hoạt ảnh lặp vô hạn dưới 0,34 giây — nguy cơ chớp quá 3 lần/giây")
        if not pausable:
            add(hit.start(), "MOT004", "hoạt ảnh lặp vô hạn không có animation-play-state — không dừng được")
    return list(seen.values())


def check(files: list[Path], opts: dict[str, str]) -> list[Finding]:
    ignore = {code for code in opts.get("ignore", "").split(",") if code}
    found: list[Finding] = []
    for path in files:
        text = read_text(path)
        if text is not None:
            found.extend(_check_text(str(path), text, ignore))
    return found
