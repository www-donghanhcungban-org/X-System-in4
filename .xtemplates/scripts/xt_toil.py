"""Công cụ tất định thay việc AI lặp (CE-09, T-5507; SPEC-deterministic-toil).

Bốn lệnh con, đều opt-in (không hook hay vòng nào tự gọi; đường lùi là làm tay như cũ):
`measure` đếm việc lặp trong transcript của host theo mẫu lệnh chuẩn hoá (chỉ số đếm, không in nội dung);
`merge-main` gộp nhánh đích vào nhánh hiện tại bằng `git merge --no-ff --no-commit` rồi gọi `resolve`;
`resolve` gỡ xung đột đang mở chỉ khi mọi khối là hai phía cùng thêm mục danh sách một dòng trên gốc rỗng (giữ cả hai),
mọi trường hợp khác để nguyên và báo; `audit-restamp` đóng dấu lại SHA, ngày, ghi chú mốc ở bảng `## Nhóm` của sổ audit
rồi chạy `audit check --strict`, lỗi mới thì trả lại tệp cũ; `pr-body` in thân PR từ commit và bằng chứng Gate.
Không lệnh nào commit, push, đổi lịch sử hay ghi sổ có guard (`DECISIONS*.md`, `GO-NO-GO*.md`, `.autopilot/`). Chỉ stdlib.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import fnmatch
import json
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # `xt`, `xt_cost_ingest` cạnh tệp này

import xt
import xt_cost_ingest

Doc = dict[str, Any]
DEFAULT_FILES = ("CHANGELOG.md",)
PROTECTED = ("decisions*.md", "go-no-go*.md")  # sổ có guard: chỉ người/Edit gỡ, máy không ghi
ITEM_RE = re.compile(r"- \S.*")
MARK = {"<": "<<<<<<<", "|": "|||||||", "=": "=======", ">": ">>>>>>>"}
SHA_RE = re.compile(r"[0-9a-f]{40}")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
GROUP_HEADER = ("#", "Mã", "Nhóm", "Trạng thái", "SHA", "Ngày", "Ghi chú")
RESTAMP_STATES = ("đã quét", "rút gọn")
TYPE_RE = re.compile(r"^(feat|fix|refactor|docs|test|chore|ci|perf|build|style)(\([^)]*\))?!?:")
STATUS = "docs/ops/AUDIT-STATUS.md"


class ToilError(Exception):
    """Điều kiện tiên quyết sai: không làm gì, exit 2."""


def git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)


def git_bytes(root: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)


def repo_root(start: Path) -> Path:
    r = git(start, "rev-parse", "--show-toplevel")
    if r.returncode != 0:
        raise ToilError(f"{start} không nằm trong repo git")
    return Path(r.stdout.strip())


# --------------------------------------------------------------------------- gỡ xung đột


@dataclasses.dataclass
class Block:
    """Một khối xung đột dạng diff3; `line` là số dòng (1-based) của dấu mở trong văn bản đã gộp."""

    line: int
    ours: list[str] = dataclasses.field(default_factory=list)
    base: list[str] | None = None
    theirs: list[str] = dataclasses.field(default_factory=list)


def _marker(line: str) -> str:
    """Loại dấu xung đột (`<`, `|`, `=`, `>`) hoặc rỗng; dấu phải đứng đầu dòng, theo sau là hết dòng hoặc khoảng trắng."""
    body = line.rstrip("\r\n")
    for kind, mark in MARK.items():
        if body == mark or (kind != "=" and body.startswith(mark + " ")):
            return kind
    return ""


NEXT = {"": "<", "<": "|=", "|": "=", "=": ">"}  # dấu được phép kế tiếp theo trạng thái


def split_blocks(text: str) -> list[str | Block]:
    """Văn bản gộp → dãy đoạn thường (chuỗi) và khối xung đột. Dấu sai thứ tự hay khối không đóng → ValueError."""
    out: list[str | Block] = []
    state, block = "", Block(0)
    for no, line in enumerate(text.splitlines(keepends=True), 1):
        kind = _marker(line)
        if not state and kind != "<":  # ngoài khối: `=======` là gạch chân tiêu đề Markdown, không phải dấu
            kind = ""
        if kind and kind not in NEXT[state]:
            raise ValueError(f"dòng {no}: dấu xung đột `{MARK[kind]}` sai thứ tự")
        if kind == "<":
            state, block = "<", Block(no)
        elif kind == "|":
            state, block.base = "|", []
        elif kind == "=":
            state = "="
        elif kind == ">":
            state = ""
            out.append(block)
        else:
            _add_line(out, state, block, line)
    if state:
        raise ValueError(f"dòng {block.line}: khối xung đột không đóng")
    return out


def _add_line(out: list[str | Block], state: str, block: Block, line: str) -> None:
    if state == "<":
        block.ours.append(line)
    elif state == "|":
        assert block.base is not None
        block.base.append(line)
    elif state == "=":
        block.theirs.append(line)
    elif out and isinstance(out[-1], str):
        out[-1] += line
    else:
        out.append(line)


def _single_items(lines: Sequence[str]) -> bool:
    """Có ít nhất một mục `- …` và mọi dòng là mục một dòng hoặc dòng trống phân cách (dòng thụt lề = mục nhiều dòng)."""
    bodies = [ln.rstrip("\r\n") for ln in lines]
    return any(bodies) and all(not b or ITEM_RE.fullmatch(b) for b in bodies)


def block_problem(block: Block) -> str:
    """Lý do không tự gỡ được, rỗng khi gỡ được: gốc phải có và rỗng, hai phía đều chỉ gồm mục danh sách một dòng."""
    if block.base is None:
        return "thiếu phần gốc (không phải dạng diff3) — không biết hai phía cùng thêm hay cùng sửa"
    if block.base:
        return "gốc có nội dung: hai phía cùng sửa một chỗ, không phải cùng thêm"
    if not _single_items(block.ours) or not _single_items(block.theirs):
        return "một phía có dòng không phải mục danh sách một dòng (`- …`)"
    return ""


def _joined(block: Block, ours_first: bool) -> str:
    first, second = (block.ours, block.theirs) if ours_first else (block.theirs, block.ours)
    seen = {
        body for ln in first if (body := ln.rstrip("\r\n"))
    }  # dòng trong khối luôn có xuống dòng: dấu đóng theo sau
    return "".join([*first, *(ln for ln in second if ln.rstrip("\r\n") not in seen)])


def resolve_text(text: str, ours_first: bool = False) -> tuple[str, list[str]]:
    """Gỡ mọi khối của văn bản diff3: giữ cả hai phía, mặc định phía nhánh đích trước rồi phía mình (thứ tự đa số lần gỡ
    tay, SPEC §3), bỏ dòng trùng nguyên văn. Có khối không gỡ được → trả văn bản gốc và danh sách lý do (không gỡ một
    phần). Không có khối → trả nguyên văn, luỹ đẳng."""
    try:
        parts = split_blocks(text)
    except ValueError as exc:
        return text, [str(exc)]
    problems = [f"dòng {p.line}: {why}" for p in parts if isinstance(p, Block) and (why := block_problem(p))]
    if problems:
        return text, problems
    return "".join(p if isinstance(p, str) else _joined(p, ours_first) for p in parts), []


def protected(rel: str) -> bool:
    name = rel.rsplit("/", 1)[-1].lower()
    return rel.startswith(".autopilot/") or any(fnmatch.fnmatchcase(name, pat) for pat in PROTECTED)


def unmerged(root: Path) -> dict[str, set[int]]:
    """Đường dẫn đang xung đột → các stage có mặt (1 gốc, 2 mình, 3 phía kia)."""
    out: dict[str, set[int]] = {}
    for entry in git(root, "ls-files", "-u", "-z").stdout.split("\0"):
        if "\t" in entry:
            meta, path = entry.split("\t", 1)
            out.setdefault(path, set()).add(int(meta.split()[2]))
    return out


def _stage_text(root: Path, stage: int, path: str) -> str:
    r = git_bytes(root, "show", f":{stage}:{path}")
    if r.returncode != 0:
        raise ValueError(f"không đọc được stage {stage}")
    return r.stdout.decode("utf-8")


def merged_diff3(root: Path, path: str, tmp: Path) -> str:
    """Gộp lại ba stage bằng `git merge-file --diff3` để có phần gốc của mọi khối (tệp làm việc có thể không phải diff3)."""
    names = []
    for stage, label in ((2, "ours"), (1, "base"), (3, "theirs")):
        p = tmp / label
        p.write_text(_stage_text(root, stage, path), encoding="utf-8", newline="")
        names.append(str(p))
    r = git_bytes(root, "merge-file", "-p", "--diff3", "-L", "ours", "-L", "base", "-L", "theirs", *names)
    if r.returncode < 0 or r.returncode > 127:
        raise ValueError("git merge-file lỗi")
    return r.stdout.decode("utf-8")


def resolve_path(root: Path, path: str, stages: set[int], dry_run: bool, ours_first: bool = False) -> list[str]:
    """Gỡ một tệp; trả lý do khi không gỡ (tệp để nguyên như git để lại)."""
    if protected(path):
        return ["sổ có guard — gỡ tay bằng Edit"]
    if stages != {1, 2, 3}:
        return ["không đủ ba phía (thêm/xoá ở một phía) — gỡ tay"]
    try:
        with tempfile.TemporaryDirectory(prefix="xt-toil-") as tmp:
            text = merged_diff3(root, path, Path(tmp))
    except (ValueError, UnicodeDecodeError, OSError) as exc:
        return [f"không dựng được bản diff3: {exc}"]
    resolved, problems = resolve_text(text, ours_first)
    if problems or dry_run:
        return problems
    xt.write_atomic(root / path, resolved, keep_mode=True)
    if git(root, "add", "--", path).returncode != 0:
        return ["đã gỡ nhưng `git add` lỗi — chạy tay"]
    return []


def resolve(
    root: Path, files: Iterable[str], dry_run: bool = False, ours_first: bool = False
) -> tuple[list[str], dict[str, list[str]]]:
    """Gỡ các tệp xung đột thuộc `files`; trả (đã gỡ, tệp còn lại → lý do). Không còn xung đột → ([], {})."""
    allowed, done, left = set(files), [], {}
    for path, stages in sorted(unmerged(root).items()):
        outside = ["ngoài danh sách tự gỡ (--file)"]
        why = resolve_path(root, path, stages, dry_run, ours_first) if path in allowed else outside
        if why:
            left[path] = why
        else:
            done.append(path)
    return done, left


def _report_resolve(done: list[str], left: dict[str, list[str]], dry_run: bool) -> int:
    verb = "gỡ được (chạy thử, chưa ghi)" if dry_run else "đã gỡ và `git add`"
    for path in done:
        print(f"✓ {path}: {verb}")
    for path, why in left.items():
        print(f"✗ {path}: " + "; ".join(why))
    if left:
        print("→ còn xung đột: gỡ tay các tệp trên, hoặc `git merge --abort` để về trước khi gộp")
        return 1
    print(
        "→ không còn xung đột; xem lại `git diff --cached` rồi tự `git commit --no-edit`"
        if done
        else "✓ không có xung đột"
    )
    return 0


def cmd_resolve(args: argparse.Namespace) -> int:
    root = repo_root(Path(args.project))
    done, left = resolve(root, args.file or DEFAULT_FILES, args.dry_run, args.ours_first)
    return _report_resolve(done, left, args.dry_run)


def _merge_preflight(root: Path, ref: str) -> None:
    branch = git(root, "symbolic-ref", "--quiet", "--short", "HEAD").stdout.strip()
    if not branch:
        raise ToilError("HEAD tách rời — chuyển sang nhánh làm việc trước")
    if branch == ref.rsplit("/", 1)[-1]:
        raise ToilError(f"đang ở nhánh `{branch}` — chỉ gộp vào nhánh làm việc")
    if git(root, "rev-parse", "-q", "--verify", "MERGE_HEAD").returncode == 0:
        raise ToilError("đang có lần gộp dở — dùng `resolve` hoặc `git merge --abort`")
    if git(root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        raise ToilError("cây làm việc có thay đổi chưa commit — commit hoặc cất trước")
    if git(root, "rev-parse", "-q", "--verify", f"{ref}^{{commit}}").returncode != 0:
        raise ToilError(f"không thấy `{ref}` — chạy `git fetch` trước")


def cmd_merge_main(args: argparse.Namespace) -> int:
    root = repo_root(Path(args.project))
    _merge_preflight(root, args.ref)
    if git(root, "merge-base", "--is-ancestor", args.ref, "HEAD").returncode == 0:
        print(f"✓ nhánh đã chứa `{args.ref}` — không cần gộp")
        return 0
    r = git(root, "merge", "--no-ff", "--no-commit", args.ref)
    if r.returncode == 0:
        print(f"✓ gộp `{args.ref}` sạch, chưa commit; xem `git diff --cached` rồi tự `git commit --no-edit`")
        return 0
    if not unmerged(root):
        raise ToilError(f"`git merge` lỗi: {(r.stderr or r.stdout).strip()[:500]}")
    done, left = resolve(root, args.file or DEFAULT_FILES, ours_first=args.ours_first)
    return _report_resolve(done, left, False)


# --------------------------------------------------------------------------- đóng dấu lại sổ audit


@dataclasses.dataclass
class Row:
    index: int  # chỉ số dòng trong tệp
    cells: list[str]


def group_rows(lines: list[str]) -> list[Row]:
    """Dòng dữ liệu của bảng ngay sau `## Nhóm`; tiêu đề phải đúng bảy cột của mẫu, khác thì ValueError (không đoán)."""
    try:
        start = lines.index("## Nhóm")
    except ValueError as exc:
        raise ValueError("thiếu mục `## Nhóm`") from exc
    head = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("|")), None)
    if head is None or tuple(c.strip() for c in lines[head].strip().strip("|").split("|")) != GROUP_HEADER:
        raise ValueError("tiêu đề bảng `## Nhóm` khác mẫu `| # | Mã | Nhóm | Trạng thái | SHA | Ngày | Ghi chú |`")
    rows, i = [], head + 2
    while i < len(lines) and lines[i].startswith("|"):
        cells = lines[i].split("|", len(GROUP_HEADER))  # Ghi chú là cột cuối: giữ nguyên `|` trong đó
        if len(cells) != len(GROUP_HEADER) + 1 or not cells[-1].rstrip().endswith("|"):
            raise ValueError(f"dòng {i + 1}: không tách được bảy cột")
        rows.append(Row(i, [c.strip() for c in cells[1:-1]] + [cells[-1].rstrip()[:-1].strip()]))
        i += 1
    return rows


def restamp_row(row: Row, new: str, day: str, note: str) -> str | None:
    """Dòng mới của nhóm, None khi đã ở mốc này (luỹ đẳng)."""
    no, code, name, state, old, _, old_note = row.cells
    if old == new:
        return None
    mark = f"(mốc `{new[:8]}`: `{old[:8]}..{new[:8]}` {note})"
    cells = [no, code, name, state, new, day, f"{mark} {old_note}".rstrip()]
    return "| " + " | ".join(cells) + " |"


def _check_ancestry(root: Path, rows: list[Row], new: str) -> None:
    for row in rows:
        old = row.cells[4]
        if not SHA_RE.fullmatch(old):
            raise ToilError(f"nhóm {row.cells[1]}: SHA cũ `{old}` không phải SHA đủ 40 ký tự")
        if git(root, "merge-base", "--is-ancestor", old, new).returncode != 0:
            raise ToilError(f"nhóm {row.cells[1]}: `{old[:8]}` không phải tổ tiên của `{new[:8]}` — không đóng dấu lùi")


def plan_restamp(text: str, root: Path, new: str, day: str, note: str, groups: Sequence[str]) -> tuple[str, list[str]]:
    """Văn bản mới và ghi chú bỏ qua. Chỉ nhóm `đã quét`/`rút gọn` được đóng dấu; nhóm khác báo bỏ qua."""
    lines = text.split("\n")
    try:
        rows = group_rows(lines)
    except ValueError as exc:
        raise ToilError(str(exc)) from exc
    wanted = {g.upper() for g in groups}
    unknown = wanted - {r.cells[1] for r in rows}
    if unknown:
        raise ToilError(f"không có nhóm: {', '.join(sorted(unknown))}")
    chosen = [r for r in rows if not wanted or r.cells[1] in wanted]
    skipped = [f"{r.cells[1]}: trạng thái `{r.cells[3]}`" for r in chosen if r.cells[3] not in RESTAMP_STATES]
    chosen = [r for r in chosen if r.cells[3] in RESTAMP_STATES]
    _check_ancestry(root, chosen, new)
    for row in chosen:
        if (line := restamp_row(row, new, day, note)) is not None:
            lines[row.index] = line
    return "\n".join(lines), skipped


def _strict_errors(path: Path) -> set[str]:
    return set(xt.audit_check(path, strict=True)[0])


def _restamp_args(args: argparse.Namespace, root: Path) -> tuple[str, str, str]:
    note = args.note.strip()
    if not note or "|" in note or "\n" in note:
        raise ToilError("--note phải khác rỗng, không có `|` hay xuống dòng (vỡ bảng)")
    day = args.date or datetime.datetime.now(datetime.UTC).date().isoformat()
    if not DATE_RE.fullmatch(day):
        raise ToilError("--date phải dạng YYYY-MM-DD")
    r = git(root, "rev-parse", "-q", "--verify", f"{args.sha}^{{commit}}")
    if r.returncode != 0:
        raise ToilError(f"không thấy commit `{args.sha}`")
    return r.stdout.strip(), day, note


def cmd_audit_restamp(args: argparse.Namespace) -> int:
    root = repo_root(Path(args.project))
    new, day, note = _restamp_args(args, root)
    path = root / args.status
    old_text = path.read_text(encoding="utf-8")
    text, skipped = plan_restamp(old_text, root, new, day, note, args.group or ())
    for why in skipped:
        print(f"· bỏ qua {why} (chỉ đóng dấu nhóm đã quét/rút gọn)")
    if text == old_text:
        print(f"✓ mọi nhóm đã ở `{new[:8]}` — không đổi")
        return 0
    if args.dry_run:
        print(f"✓ chạy thử: sẽ đóng dấu `{new[:8]}` ngày {day}; chưa ghi")
        return 0
    before = _strict_errors(path)
    xt.write_atomic(path, text, keep_mode=True)
    fresh = sorted(_strict_errors(path) - before)
    if fresh:
        xt.write_atomic(path, old_text, keep_mode=True)
        print("✗ `audit check --strict` có lỗi mới, đã trả lại tệp cũ:\n  " + "\n  ".join(fresh), file=sys.stderr)
        return 1
    tail = "xanh" if not before else f"đỏ từ trước ({len(before)} lỗi), không thêm lỗi"
    print(f"✓ đóng dấu `{new[:8]}` ngày {day} ở {args.status}; `audit check --strict`: {tail}")
    return 0


# --------------------------------------------------------------------------- thân PR


def commits(root: Path, base: str) -> list[tuple[str, str]]:
    """(subject, body) của commit không phải merge trong `base..HEAD`, cũ trước."""
    r = git(root, "log", "--reverse", "--no-merges", "--format=%s%x1f%b%x1e", f"{base}..HEAD")
    if r.returncode != 0:
        raise ToilError(f"không đọc được `{base}..HEAD`")
    out = []
    for rec in r.stdout.split("\x1e"):
        if "\x1f" in rec:
            subject, body = rec.split("\x1f", 1)
            out.append((subject.strip(), body.strip()))
    return out


def evidence_lines(root: Path, evidence: Path, tasks: Iterable[str]) -> list[str]:
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    out = []
    for task in sorted(set(tasks)):
        try:
            doc = json.loads((evidence / f"{task}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            out.append(f"- {task}: chưa có bằng chứng Gate")
            continue
        ev_head = str(doc.get("head", ""))
        at = "ở HEAD" if ev_head == head else f"ở `{ev_head[:8]}` (khác HEAD — chạy lại Gate trước khi mở PR)"
        out.append(f"- {task}: `{doc.get('cmd', '')}` → exit {doc.get('exit_code')} {at}")
    return out


def render_body(items: list[tuple[str, str]], gate: list[str]) -> str:
    kinds = {m.group(1) for s, _ in items if (m := TYPE_RE.match(s))}
    desc = []
    for subject, body in items:
        desc.append(f"- {subject}")
        desc += [f"  {ln}" if ln else "" for ln in body.splitlines()]
    tick = {k: "x" if k in kinds else " " for k in ("feat", "fix")}
    other = "x" if kinds - {"feat", "fix"} else " "
    return "\n".join(
        [
            "## Mô tả",
            "",
            *desc,
            "",
            "## Loại thay đổi",
            "",
            f"- [{tick['feat']}] `feat` — module/hồ sơ/ngành/mẫu/công cụ mới",
            f"- [{tick['fix']}] `fix` — sửa nội dung sai, link gãy, lỗi công cụ",
            f"- [{other}] `refactor` / `docs` / `test` / `chore` / `ci`",
            "",
            "## Bằng chứng Gate",
            "",
            *(gate or ["- không có mã task trong commit"]),
            "",
        ]
    )


def cmd_pr_body(args: argparse.Namespace) -> int:
    root = repo_root(Path(args.project))
    items = commits(root, args.base)
    if not items:
        raise ToilError(f"không có commit nào trong `{args.base}..HEAD`")
    tasks = xt_cost_ingest.TASK_RE.findall(" ".join(s + " " + b for s, b in items))
    print(render_body(items, evidence_lines(root, root / args.evidence, tasks)), end="")
    return 0


# --------------------------------------------------------------------------- đo việc lặp

CANDIDATES: dict[str, re.Pattern[str]] = {
    "merge_main": re.compile(
        r"\bgit\s+(merge|rebase)\b[^\n;&|]*\borigin/main\b|\bgit\s+(merge|rebase)\s+--(continue|abort)\b"
        r"|\bgit\s+(checkout|restore)\s+--(ours|theirs)\b"
    ),
    "audit_restamp": re.compile(r"(?s)AUDIT-STATUS.*\(mốc|\(mốc.*AUDIT-STATUS"),
    "pr_body": re.compile(r"\bgh\s+pr\s+(create|edit)\b"),
    "ci_wait": re.compile(r"\bgh\s+(pr\s+checks|run\s+(watch|view|list))\b|\bmerge-watch\b|\bpr\s+next\b|^\s*sleep\b"),
    "ledger_count": re.compile(r"\b(grep\s+-c|wc\s+-l)\b[^\n]*\.md\b"),
}
EDIT_TOOLS = ("Edit", "MultiEdit", "Write")


def _edit_texts(inp: Doc) -> list[str]:
    edits = inp.get("edits")
    texts = [e.get("new_string") for e in edits if isinstance(e, dict)] if isinstance(edits, list) else []
    texts += [inp.get("new_string"), inp.get("content"), inp.get("old_string")]
    return [t for t in texts if isinstance(t, str)]


def classify(name: object, inp: object) -> str:
    """Tên ứng viên của một lần gọi tool, rỗng khi không thuộc ứng viên nào. Chỉ so mẫu, không giữ nội dung."""
    if not isinstance(inp, dict):
        return ""
    if name == "Bash" and isinstance(inp.get("command"), str):
        return next((k for k, rx in CANDIDATES.items() if rx.search(inp["command"])), "")
    if name not in EDIT_TOOLS:
        return ""
    texts = _edit_texts(inp)
    if any("<<<<<<<" in t or ">>>>>>>" in t for t in texts):
        return "merge_main"
    path = inp.get("file_path")
    at_status = isinstance(path, str) and path.endswith("AUDIT-STATUS.md")
    if any(_stamp_text(t) and (at_status or "AUDIT-STATUS" in t) for t in texts):  # sửa tay hoặc viết script sửa
        return "audit_restamp"
    return ""


def _stamp_text(text: str) -> bool:
    """Đoạn ghi mốc nhóm: `(mốc …` hoặc dòng nhóm có SHA đủ 40 ký tự và trạng thái đã quét/rút gọn."""
    return "(mốc `" in text or bool(SHA_RE.search(text)) and any(f"| {s} |" in text for s in RESTAMP_STATES)


@dataclasses.dataclass
class Tally:
    calls: Counter[str] = dataclasses.field(default_factory=Counter)
    runs: dict[str, set[str]] = dataclasses.field(default_factory=dict)
    result_chars: Counter[str] = dataclasses.field(default_factory=Counter)
    out_tokens: Counter[str] = dataclasses.field(default_factory=Counter)
    tool_of: dict[str, str] = dataclasses.field(default_factory=dict)  # tool_use id → ứng viên
    msg_tools: dict[str, Counter[str]] = dataclasses.field(default_factory=dict)  # message id → ứng viên → số
    msg_out: dict[str, int] = dataclasses.field(default_factory=dict)
    all_calls: int = 0


def _on_assistant(msg: Doc, run: str, t: Tally) -> None:
    mid = str(msg.get("id"))
    usage = msg.get("usage")
    out = usage.get("output_tokens") if isinstance(usage, dict) else None
    if isinstance(out, int) and not isinstance(out, bool):
        t.msg_out[mid] = max(t.msg_out.get(mid, 0), out)
    content = msg.get("content")
    for block in content if isinstance(content, list) else []:
        if not (isinstance(block, dict) and block.get("type") == "tool_use") or str(block.get("id")) in t.tool_of:
            continue
        cand = classify(block.get("name"), block.get("input"))
        t.tool_of[str(block.get("id"))] = cand
        t.all_calls += 1
        t.msg_tools.setdefault(mid, Counter())[cand] += 1
        if cand:
            t.calls[cand] += 1
            t.runs.setdefault(cand, set()).add(run)


def _on_user(msg: Doc, t: Tally) -> None:
    content = msg.get("content")
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_result":
            cand = t.tool_of.get(str(block.get("tool_use_id")), "")
            if cand:
                t.result_chars[cand] += xt_cost_ingest._text_len(block.get("content"))


def scan(root: Path, t: Tally) -> int:
    """Quét transcript; trả số tệp đọc. Dòng hỏng bỏ qua."""
    files = xt_cost_ingest.discover(root, 0.0, time.time())
    for path, run in files:
        for raw in xt_cost_ingest.iter_lines(path):
            if raw is None or not (b'"tool_use"' in raw or b'"tool_result"' in raw):
                continue
            try:
                rec = json.loads(raw)
            except (ValueError, RecursionError):
                continue
            msg = rec.get("message") if isinstance(rec, dict) else None
            if isinstance(msg, dict) and rec.get("type") == "assistant":
                _on_assistant(msg, run.key, t)
            elif isinstance(msg, dict):
                _on_user(msg, t)
    return len(files)


def summary(t: Tally, files: int) -> Doc:
    """Chia output token của mỗi message cho các lần gọi tool trong nó theo số lần gọi (cận dưới của token AI tiêu)."""
    for mid, per in t.msg_tools.items():
        total = sum(per.values())
        for cand, n in per.items():
            if cand:
                t.out_tokens[cand] += t.msg_out.get(mid, 0) * n // total
    rows = {
        cand: {
            "calls": t.calls[cand],
            "runs": len(t.runs.get(cand, ())),
            "result_chars": t.result_chars[cand],
            "out_tokens": t.out_tokens[cand],
        }
        for cand in CANDIDATES
    }
    return {"files": files, "tool_calls": t.all_calls, "candidates": rows}


def cmd_measure(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    root = Path(args.transcripts) if args.transcripts else xt_cost_ingest.default_transcripts(project)
    if not root.is_dir():
        raise ToilError("không thấy thư mục transcript — truyền --transcripts")
    tally = Tally()
    out = summary(tally, scan(root, tally))
    print(json.dumps(out, ensure_ascii=False, sort_keys=True, indent=None if args.json else 1))
    return 0


# --------------------------------------------------------------------------- CLI


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="xt_toil.py", description=__doc__.splitlines()[0])
    p.add_argument("--project", default=".", help="thư mục trong repo (mặc định thư mục hiện tại)")
    sub = p.add_subparsers(dest="command", required=True)
    m = sub.add_parser("merge-main", help="gộp nhánh đích, không commit; tự gỡ xung đột mục một dòng hai phía")
    m.add_argument("--ref", default="origin/main", help="nhánh gộp vào (mặc định origin/main, đã fetch)")
    r = sub.add_parser("resolve", help="gỡ xung đột đang mở theo luật mục một dòng hai phía")
    for q in (m, r):
        q.add_argument("--file", action="append", help=f"tệp được tự gỡ (lặp; mặc định {', '.join(DEFAULT_FILES)})")
        q.add_argument("--ours-first", action="store_true", help="mục của nhánh mình đứng trước (mặc định nhánh đích)")
    m.set_defaults(fn=cmd_merge_main)
    r.add_argument("--dry-run", action="store_true", help="chỉ báo gỡ được hay không, không ghi")
    r.set_defaults(fn=cmd_resolve)
    a = sub.add_parser("audit-restamp", help="đóng dấu lại SHA/ngày/ghi chú mốc ở bảng `## Nhóm` của sổ audit")
    a.add_argument("--sha", required=True, help="commit mốc mới (SHA hoặc tên rev)")
    a.add_argument("--note", required=True, help="phạm vi và lý do của mốc (một dòng, không `|`)")
    a.add_argument("--date", help="YYYY-MM-DD (mặc định hôm nay theo UTC)")
    a.add_argument("--group", action="append", help="mã nhóm (lặp; mặc định mọi nhóm đã quét/rút gọn)")
    a.add_argument("--status", default=STATUS, help=f"sổ audit (mặc định {STATUS})")
    a.add_argument("--dry-run", action="store_true", help="chỉ báo, không ghi")
    a.set_defaults(fn=cmd_audit_restamp)
    b = sub.add_parser("pr-body", help="in thân PR từ commit `base..HEAD` và bằng chứng Gate")
    b.add_argument("--base", default="origin/main")
    b.add_argument("--evidence", default=".autopilot/evidence", help="thư mục bằng chứng Gate (chỉ đọc)")
    b.set_defaults(fn=cmd_pr_body)
    s = sub.add_parser("measure", help="đếm việc lặp trong transcript theo mẫu lệnh chuẩn hoá (chỉ số đếm)")
    s.add_argument("--transcripts", help="thư mục transcript của host (mặc định suy từ --project)")
    s.add_argument("--json", action="store_true", help="JSON một dòng")
    s.set_defaults(fn=cmd_measure)
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        code: int = args.fn(args)
    except ToilError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2
    return code


if __name__ == "__main__":
    sys.exit(main())
