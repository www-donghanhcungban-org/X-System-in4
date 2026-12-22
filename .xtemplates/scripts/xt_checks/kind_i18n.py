"""Loại `i18n` (XC-I18N-009): catalog bản dịch JSON (phẳng hoặc lồng) phải khớp tệp nguồn. `--opt source=<tệp>` bắt buộc; mỗi
tệp còn lại là locale đích. Báo: `LOC000` không đọc được/không phải JSON object, `LOC001` thiếu khoá so với nguồn, `LOC002`
khoá thừa, `LOC003` cú pháp ICU hỏng (ngoặc `{}` không cân, dấu `'` chưa đóng; ở nguồn thì báo một lần trên tệp nguồn,
AUD-CODE-072), `LOC004` tập tham số khác nguồn, `LOC005` giá
trị có thẻ script/trình xử lý sự kiện/URI script mà nguồn không có, `LOC006` mức đầy đủ dưới `--opt min=<0-100>` (mặc định
100), `LOC007` lá không phải chuỗi. Khoá lồng làm phẳng bằng dấu chấm; mọi bước lặp tường minh (không đệ quy)."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

from . import CheckError, Finding, read_text

HELP = "catalog i18n JSON: thiếu/thừa khoá so với nguồn, ICU hỏng, tham số lệch, thẻ lạ, độ đầy đủ"
SUFFIXES = (".json",)
OPTS = ("ignore", "source", "min")
LIST_LIMIT = 20
KEY_SHOW = 80
BOM = chr(0xFEFF)
ELLIPSIS = chr(0x2026)

Flat = dict[str, object]
NAME_RE = re.compile(r"[^,{}]*+")
BRANCH_RE = re.compile(r",\s*+(?:plural|selectordinal|select)\s*+,")
RISKY_RE = re.compile(
    r"(?P<script><script)|(?P<handler>(?<![\w-])on[a-z]{2,30}\s{0,5}=)|(?P<jsuri>javascript:)",
    re.IGNORECASE,
)


def sniff(text: str) -> bool:
    """Nhận JSON object (gốc là `{`) khi quét thư mục; mảng/số/văn bản khác không phải catalog."""
    return text.lstrip(BOM + " \t\r\n").startswith("{")


SNIFF = sniff


MAX_PATH_CHARS = 32_000_000  # tổng độ dài khoá đã làm phẳng: tiền tố dài lặp ở mỗi lá làm bộ nhớ bậc hai theo cỡ tệp


def _flatten(root: dict[str, object]) -> Flat | None:
    """Làm phẳng object lồng bằng dấu chấm; lặp bằng ngăn xếp tường minh. Mảng và giá trị khác là lá. Tổng độ dài khoá vượt
    `MAX_PATH_CHARS` → None (đóng an toàn thay vì cạn bộ nhớ, rà lô 3 AUD-HAR-547)."""
    out: Flat = {}
    total = 0
    stack: list[tuple[str | None, dict[str, object]]] = [(None, root)]
    while stack:
        prefix, node = stack.pop()
        for key, value in node.items():
            path = key if prefix is None else f"{prefix}.{key}"
            total += len(path)
            if total > MAX_PATH_CHARS:
                return None
            if isinstance(value, dict):
                stack.append((path, value))
            else:
                if path in out:
                    raise ValueError(f"khoá làm phẳng bị trùng: {_show(path)!r}")
                out[path] = value
    return out


def _load(path: Path) -> tuple[Flat | None, str]:
    """(catalog phẳng, "") hoặc (None, lý do) — không bao giờ văng vì nội dung tệp."""
    text = read_text(path)
    if text is None:
        return None, "không đọc được dưới dạng UTF-8 (hoặc quá lớn, không phải tệp thường)"
    try:
        data = json.loads(text)
    except RecursionError:
        return None, "JSON lồng quá sâu"
    except ValueError:
        return None, "không phải JSON hợp lệ"
    if not isinstance(data, dict):
        return None, "gốc JSON không phải object"
    try:
        flat = _flatten(data)
    except ValueError as error:
        return None, str(error)
    if flat is None:
        return None, "khoá lồng quá dài hoặc quá rộng (tổng độ dài đường dẫn vượt trần)"
    return flat, ""


def _close_quote(text: str, start: int) -> int:
    """Vị trí dấu `'` đóng đoạn trích ICU (bỏ qua `''` là dấu nháy thường); -1 nếu chưa đóng. Tuyến tính nhờ `find`."""
    pos = text.find("'", start)
    while pos >= 0 and text[pos + 1 : pos + 2] == "'":
        pos = text.find("'", pos + 2)
    return pos


def _skip_quote(text: str, pos: int) -> int:
    """Vị trí sau đoạn dấu `'` bắt đầu ở `pos`; -1 nếu đoạn trích `'{`/`'}` chưa đóng."""
    follow = text[pos + 1 : pos + 2]
    if follow == "'":
        return pos + 2
    if follow in ("{", "}"):
        end = _close_quote(text, pos + 2)
        return end + 1 if end >= 0 else -1
    return pos + 1


def _opening(text: str, pos: int, parent: str, names: set[str]) -> str:
    if parent == "selectors":
        return "message"
    if parent == "message":
        match = next(NAME_RE.finditer(text, pos + 1))
        name = match.group().strip()
        if not name:
            return ""
        names.add(name)
        if BRANCH_RE.match(text, match.end()):
            return "selectors"
    return "opaque"


def scan_icu(text: str) -> tuple[str, frozenset[str]]:
    """Quét ICU một lượt, lấy tên đối số trong thông điệp chính và thân các nhánh."""
    frames = ["message"]
    names: set[str] = set()
    pos = 0
    size = len(text)
    while pos < size:
        char = text[pos]
        if char == "'":
            pos = _skip_quote(text, pos)
            if pos < 0:
                return "dấu ' chưa đóng", frozenset(names)
            continue
        if char == "{":
            frame = _opening(text, pos, frames[-1], names)
            if not frame:
                return "tham số rỗng", frozenset(names)
            frames.append(frame)
        elif char == "}":
            if len(frames) == 1:
                return "dấu } thừa", frozenset(names)
            frames.pop()
        pos += 1
    if len(frames) > 1:
        return f"thiếu {len(frames) - 1} dấu }}", frozenset(names)
    return "", frozenset(names)


def _risky(text: str) -> frozenset[str]:
    """Loại dấu hiệu nguy hiểm trong giá trị: script, handler (`onclick=`), uri script."""
    return frozenset(m.lastgroup or "" for m in RISKY_RE.finditer(text))


def _show(key: str) -> str:
    return key if len(key) <= KEY_SHOW else key[: KEY_SHOW - 1] + ELLIPSIS


def _min_opt(opts: dict[str, str]) -> float:
    raw = opts.get("min", "100")
    try:
        value = float(raw)
    except ValueError:
        raise CheckError(f"--opt min nhận số từ 0 đến 100, không phải {raw!r}") from None
    if not math.isfinite(value) or not 0 <= value <= 100:
        raise CheckError(f"--opt min nhận số từ 0 đến 100, không phải {raw!r}")
    return value


def _source(opts: dict[str, str]) -> tuple[Path, Flat]:
    raw = opts.get("source")
    if not raw:
        raise CheckError("loại i18n cần --opt source=<tệp catalog nguồn>")
    path = Path(raw)
    if path.is_symlink() or not path.is_file():
        raise CheckError(f"--opt source: không thấy tệp thường {raw!r}")
    flat, reason = _load(path)
    if flat is None:
        raise CheckError(f"--opt source {raw!r}: {reason}")
    return path, flat


def _per_key(path: str, code: str, items: list[str]) -> list[Finding]:
    """Mỗi mục một phát hiện, tối đa `LIST_LIMIT` rồi một dòng 'và N khoá nữa'."""
    found = [Finding(path, 0, code, text) for text in items[:LIST_LIMIT]]
    if len(items) > LIST_LIMIT:
        found.append(Finding(path, 0, code, f"và {len(items) - LIST_LIMIT} khoá nữa"))
    return found


def _key_list(path: str, code: str, label: str, keys: list[str]) -> list[Finding]:
    """Một phát hiện cho cả tệp, nêu tối đa `LIST_LIMIT` khoá (đã sắp)."""
    if not keys:
        return []
    shown = ", ".join(_show(k) for k in keys[:LIST_LIMIT])
    extra = f" và {len(keys) - LIST_LIMIT} khoá nữa" if len(keys) > LIST_LIMIT else ""
    return [Finding(path, 0, code, f"{label} {len(keys)} khoá: {shown}{extra}")]


def _compare(
    path: Path, src: Flat, tgt: Flat, minimum: float, cache: dict[str, tuple[str, frozenset[str]]]
) -> list[Finding]:
    name = str(path)
    found = _key_list(name, "LOC001", "thiếu so với nguồn", sorted(src.keys() - tgt.keys()))
    found += _key_list(name, "LOC002", "thừa so với nguồn", sorted(tgt.keys() - src.keys()))
    icu: list[str] = []
    params: list[str] = []
    html: list[str] = []
    nonstr: list[str] = []
    for key in sorted(tgt):
        value = tgt[key]
        if not isinstance(value, str):
            nonstr.append(f"{_show(key)}: giá trị không phải chuỗi")
            continue
        error, names = scan_icu(value)
        if error:
            icu.append(f"{_show(key)}: ICU hỏng ({error})")
        source_value = src.get(key)
        if not isinstance(source_value, str):
            source_info: tuple[str, frozenset[str]] | None = None
            source_risk: frozenset[str] = frozenset()
        else:
            source_info = cache[key]  # `_source_icu` đã quét mọi lá chuỗi của nguồn
            source_risk = _risky(source_value)
        if not error and source_info is not None and not source_info[0] and names != source_info[1]:
            lost = sorted(source_info[1] - names)
            gained = sorted(names - source_info[1])
            detail = "; ".join(
                part
                for part in (f"mất {', '.join(lost)}" if lost else "", f"thêm {', '.join(gained)}" if gained else "")
                if part
            )
            params.append(f"{_show(key)}: tham số khác nguồn ({detail})")
        new_risk = sorted(_risky(value) - source_risk)
        if new_risk:
            html.append(f"{_show(key)}: có {', '.join(new_risk)} mà nguồn không có")
    found += _per_key(name, "LOC003", icu)
    found += _per_key(name, "LOC004", params)
    found += _per_key(name, "LOC005", html)
    found += _per_key(name, "LOC007", nonstr)
    total = sum(1 for v in src.values() if isinstance(v, str))
    have = sum(1 for k, v in src.items() if isinstance(v, str) and isinstance(tgt.get(k), str))
    if total and have * 100 < minimum * total:
        found.append(
            Finding(name, 0, "LOC006", f"locale {path.name} đủ {100 * have / total:.1f}% (cần ít nhất {minimum:g}%)")
        )
    return found


def _source_icu(path: Path, src: Flat, cache: dict[str, tuple[str, frozenset[str]]]) -> list[Finding]:
    """`LOC003` cho khoá nguồn có ICU hỏng, một lần trên tệp nguồn (AUD-CODE-072): nguồn hỏng thì không so được tham số
    (`LOC004` tắt cho khoá đó), nên chính nó phải làm lượt kiểm đỏ. Điền sẵn `cache` cho các lượt so đích."""
    broken: list[str] = []
    for key in sorted(src):
        value = src[key]
        if isinstance(value, str):
            cache[key] = scan_icu(value)
            if cache[key][0]:
                broken.append(f"{_show(key)}: ICU hỏng ở nguồn ({cache[key][0]})")
    return _per_key(str(path), "LOC003", broken)


def check(files: list[Path], opts: dict[str, str]) -> list[Finding]:
    ignore = {code for code in opts.get("ignore", "").split(",") if code}
    minimum = _min_opt(opts)
    source_path, src = _source(opts)
    resolved = source_path.resolve()
    cache: dict[str, tuple[str, frozenset[str]]] = {}
    found = _source_icu(source_path, src, cache)
    for path in files:
        if path.resolve() == resolved:
            continue
        tgt, reason = _load(path)
        if tgt is None:
            found.append(Finding(str(path), 0, "LOC000", reason))
            continue
        found.extend(_compare(path, src, tgt, minimum, cache))
    return [f for f in found if f.code not in ignore]
