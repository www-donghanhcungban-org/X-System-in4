"""Khách duyệt thiết kế (ADR-0106, D-619): sổ `docs/autopilot/DESIGN.json` và khoá task chờ duyệt thiết kế của vòng.

Dự án khai `Duyệt thiết kế: khách` ở `PROJECT.md` → task PLAN có thẻ `ui: yes` (giao diện) hoặc `design: yes` (việc
phụ thuộc bản thiết kế: backend, API, dữ liệu — ADR-0168) không được giao (`loop next`, `plan waves` có hay không
`--handoff`) hay nhận bằng chứng (`loop record`) tới khi người duyệt đúng bản thiết kế đã trình (`stage approve
--design`). Task `design: prototype` dựng chính bản trình nên không bị giữ (ADR-0168). Agent trình bản
(`stage design-submit`), không bao giờ tự duyệt — kể cả khi `stage_approval: agent`. Sổ chỉ `xt.py stage …` ghi (guard:
evidence); sổ hỏng → mọi lệnh đọc nó chặn. `core` là module `xt` (helper khoá, git, giờ), truyền vào để không import vòng.
ADR-0107: lời duyệt gắn với hash nội dung tệp bằng chứng (`evidence_sha256`). ADR-0108: sổ đã có (kể cả hỏng) thì dự
án là khách, dòng khai ở `PROJECT.md` không nới được khoá.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Any, Callable

Doc = dict[str, Any]
LEDGER = "docs/autopilot/DESIGN.json"
SCHEMA = 1
STATUSES = ("none", "awaiting_approval", "approved")
PROJECT_FILE = "PROJECT.md"
# Dòng khai nhận theo NHÃN trên dòng đã chuẩn hoá (`_clean`): đầu dòng bỏ dấu markdown (danh sách `-*+`/`1.`/`1)`,
# trích dẫn `>`, bảng `|`, tiêu đề `#`, ô `[x]`, nhấn `*`/`_`/`~`, `[` của link, dấu backtick, mở comment `<!--`); nhóm 1
# = phần sau nhãn. Nhánh `[x]` đứng trước `[` đơn và vòng lặp possessive (`*+`): hai nhánh chồng nhau từng quay lui mũ
# (`[[]` lặp, CodeQL py/redos); `d` chỉ có trong token `[d]` và luôn đứng trước `]` (không trước `u`), nên không
# nhả lại cũng không làm mất lần khớp nào.
# SEP_RE: phần sau nhãn phải là `:` (hoặc `|` của bảng), chỉ cách bởi dấu nhấn; nhóm 1 = giá trị. Sau `:` không bỏ `~`
# (gạch bỏ): `~~không~~ …` ra giá trị rỗng → khách.
LABEL_RE = re.compile(r"(?:\s|\[[^\]]?\]|[-+*>|#_`~\[]|\d+[.)]|<!--)*+duyệt\s*thiết\s*kế(.*)")
SEP_RE = re.compile(r"[\s*_`~]*[:|][\s*_`]*(.*)")
VALUE_RE = re.compile(r"[^\W_]+")  # giá trị = chữ đầu tiên (cắt ở khoảng trắng, dấu câu, `—`)
CLIENT_WORD_RE = re.compile(
    r"(?<![^\W_])khach(?![^\W_])"
)  # trên chữ đã bỏ dấu (`_plain`); `_` là dấu nhấn, không là chữ
LINE_BREAK_RE = re.compile(r"\r\n|\r|\n")  # ngắt dòng của markdown; đoạn sau U+2028, NEL, VT, FF…: `_line_entries`
FENCE_OPEN_RE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")  # CommonMark: thụt ≤ 3 cách (tab = thụt 4 → không phải rào)
FENCE_CLOSE_RE = re.compile(r" {0,3}(`{3,}|~{3,})[ \t]*")
HUMAN = "không"
DEFER = " · việc khác trong lúc chờ: `xt.py loop defer --task <ID> --reason …` rồi làm tiếp"
INIT = " · chưa có vòng để hoãn task: `xt.py loop init --plan <PLAN>` trước, rồi làm việc khác trong lúc chờ"
# Thẻ `ui:` trong nhóm ngoặc của dòng task: mọi giá trị khác `no` (kể cả rỗng, `true`, `có`) là giao diện (chặt hơn).
# Thẻ `design:` (ADR-0168): `no` = không giữ; đúng chữ `prototype` = task dựng bản trình; mọi giá trị khác là giữ.
UI_TAG_RE = re.compile(r"\bui\s*:([^,;]*)", re.I)
DESIGN_TAG_RE = re.compile(r"\bdesign\s*:([^,;]*)", re.I)
PROTOTYPE = "prototype"
HASH_RE = re.compile(r"[0-9a-f]{64}")  # `evidence_sha256`: sha256 nội dung tệp bằng chứng lúc trình (ADR-0107)
CLIENT = "khách"
HUMAN_ONLY = "chỉ người — chủ dự án chạy ở terminal riêng, ngoài phiên agent; agent không tự duyệt thiết kế (ADR-0106)"
STICKY = f"sổ {LEDGER} đã có — dòng khai không nới được (ADR-0108)"


class DesignError(Exception):
    """Lệnh thiết kế bị từ chối hoặc sổ hỏng: một dòng cho người, không ghi sổ."""


def empty() -> Doc:
    return {"schema": SCHEMA, "status": "none", "submitted": None, "history": []}


def _evidence_ok(value: Any) -> bool:
    path = PurePosixPath(str(value))
    return isinstance(value, str) and bool(value) and not path.is_absolute() and ".." not in path.parts


def _submit(core: ModuleType, ev: Doc, r: Doc) -> str:
    if r["status"] == "awaiting_approval":
        return "`submit` khi đang chờ duyệt — `reopen` trước"
    sha, evidence, digest = ev.get("sha"), ev.get("evidence"), ev.get("evidence_sha256")
    if not core.COMMIT_SHA_RE.fullmatch(str(sha)) or not _evidence_ok(evidence):
        return "`submit` cần `sha` là SHA commit đầy đủ (40 hoặc 64 hex) và `evidence` là đường tương đối"
    if not HASH_RE.fullmatch(str(digest)):
        return "`submit` cần `evidence_sha256` 64 hex (ADR-0107; sổ trước ADR-0107 → người xoá sổ, agent trình lại)"
    r.update(status="awaiting_approval", submitted={"sha": sha, "evidence": evidence, "evidence_sha256": digest})
    return ""


def _reopen(core: ModuleType, ev: Doc, r: Doc) -> str:
    if r["status"] != "awaiting_approval" or not isinstance(ev.get("reason"), str) or not ev["reason"]:
        return "`reopen` chỉ khi đang chờ duyệt, cần `reason`"
    r.update(status="none", submitted=None)
    return ""


def _approve(core: ModuleType, ev: Doc, r: Doc) -> str:
    by = ev.get("by")
    if r["status"] != "awaiting_approval" or ev.get("sha") != r["submitted"]["sha"]:
        return "`approve` chỉ ngay khi đang chờ duyệt, đúng `sha` đã trình"
    if not isinstance(by, str) or not by.strip() or by.strip().casefold() == "agent":
        return "`approve` cần `by` là người (không phải agent)"
    r.update(status="approved", submitted=None)
    return ""


REPLAY: dict[str, Callable[[ModuleType, Doc, Doc], str]] = {"submit": _submit, "reopen": _reopen, "approve": _approve}


def _replay(core: ModuleType, ev: Any, r: Doc) -> str:
    if not isinstance(ev, dict) or not isinstance(ev.get("at"), str) or not ev["at"]:
        return "sự kiện phải là object có `at`"
    step = REPLAY.get(str(ev.get("event")))
    return step(core, ev, r) if step else f"`event` lạ: {ev.get('event')!r}"


def problem(core: ModuleType, led: Any) -> str:
    """Lý do sổ không hợp lệ; '' = hợp lệ. Phát lại `history` theo thứ tự phải ra đúng `status`/`submitted`."""
    if not isinstance(led, dict) or led.get("schema") != SCHEMA:
        return f"không phải object `schema: {SCHEMA}`"
    if led.get("status") not in STATUSES or not isinstance(led.get("history"), list):
        return "`status` phải " + "|".join(STATUSES) + ", `history` phải là list"
    r: Doc = {"status": "none", "submitted": None}
    for i, ev in enumerate(led["history"]):
        why = _replay(core, ev, r)
        if why:
            return f"history[{i}]: {why}"
    if (r["status"], r["submitted"]) != (led["status"], led.get("submitted")):
        return f"lịch sử dựng ra `{r['status']}`/{r['submitted']}, sổ ghi `{led['status']}`/{led.get('submitted')}"
    return ""


def read(core: ModuleType, base: Path) -> Doc:
    """Sổ thiết kế; vắng → `none` (xoá sổ chỉ khoá lại, không mở khoá). Hỏng → DesignError (fail-closed)."""
    p = base / LEDGER
    if not p.exists():
        return empty()
    try:
        led = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        raise DesignError(f"{LEDGER} không đọc được: {exc} — người sửa hoặc khôi phục từ git") from None
    why = problem(core, led)
    if why:
        raise DesignError(f"{LEDGER} hỏng: {why} — người sửa hoặc khôi phục từ git (ADR-0106)")
    return dict(led)


def update(core: ModuleType, base: Path, fn: Callable[[Doc], Doc]) -> Doc:
    """Đọc–sửa–ghi trong khoá `state.lock` như sổ giai đoạn; sổ mới phải hợp lệ; thư mục cha symlink → từ chối."""
    links = [q.as_posix() for q in PurePosixPath(LEDGER).parents if q != PurePosixPath(".") and (base / q).is_symlink()]
    if links:
        raise DesignError(f"{links[-1]} là symlink — không ghi sổ thiết kế xuyên liên kết ra ngoài dự án")
    with core._state_lock(base):
        new = fn(read(core, base))
        why = problem(core, new)
        if why:  # lỗi lập trình: chặn trước khi ghi sổ sai
            raise DesignError(f"chuyển trạng thái thiết kế tạo sổ sai: {why}")
        p = base / LEDGER
        p.parent.mkdir(parents=True, exist_ok=True)
        fresh = not p.exists()
        p.touch()
        try:
            core.write_atomic(p, json.dumps(new, ensure_ascii=False, indent=2) + "\n", keep_mode=True)
        except BaseException:
            if fresh:
                p.unlink(missing_ok=True)
            raise
        return new


def _event(core: ModuleType, led: Doc, kind: str, **extra: Any) -> None:
    led["history"].append({"event": kind, **extra, "at": str(core.now_iso())})


def submit(core: ModuleType, led: Doc, sha: str, evidence: str, digest: str) -> Doc:
    if led["status"] == "awaiting_approval":
        pending = led["submitted"]["sha"][:12]
        raise DesignError(f"đã trình bản {pending}, đang chờ người duyệt — sửa: `stage design-reopen --reason …` trước")
    first = next((event["evidence"] for event in led["history"] if event["event"] == "submit"), evidence)
    if evidence != first:
        raise DesignError(f"bản trình phải dùng cùng đường bằng chứng đã đăng ký: {first}")
    sub = {"sha": sha, "evidence": evidence, "evidence_sha256": digest}
    led.update(status="awaiting_approval", submitted=sub)
    _event(core, led, "submit", **sub)
    return led


def reopen(core: ModuleType, led: Doc, reason: str) -> Doc:
    if led["status"] != "awaiting_approval":
        raise DesignError("chỉ mở lại bản thiết kế đang chờ duyệt")
    led.update(status="none", submitted=None)
    _event(core, led, "reopen", reason=reason)
    return led


def approve(core: ModuleType, base: Path, led: Doc, sha: str, by: str, note: str) -> Doc:
    if led["status"] != "awaiting_approval":
        raise DesignError("không có bản thiết kế chờ duyệt — agent trình bằng `stage design-submit` trước")
    want = str(led["submitted"]["sha"])
    if len(sha) < 7 or not want.startswith(sha.lower()):
        raise DesignError(f"--sha {sha!r} không phải ≥ 7 ký tự đầu của bản đã trình ({want[:12]})")
    drift = _drift(base, led["submitted"])  # trong khoá: người duyệt đúng nội dung đã trình, không phải bản sửa sau đó
    if drift:
        raise DesignError(drift)
    led.update(status="approved", submitted=None)
    _event(core, led, "approve", sha=want, by=by, note=note)
    return led


def evidence_path(core: ModuleType, base: Path, raw: str) -> str:
    """Đường tương đối (POSIX) của tệp bằng chứng: trong dự án, không symlink, đã commit ở HEAD."""
    full = Path(raw) if Path(raw).is_absolute() else base / raw
    try:
        rel = full.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        raise DesignError(f"bằng chứng {raw!r} nằm ngoài dự án") from None
    if full.is_symlink() or not full.is_file():
        raise DesignError(f"bằng chứng {raw!r} không phải tệp thường trong cây")
    r = core._stage_git(base, "cat-file", "-t", f"HEAD:{rel}")
    if r.returncode != 0 or r.stdout.strip() != "blob":
        raise DesignError(f"bằng chứng {rel} chưa commit — commit mockup/ảnh rồi trình")
    return rel


def _clean(line: str) -> str:
    """Dòng như người đọc thấy: bỏ ký tự định dạng vô hình (ZW, BOM), ký tự điều khiển thành cách, chữ thường, NFKC
    (NBSP, `：` toàn khổ), gộp khoảng trắng."""
    shown = "".join(" " if unicodedata.category(c) == "Cc" else c for c in line if unicodedata.category(c) != "Cf")
    return " ".join(unicodedata.normalize("NFKC", shown.casefold()).split())


def _fence_open(line: str) -> str:
    """Rào mở (```…/~~~…) của dòng; '' = không phải rào. Rào backtick có info string chứa backtick không phải rào."""
    m = FENCE_OPEN_RE.fullmatch(line)
    return "" if not m or (m[1][0] == "`" and "`" in m[2]) else str(m[1])


def _closes(line: str, fence: str) -> bool:
    """Rào đóng theo CommonMark: cùng ký tự, dài ≥ rào mở, sau đó chỉ khoảng trắng (không info string)."""
    m = FENCE_CLOSE_RE.fullmatch(line)
    return m is not None and m[1][0] == fence[0] and len(m[1]) >= len(fence)


def _lines(text: str) -> list[tuple[str, bool]]:
    """(dòng markdown gốc, nằm trong code fence ``` / ~~~ kể cả dòng rào). Rào nhận trên dòng gốc như CommonMark (ký tự
    vô hình trước ``` → không phải rào); rào không đóng thì kéo tới hết tệp."""
    out: list[tuple[str, bool]] = []
    fence = ""
    for raw in LINE_BREAK_RE.split(text):
        if fence:
            fence = "" if _closes(raw, fence) else fence
            out.append((raw, True))
        else:
            fence = _fence_open(raw)
            out.append((raw, bool(fence)))
    return out


def _value(rest: str) -> str:
    word = VALUE_RE.match(rest)
    return word[0] if word else ""


def _plain(text: str) -> str:
    """Chữ bỏ dấu (`khách` → `khach`) để tìm chữ `khách` không phân biệt dấu."""
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def _entry(rest: str) -> tuple[str, str]:
    """(giá trị, ghi chú lý do coi như `khách`) của một dòng khai; `rest` = phần sau nhãn."""
    sep = SEP_RE.match(rest)
    if not sep:
        return CLIENT, f"dòng `duyệt thiết kế{rest}` không tách nhãn và giá trị bằng `:` hay `|`"
    value = _value(sep[1])
    if value == HUMAN and CLIENT_WORD_RE.search(_plain(sep[1])):
        return CLIENT, f"giá trị `{sep[1]}` có chữ `{CLIENT}`"
    return value, "" if value in (CLIENT, HUMAN) else f"giá trị lạ `{value}`"


def _declares(raw: str) -> list[tuple[str, str]]:
    """[(giá trị, ghi chú)] nếu dòng `raw` (đã `_clean`) mở đầu bằng nhãn, không thì []."""
    m = LABEL_RE.match(_clean(raw))
    return [_entry(m[1])] if m else []


def _line_entries(raw: str, fenced: bool) -> list[tuple[str, str]]:
    """Dòng khai của một dòng markdown: chính dòng đó, GỘP HỢP mỗi đoạn `raw.splitlines()` có giá trị khác `không`
    (U+2028/2029, VT, FF, NEL, FS/GS/RS: markdown không ngắt, `splitlines()` ngắt — đoạn nào là dòng khai vẫn tính).
    Đoạn `không` bỏ qua vì không đổi kết quả: thêm dòng khai không bao giờ mở khoá. Code fence chỉ GIẤU dòng giá trị
    `không` (ví dụ như mẫu `PROJECT.md`)."""
    pieces = raw.splitlines()
    found = _declares(raw) + [e for p in pieces if len(pieces) > 1 for e in _declares(p) if e[0] != HUMAN]
    where = f"dòng `{_clean(raw)}` trong code fence vẫn tính" if fenced else ""
    return [(value, note or where) for value, note in found if not (fenced and value == HUMAN)]


def _entries(text: str) -> list[tuple[str, str]]:
    """(giá trị, ghi chú) mọi dòng khai. Dòng trong rào có giá trị khác `không` vẫn tính kèm ghi chú (fail-closed: rào
    quên đóng hay rào trong comment HTML/`<pre>` không giấu được dòng khai thật). Nhờ vậy đọc rào sai chỉ đổi ghi chú,
    không bao giờ nới khoá."""
    return [e for raw, fenced in _lines(text) for e in _line_entries(raw, fenced)]


def declared(core: ModuleType, base: Path) -> tuple[bool, str]:
    """(dự án khai khách duyệt thiết kế, ghi chú). Sổ `DESIGN.json` đã có (kể cả hỏng, rỗng, symlink gãy) → khách bất
    kể `PROJECT.md`: dự án từng trình thì không rút khai báo được (ADR-0108). Chưa có sổ → theo dòng khai."""
    client, note = _declared_line(base)
    if client:
        return client, note
    try:
        (base / LEDGER).lstat()
    except FileNotFoundError:
        return client, note
    except OSError as exc:
        return True, f"không đọc được {LEDGER} ({exc}) — coi như đã đăng ký duyệt thiết kế"
    return True, STICKY


def _declared_line(base: Path) -> tuple[bool, str]:
    """Theo dòng khai ở `PROJECT.md`. Vắng `PROJECT.md`/dòng khai → không; giá trị đúng `không` → không. Giá trị khác
    (`khách hàng` → `khách`; rỗng/lạ, `không` kèm chữ `khách`, nhãn không tách bằng `:`/`|`, dòng khác `không` trong
    code fence → kèm ghi chú), không đọc được hay khai mâu thuẫn → khách (chặt hơn). Dòng trong comment HTML đọc như
    dòng thường."""
    p = base / PROJECT_FILE
    try:
        p.lstat()
    except FileNotFoundError:
        return False, ""
    except OSError as exc:
        return True, f"không đọc được {PROJECT_FILE} ({exc}) — coi như khai `Duyệt thiết kế: {CLIENT}`"
    try:
        text = p.read_text(encoding="utf-8-sig")  # BOM đầu tệp không phải nội dung (rào ngay sau BOM vẫn là rào)
    except (OSError, UnicodeDecodeError) as exc:
        return True, f"không đọc được {PROJECT_FILE} ({exc}) — coi như khai `Duyệt thiết kế: {CLIENT}`"
    entries = _entries(text)
    why = next((f" ({n})" for _, n in entries if n), "")
    if len({v for v, _ in entries}) > 1:
        return True, f"{PROJECT_FILE} khai `Duyệt thiết kế` mâu thuẫn{why} — coi như `{CLIENT}`; sửa còn một dòng"
    if not entries or entries[0][0] == HUMAN:
        return False, ""
    fix = f" — coi như `{CLIENT}`; ghi `Duyệt thiết kế: {CLIENT}` hoặc `: {HUMAN}`"
    return True, f"{PROJECT_FILE} khai `Duyệt thiết kế`{why}{fix}" if why else ""


def file_sha256(base: Path, rel: str) -> str:
    """sha256 nội dung tệp bằng chứng ở cây làm việc; vắng, symlink, không phải tệp thường hay không đọc được → ''."""
    p = base / rel
    if p.is_symlink() or not p.is_file():
        return ""
    try:
        with open(p, "rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest()
    except OSError:
        return ""


def _drift(base: Path, sub: Doc) -> str:
    """'' khi tệp bằng chứng hiện tại đúng hash nội dung ghi lúc trình. Gắn với nội dung, không với lịch sử git: squash,
    rebase, clone nông giữ hiệu lực; `git revert` sổ về lời duyệt cũ, sửa/xoá/thay symlink mockup → khoá (ADR-0107)."""
    evidence = sub["evidence"]
    if file_sha256(base, evidence) == sub["evidence_sha256"]:
        return ""
    return (
        f"bản bằng chứng {evidence} đã đổi sau khi trình/duyệt (hash nội dung lệch hoặc tệp mất) — trả đúng nội dung,"
        " hoặc trình lại: `xt.py stage design-reopen --reason …` (nếu đang chờ duyệt) rồi `stage design-submit`"
    )


def lock_reason(core: ModuleType, base: Path) -> str:
    """Lý do task cần duyệt thiết kế bị khoá; '' = không khoá (không khai khách, hoặc bản đã duyệt còn đúng hash nội dung). Sổ có
    (kể cả hỏng) → khách theo `declared` (ADR-0108), sổ hỏng → khoá. Sổ `approved` hợp lệ: `history[-2]` là `submit`
    của bản đã duyệt, khoá mở chỉ khi tệp bằng chứng còn đúng hash của lần trình đó (ADR-0107)."""
    client, note = declared(core, base)
    if not client:
        return ""
    tail = f" ({note})" if note else ""
    try:
        led = read(core, base)
    except DesignError as exc:
        return f"{exc}{tail}"
    head = f"task giao diện hoặc phụ thuộc thiết kế (`ui: yes`/`design: yes`) chờ khách duyệt thiết kế{tail} — "
    if led["status"] == "approved":
        drift = _drift(base, led["history"][-2])
        return head + drift if drift else ""
    exit_hint = DEFER if (core.read_state(base) or {}).get("plan") else INIT  # chưa `loop init`: `loop defer` cũng rc 2
    if led["status"] == "awaiting_approval":
        sha = led["submitted"]["sha"][:12]
        wait = f"chờ người duyệt bản {sha}: `xt.py stage approve --design --sha {sha} --note …` (ADR-0106){exit_hint}"
        return head + (_drift(base, led["submitted"]) or wait)
    return (
        head
        + f"trình bản thiết kế: `xt.py stage design-submit --evidence <tệp>` rồi chờ người `stage approve --design`{exit_hint}"
    )


def _tag_values(core: ModuleType, task: Doc, pattern: re.Pattern[str]) -> list[str]:
    """Giá trị (chữ thường, bỏ khoảng trắng hai đầu) của mọi thẻ khớp `pattern` trong nhóm ngoặc của dòng task (trước
    `Gate:`, bỏ span backtick) như `topo:`/`files:`; ngoặc chưa đóng vẫn tính (chặt hơn)."""
    rest = str(task.get("rest") or "")
    gate = core.GATE_RE.search(rest)
    head = core.PLAN_CODE_SPAN_RE.sub(" ", rest[: gate.start()] if gate else rest)
    groups, unclosed = core._paren_groups(head)
    return [m[1].strip().casefold() for group in [*groups, unclosed or ""] for m in pattern.finditer(group)]


def is_ui(core: ModuleType, task: Doc) -> bool:
    """Thẻ `ui:` khác `no` trong nhóm ngoặc của dòng task."""
    return any(value != "no" for value in _tag_values(core, task, UI_TAG_RE))


def is_prototype(core: ModuleType, task: Doc) -> bool:
    """Task dựng bản trình (ADR-0168): có thẻ `design:` và mọi thẻ `design:` đều đúng chữ `prototype`. Khai lẫn giá trị
    khác (`design: prototype; design: yes`) không phải prototype — cách hiểu chặt hơn."""
    values = _tag_values(core, task, DESIGN_TAG_RE)
    return bool(values) and all(value == PROTOTYPE for value in values)


def is_design_gated(core: ModuleType, task: Doc) -> bool:
    """Task bị giữ tới khi duyệt thiết kế: `ui: yes` hoặc `design:` khác `no`/`prototype`. Task `design: prototype` dựng
    chính bản được đem trình nên không bị giữ, kể cả khi kèm `ui: yes` (ADR-0168 bổ sung ADR-0106 §5)."""
    if is_prototype(core, task):
        return False
    return is_ui(core, task) or any(v not in ("no", PROTOTYPE) for v in _tag_values(core, task, DESIGN_TAG_RE))


def hold(core: ModuleType, base: Path, ready: list[Doc]) -> tuple[list[Doc], dict[str, str]]:
    """(task còn giao được, {task cần duyệt thiết kế bị giữ: lý do}) cho `loop next` và `plan waves`."""
    gated = [t for t in ready if is_design_gated(core, t)]
    why = lock_reason(core, base) if gated else ""
    if not why:
        return ready, {}
    return [t for t in ready if t not in gated], {str(t["id"]): why for t in gated}


def waves(core: ModuleType, base: Path, tasks: list[Doc], deferred: Doc, limit: int) -> Doc:
    """`plan waves` không `--handoff`: task cần duyệt thiết kế bị giữ vào `blocked` kèm lý do khoá (lan sang task `sau:` nó)
    bằng cùng `hold` và cùng cách ghi lý do như `--handoff`."""
    held = hold(core, base, tasks)[1]
    out: Doc = core.plan_waves(tasks, {**deferred, **held}, limit)
    for block in out["blocked"]:
        block["reason"] = held.get(block["id"], block["reason"])
    return out


def defer_held(core: ModuleType, base: Path, st: Doc) -> Doc:
    """Bản sao `st` cho verdict (không ghi đĩa): task cần duyệt thiết kế mở đang bị giữ tính như `loop defer` — verdict không dẫn
    agent vào task khoá rồi `loop record` exit 2; chỉ còn chúng → `done-pending-human` kèm lý do khoá."""
    deferred = core._deferred(st)
    tasks = [t for t in core._plan_tasks(base, st) if t["state"] == " "]
    held = hold(core, base, [t for t in tasks if t["id"] not in deferred])[1]
    if not held:
        return st
    waiting: dict[str, list[str]] = {}
    for task in tasks:
        for dependency in task["after"]:
            waiting.setdefault(dependency, []).append(task["id"])
    pending = list(held)
    while pending:
        dependency = pending.pop()
        for task_id in waiting.get(dependency, []):
            if task_id not in held:
                held[task_id] = f"chờ {dependency} được mở khoá thiết kế"
                pending.append(task_id)
    return {**st, "deferred": {**{k: {"reason": why, "at": core.now_iso()} for k, why in held.items()}, **deferred}}


def record_problem(core: ModuleType, base: Path, st: Doc, task: str) -> str:
    """Lý do `loop record` từ chối `task`; '' = nhận. Đang khoá mà PLAN của vòng không đọc được → từ chối (không biết
    `task` có thẻ `ui: yes` hoặc `design: yes` hay không — fail-closed)."""
    why = lock_reason(core, base)
    if not why:
        return ""
    plan = base / str(st.get("plan") or "")
    try:
        tasks = core.parse_plan(plan) if st.get("plan") and plan.is_file() else None
    except UnicodeDecodeError:
        tasks = None
    if tasks is None:
        return f"PLAN của vòng không đọc được — không biết {task} có thẻ `ui: yes` hoặc `design: yes` hay không; {why}"
    return why if any(t["id"] == task and is_design_gated(core, t) for t in tasks) else ""


def _check(core: ModuleType, base: Path, as_json: bool) -> int:
    try:
        led = read(core, base)
    except DesignError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2
    client, note = declared(core, base)
    reason = lock_reason(core, base)
    if as_json:
        out = {"ledger": LEDGER, "client": client, "note": note, "design": led, "ok": not reason, "reason": reason}
        print(json.dumps(out, ensure_ascii=False))
    else:
        print(f"Duyệt thiết kế: {CLIENT if client else 'không'} · {LEDGER}: {led['status']}")
        print(f"  ✗ {reason}" if reason else "  ✓ task cần duyệt thiết kế không bị khoá")
    return 1 if reason else 0


def _transition(core: ModuleType, args: argparse.Namespace, base: Path) -> Callable[[Doc], Doc]:
    """Hàm chuyển trạng thái; kiểm người/agent, HEAD sạch và bằng chứng TRƯỚC khi lấy khoá."""
    if args.stage_cmd == "design-submit":
        sha = str(core._stage_clean_head(base))
        rel = evidence_path(core, base, args.evidence)
        digest = file_sha256(base, rel)  # cây sạch: = nội dung ở HEAD; '' (không đọc được) → sổ mới sai, không ghi
        if core._stage_clean_head(base) != sha:
            raise DesignError("HEAD đổi trong lúc đọc bằng chứng; kiểm tra cây rồi trình lại")
        return lambda led: submit(core, led, sha, rel, digest)
    if args.stage_cmd == "design-reopen":
        return lambda led: reopen(core, led, args.reason)
    if core.agent_session():
        raise DesignError(f"`stage approve --design` {HUMAN_ONLY}")
    by = str(core._stage_by(base))
    return lambda led: approve(core, base, led, args.sha, by, args.note)


def cmd(core: ModuleType, args: argparse.Namespace, base: Path) -> int:
    """`stage design-submit|design-reopen|design-check` và `stage approve --design` (ADR-0106)."""
    if args.stage_cmd == "design-check":
        return _check(core, base, args.json)
    try:
        led = update(core, base, _transition(core, args, base))
    except (DesignError, core.StageError) as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2
    sub = led["submitted"]
    print(f"{LEDGER}: {led['status']}" + (f" · bản {sub['sha'][:12]}: {sub['evidence']}" if sub else ""))
    print(f"  → commit + push `{LEDGER}` (trình/duyệt chỉ có hiệu lực khi sổ lên git)")
    return 0
