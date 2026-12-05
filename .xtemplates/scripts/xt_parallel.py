"""Phạm vi file do máy kiểm, song song mặc định và file nhiều PR cùng chạm (F-131, F-132; SPEC-factory-parallel §2.1,
§2.2; ADR-0075, ADR-0124; T-3851, T-3852).

`loop record` so tập file đổi thật với `files:`: worktree ĐÃ ĐĂNG KÝ (state của cây chính có mục theo `git-dir` với
`assigned`, `base` — D-696/P-5) so từ điểm rẽ nhánh với hợp `files:` của `assigned` (đọc từ PLAN ở commit `base`: worktree
không tự nới được — AUD-HAR-685) + mảnh `changelog.d/`, ra ngoài hoặc chạm sổ sách (§2.2) thì bằng chứng đỏ; trong worktree
đó máy không tick PLAN, task được giao có bằng chứng xanh coi như đã đóng (S-403). Cây chính và worktree không đăng ký (kể
cả worktree do công cụ agent tạo — Q-2) so với HEAD và chỉ ghi `scope_outside`. Lệnh ghi sổ trong worktree song song exit
2 (S-412). `loop status`: task kế nằm trong nhóm ≥ 2 task sẵn sàng có `files:` đôi một không giao (cùng phép so của
`plan waves`) → `topology: parallel` kèm `wave`; `parallel: off` trong xt.yaml trả hành vi trước ADR-0075. CHANGELOG:
`changelog-check` kiểm thêm mảnh, `changelog compile` gộp mảnh vào `[Unreleased]` rồi xoá (S-408).
`core` là module `xt` (PLAN, git, state), truyền vào để không import vòng.
"""

from __future__ import annotations

import argparse
import fnmatch
import posixpath
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from types import ModuleType
from typing import Any, Optional

Doc = dict[str, Any]
Tree = tuple[Path, Path, Path, str]  # git-dir, git-common-dir, gốc cây, nhánh
Groups = list[tuple[str, list[str]]]  # [(tên nhóm `### …`, dòng thân)]
STATE_KEY = "worktrees"  # state cây chính: {git-dir tuyệt đối: {"assigned": [ID…], "base": SHA, "epoch": N}}
OFF_VALUES = ("off", "false", "no")  # `parallel: off` — khoá lùi (SPEC §2.1); vắng hay giá trị khác = bật
LONE_TOPOLOGIES = ("self", "audit")  # ghi rõ trong PLAN → đứng riêng; `review` vào đợt được (vẫn cần reviewer)
FRAGMENT_DIR = "changelog.d"  # mảnh changelog của nhánh/task (F-132) luôn thuộc phạm vi
SHA_RE = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")  # SHA-1 hoặc SHA-256 đầy đủ — không tên ref, không tuỳ chọn git
# Sổ sách chỉ phiên điều phối ghi (SPEC §2.2, từ gốc dự án; cùng PLAN của vòng): đỏ trong worktree song song kể cả khi
# nằm trong `files:` của task được giao.
LEDGERS = (
    "CHANGELOG.md",
    "PROGRESS.md",
    "BLUEPRINT*.md",
    "docs/autopilot/PLAN*.md",
    "docs/autopilot/DECISIONS*.md",
    "docs/ops/AUDIT-STATUS*.md",
    "docs/autopilot/STAGE.json",
    "docs/autopilot/DESIGN.json",
    "docs/autopilot/ACCEPTANCE.json",
    "docs/ops/DEPLOYS.json",
)
# Lệnh ghi sổ (S-412): lệnh → (thuộc tính lệnh con của argparse, các lệnh con ghi sổ).
LEDGER_COMMANDS = {
    "stage": ("stage_cmd", ("init", "submit", "reopen", "approve", "new-cycle", "design-submit", "design-reopen")),
    "acceptance": ("action", ("lock", "amend")),
    "deploy": ("deploy_cmd", ("run", "rollback")),
    "loop": ("loop_cmd", ("decide", "decide-prod", "worktree")),
    "changelog": ("changelog_cmd", ("compile",)),
}
HEADING_RE = re.compile(r"#{1,6}(?:\s|$)")
FENCE_MARKS = ("```", "~~~")


def enabled(core: ModuleType, base: Path) -> bool:
    """Song song mặc định bật; `parallel: off|false|no` tắt. xt.yaml không đọc được → tắt (hành vi trước ADR-0075)."""
    try:
        value = str(core._xt_keys(base).get("parallel", ""))
    except (OSError, ValueError):
        return False
    return value.strip().lower() not in OFF_VALUES


def _explicit_topology(core: ModuleType, t: Doc) -> Optional[str]:
    """`(topo: …)` ghi trong dòng task (không đọc trong lệnh Gate); thiếu → None (khác `self` ghi rõ)."""
    head = str(t.get("rest") or "")
    gate = core.GATE_RE.search(head)
    found = core.TOPO_RE.search(head[: gate.start()] if gate else head)
    return str(found[1]) if found else None


def wave(core: ModuleType, t: Doc, base: Path, st: Doc) -> list[str]:
    """ID của đợt chứa `t`: task sẵn sàng có `files:`, không ghi `topo: self|audit`, xếp first-fit theo thứ tự PLAN như
    `plan waves` (≤ WAVE_MAX_DEFAULT); nhóm của `t` có ≥ 2 task → danh sách đó, không thì []."""
    if not enabled(core, base):
        return []
    ready = core.plan_ready(core._plan_tasks(base, st), core._deferred(st))
    ready = [r for r in ready if r["files"] and _explicit_topology(core, r) not in LONE_TOPOLOGIES]
    group: list[Doc] = next(
        (g for g in core._pack_level(ready, core.WAVE_MAX_DEFAULT) if any(x["id"] == t["id"] for x in g)), []
    )
    return [str(x["id"]) for x in group] if len(group) > 1 else []


def in_scope(path: str, scope: str) -> bool:
    """`path` (đường từ gốc repo) nằm trong một mục `files:`: trùng, dưới thư mục, glob từng đoạn (tên trùng chữ thắng
    glob — thư mục `[id]`), `**` = 0…n đoạn, `.` = cả repo. So chuỗi đường dẫn git thấy — không theo symlink."""
    segs = posixpath.normpath(scope.strip() or ".").split("/")
    return segs == ["."] or _match(path.split("/"), segs)


def _match(parts: list[str], segs: list[str]) -> bool:
    """`segs` khớp phần đầu của `parts` (phần còn lại nằm dưới thư mục đã khớp); `**` nuốt 0…n đoạn (AUD-HAR-687)."""
    if not segs:
        return True
    if segs[0] == "**":
        return any(_match(parts[i:], segs[1:]) for i in range(len(parts) + 1))
    return (
        bool(parts) and (parts[0] == segs[0] or fnmatch.fnmatchcase(parts[0], segs[0])) and _match(parts[1:], segs[1:])
    )


def _tree(core: ModuleType, base: Path) -> Optional[Tree]:
    """(git-dir, git-common-dir, gốc cây, nhánh) của `base`; không phải repo, HEAD chưa có commit hay máy không chạy
    được git → None (không biết worktree nào thì không có mục đăng ký nào để áp)."""
    args = ("rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir", "--show-toplevel", "--abbrev-ref")
    try:
        r = core._git(base, *args, "HEAD", env=core._perf_env())
    except OSError:
        return None
    parts = r.stdout.splitlines()
    if r.returncode or len(parts) != 4:
        return None
    gitdir, common, top = (Path(p).resolve() for p in parts[:3])
    return gitdir, common, top, parts[3]


def _registration(core: ModuleType, base: Path, tree: Tree) -> Optional[tuple[str, Doc, Doc]]:
    """(khoá git-dir, mục đăng ký, state cây chính) khi worktree này đã đăng ký; cây chính, không liệt kê được worktree
    hay mục hỏng (thiếu `assigned` dạng list, `base` dạng chuỗi) → None = cây tuần tự."""
    gitdir, common, top, _branch = tree
    entries = core._worktree_entries(base, core._perf_env()) if gitdir != common else None
    if not entries:
        return None
    main_st = core.read_state(entries[0][0].resolve() / base.resolve().relative_to(top)) or {}
    table = main_st.get(STATE_KEY)
    entry = table.get(str(gitdir)) if isinstance(table, dict) else None
    if (
        not isinstance(entry, dict)
        or not isinstance(entry.get("assigned"), list)
        or not isinstance(entry.get("base"), str)
    ):
        return None
    return str(gitdir), entry, main_st


def _registered_here(core: ModuleType, base: Path) -> Optional[tuple[str, Doc, Doc]]:
    tree = _tree(core, base)
    return _registration(core, base, tree) if tree else None


def _changed(core: ModuleType, base: Path, ref: str) -> Optional[list[str]]:
    """File đổi so với `ref` (đã commit, staged, chưa staged; `--no-renames`: đổi tên tính cả đường cũ và mới) cộng file
    chưa track không bị ignore, đường từ gốc repo; git lỗi → None."""
    env = core._perf_env()
    diff = core._git(base, "diff", "--name-only", "-z", "--no-renames", ref, "--", env=env)
    new = core._git(base, "ls-files", "--others", "--exclude-standard", "--full-name", "-z", "--", ":/", env=env)
    if diff.returncode or new.returncode:
        return None
    return sorted({n for n in (diff.stdout + "\0" + new.stdout).split("\0") if n})


def _rooted(base: Path, tree: Tree, scopes: list[str]) -> list[str]:
    """Mục `files:` (từ gốc dự án) → từ gốc repo."""
    prefix = base.resolve().relative_to(tree[2]).as_posix()
    return [posixpath.join(prefix, s.strip() or ".") for s in scopes]


def _outside(base: Path, tree: Tree, files: list[str], scope: list[str], ids: list[str], plan: str) -> list[str]:
    """File đổi không thuộc `scope`, mảnh `changelog.d/<ID|nhánh>.md` của `ids`/nhánh hay `plan` (cây tuần tự: máy tick
    PLAN sau Gate xanh; worktree song song truyền "" — PLAN là sổ sách, §2.2)."""
    extra = [*(f"{FRAGMENT_DIR}/{n}.md" for n in [*ids, tree[3]]), *([plan] if plan else [])]
    rooted = _rooted(base, tree, [*scope, *extra])
    return [f for f in files if not any(in_scope(f, s) for s in rooted)]


def _sequential(core: ModuleType, base: Path, tree: Tree, st: Doc, task: str) -> Optional[Doc]:
    """Cây tuần tự (S-419): task có `files:` → `scope_outside` so với HEAD, chỉ cảnh báo; không so được → None."""
    t = next((x for x in core._plan_tasks(base, st) if x["id"] == task), None)
    files = _changed(core, base, "HEAD") if t and t["files"] else None
    if t is None or files is None:
        return None
    outside = _outside(base, tree, files, t["files"], [task], str(st.get("plan") or ""))
    if outside:
        print(f"⚠ {task} ghi ngoài `files:` (cây tuần tự — chỉ cảnh báo, S-419): {', '.join(outside)}", file=sys.stderr)
    return {"fields": {"scope_outside": outside}, "red": ""}


def _base_problem(core: ModuleType, base: Path, sha: str) -> str:
    """`base` của mục đăng ký phải là SHA đầy đủ của một commit (AUD-HAR-687: không nhận tên ref hay tuỳ chọn git)."""
    ok = bool(SHA_RE.fullmatch(sha))
    args = ("rev-parse", "--verify", "--quiet", "--end-of-options", f"{sha}^{{commit}}")
    ok = ok and core._git(base, *args, env=core._perf_env()).returncode == 0
    return "" if ok else f"không đọc được diff từ điểm rẽ nhánh `{sha}` — không phải SHA commit"


def _base_plan(core: ModuleType, base: Path, tree: Tree, sha: str, plan: str) -> Optional[dict[str, Doc]]:
    """Task của PLAN ở commit `sha` theo ID (AUD-HAR-685: nguồn worktree không tự sửa được); không đọc được → None."""
    rel = posixpath.normpath(_rooted(base, tree, [plan])[0])
    r = core._git(base, "show", f"{sha}:{rel}", env=core._perf_env())
    return {t["id"]: t for t in core._parse_plan_lines(r.stdout.splitlines())} if r.returncode == 0 else None


def _registered(core: ModuleType, base: Path, tree: Tree, task: str, reg: tuple[str, Doc, Doc]) -> Doc:
    """Worktree song song (S-401/S-402/S-407): diff từ `base` của mục đăng ký so với hợp `files:` của `assigned` (PLAN ở
    `base`); ra ngoài, chạm sổ sách, task ngoài `assigned`, task được giao thiếu `files:` hay không đọc được diff/PLAN →
    `red` (lý do vào bằng chứng)."""
    key, entry, main_st = reg
    head, plan = "✗ phạm vi worktree song song (F-131): ", str(main_st.get("plan") or "")
    why = _base_problem(core, base, entry["base"])
    tasks = None if why else _base_plan(core, base, tree, entry["base"], plan)
    why = why or ("" if tasks else f"không đọc được {posixpath.basename(plan)} ở điểm rẽ nhánh {entry['base']}")
    files = None if why else _changed(core, base, entry["base"])
    if tasks is None or files is None:
        return {"fields": {"worktree": key}, "red": head + (why or f"không đọc được diff từ {entry['base']}")}
    assigned = [str(a) for a in entry["assigned"]]
    problems = [f"{a} không khai `files:` trong PLAN" for a in assigned if not tasks.get(a, {}).get("files")]
    problems += [] if task in assigned else [f"{task} không thuộc tập task được giao ({', '.join(assigned)})"]
    outside = _outside(
        base, tree, files, [f for a in assigned for f in tasks.get(a, {}).get("files", [])], assigned, ""
    )
    problems += [f"ngoài phạm vi: {', '.join(outside)}"] if outside else []
    ledgers = _rooted(base, tree, [*LEDGERS, *([plan] if plan else [])])
    touched = [f for f in files if any(in_scope(f, s) for s in ledgers)]
    problems += [f"chạm sổ sách chỉ phiên điều phối ghi (SPEC §2.2): {', '.join(touched)}"] if touched else []
    return {
        "fields": {"scope_outside": outside, "worktree": key},
        "red": head + "; ".join(problems) if problems else "",
    }


def record_scope(core: ModuleType, base: Path, st: Doc, task: str) -> Optional[Doc]:
    """`{"fields": {...thêm vào bằng chứng}, "red": lý do đỏ hoặc ""}` cho `loop record`; không so được → None.
    Trường `worktree` có mặt = worktree song song: `loop record` không tick PLAN (S-403, §2.2)."""
    tree = _tree(core, base)
    if tree is None:
        return None
    reg = _registration(core, base, tree)
    return _registered(core, base, tree, task, reg) if reg else _sequential(core, base, tree, st, task)


def _maybe_worktree(base: Path) -> bool:
    """`.git` gần nhất là tệp (worktree phụ, submodule) — lọc rẻ trước khi gọi git; thư mục `.git` = cây chính."""
    here = base.resolve()
    dot = next((d / ".git" for d in (here, *here.parents) if (d / ".git").exists()), None)
    return dot is not None and dot.is_file()


def _green_here(core: ModuleType, base: Path, t: Doc, key: str) -> bool:
    """Bằng chứng xanh của `t` ghi trong chính worktree này (`worktree` = khoá) với lệnh khớp Gate của PLAN."""
    ev = core.read_evidence(t["id"], base) or {}
    gate = str(t.get("gate") or "")
    same = bool(gate) and core.same_command(str(ev.get("cmd") or ""), gate)
    return ev.get("exit_code") == 0 and ev.get("worktree") == key and same


def overlay(core: ModuleType, base: Path, tasks: list[Doc]) -> list[Doc]:
    """S-403: trong worktree song song, task được giao còn `[ ]` mà có bằng chứng xanh của chính worktree → coi như `[x]`
    (xét `sau:`, chọn task kế) — worktree không sửa PLAN; cây khác → `tasks` nguyên vẹn."""
    reg = _registered_here(core, base) if tasks and _maybe_worktree(base) else None
    if reg is None:
        return tasks
    key, entry, _main_st = reg
    done = {str(a) for a in entry["assigned"]}
    return [
        {**t, "state": "x"} if t["state"] == " " and t["id"] in done and _green_here(core, base, t, key) else t
        for t in tasks
    ]


def refused(core: ModuleType, args: argparse.Namespace) -> int:
    """S-412: lệnh ghi sổ (STAGE, nghiệm thu, triển khai, quyết định, CHANGELOG) chạy trong worktree song song → 2 (in lý
    do); lệnh khác hay cây khác → 0 (cho chạy)."""
    cmd = str(getattr(args, "cmd", ""))
    dest, writers = LEDGER_COMMANDS.get(cmd, ("", ()))
    action = str(getattr(args, dest, "")) if dest else ""
    if action not in writers or _registered_here(core, core.loop_root(core.project_dir())) is None:
        return 0
    why = "ghi sổ — trong worktree song song chỉ phiên điều phối chạy, sau khi PR của đợt đã merge"
    print(f"✗ `{cmd} {action}` {why} (SPEC-factory-parallel §2.2, S-412)", file=sys.stderr)
    return 2


# --------------------------------------------------------------------------- mảnh changelog (F-132, S-408)


def fragments(folder: Path) -> list[Path]:
    """Mảnh `*.md` dưới `changelog.d/` (cả thư mục con — tên nhánh có `/`), trừ tệp ẩn và README.md."""
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.rglob("*.md") if not p.name.startswith(".") and p.name.lower() != "readme.md")


def _split(lines: list[str]) -> tuple[list[str], Groups, list[str], bool]:
    """(dòng trước nhóm đầu, nhóm `### …` cùng dòng thân, tiêu đề khác `###`, khối mã còn mở) — bỏ qua tiêu đề trong khối mã."""
    lead: list[str] = []
    groups: Groups = []
    others: list[str] = []
    fence = False
    for line in lines:
        mark = line.lstrip().startswith(FENCE_MARKS)
        heading = not fence and not mark and bool(HEADING_RE.match(line))
        fence ^= mark
        if heading and line.startswith("### "):
            groups.append((line[4:].strip(), []))
            continue
        others += [line.strip()] if heading else []
        (groups[-1][1] if groups else lead).append(line)
    return lead, groups, others, fence


def _parse_fragment(text: str) -> tuple[Groups, list[str]]:
    """(nhóm, lỗi) của một mảnh: tiêu đề khác `###` và dòng có chữ trước nhóm đầu là lỗi."""
    lead, groups, others, unclosed = _split(text.splitlines())
    errors = [f"tiêu đề `{h}` — mảnh chỉ có nhóm `### …`" for h in others]
    errors += ["khối mã chưa đóng (thiếu ``` hoặc ~~~ kết thúc)"] if unclosed else []
    return groups, errors + (["có dòng trước nhóm `### …` đầu tiên"] if _trim(lead) else [])


def _group_errors(core: ModuleType, groups: Groups) -> list[str]:
    kinds = Counter(_kind(g) for g, _body in groups)
    errors = [
        f"nhóm `### {g}` không thuộc {'/'.join(core.CHANGELOG_GROUPS)}" for g in kinds if g not in core.CHANGELOG_GROUPS
    ]
    errors += [f"nhóm `### {g}` trùng" for g, n in kinds.items() if n > 1]
    errors += [f"nhóm `### {g}` rỗng" for g, body in groups if not any(x.strip() for x in body)]
    return errors + ([] if groups else ["mảnh rỗng — cần ít nhất một nhóm `### …`"])


def _read_fragment(core: ModuleType, path: Path) -> tuple[Groups, list[str]]:
    if path.is_symlink():
        return [], ["mảnh là liên kết (symlink) — mảnh phải là tệp thật trong cây"]
    try:
        groups, errors = _parse_fragment(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        return [], [f"không đọc được ({exc})"]
    return groups, errors + _group_errors(core, groups)


def fragment_errors(core: ModuleType, folder: Path) -> list[str]:
    """Lỗi của mọi mảnh (đường `changelog.d/…`): dạng mảnh, trùng tên khi bỏ khác biệt hoa/thường và dạng Unicode."""
    names = {p: f"{FRAGMENT_DIR}/{p.relative_to(folder).as_posix()}" for p in fragments(folder)}
    errors = [f"{names[p]}: {e}" for p in names for e in _read_fragment(core, p)[1]]
    keys = Counter(unicodedata.normalize("NFC", n).casefold() for n in names.values())
    dup = sorted(n for n in names.values() if keys[unicodedata.normalize("NFC", n).casefold()] > 1)
    return errors + ([f"trùng tên mảnh: {', '.join(dup)}"] if dup else [])


def changelog_check(core: ModuleType, args: argparse.Namespace) -> int:
    """`changelog-check` + mảnh `changelog.d/` cạnh CHANGELOG (S-408): mảnh thay cho dòng trong `[Unreleased]`; không có
    thư mục mảnh → như trước."""
    folder = Path(args.file).parent / FRAGMENT_DIR
    errors = fragment_errors(core, folder)
    for e in errors:
        print(f"✗ {e}")
    rc = int(core.cmd_changelog_check(args))
    if not errors and (n := len(fragments(folder))):
        print(f"✓ {FRAGMENT_DIR}/: {n} mảnh đúng dạng (gộp lúc cắt bản: `changelog compile`).")
    return rc or (1 if errors else 0)


def _unreleased_bounds(lines: list[str]) -> Optional[tuple[int, int]]:
    """(dòng `## [Unreleased]`, dòng `## ` kế hoặc cuối file), bỏ qua tiêu đề trong khối mã; không có → None."""
    heads, fence = [], False
    for i, line in enumerate(lines):
        fence ^= line.lstrip().startswith(FENCE_MARKS)
        heads += [i] if not fence and line.startswith("## ") else []
    start = next((i for i in heads if lines[i].rstrip() == "## [Unreleased]"), None)
    return None if start is None else (start, next((i for i in heads if i > start), len(lines)))


def _trim(lines: list[str]) -> list[str]:
    """Bỏ dòng trống hai đầu."""
    keep = [i for i, x in enumerate(lines) if x.strip()]
    return lines[keep[0] : keep[-1] + 1] if keep else []


def _kind(name: str) -> str:
    return (name.split() or [""])[0]


def _merge(section: list[str], groups: Groups) -> list[str]:
    """Thân `[Unreleased]` (không gồm tiêu đề) + nhóm của mảnh: nhóm cùng loại đã có → nối cuối nhóm; chưa có → nhóm mới
    ở cuối mục; nhóm đổi kết thúc bằng một dòng trống, nhóm không đổi giữ nguyên dòng."""
    out, body, _others, _open = _split(section)
    for name, items in groups:
        found = next((b for b in body if _kind(b[0]) == _kind(name)), None)
        target = found[1] if found else []
        target[:] = [*_trim(target), *_trim(items), ""]
        body += [] if found else [(name, target)]
    for name, items in body:
        out += [""] if out and out[-1].strip() else []
        out += [f"### {name}", *items]
    return out


def compile_fragments(core: ModuleType, args: argparse.Namespace) -> int:
    """`changelog compile` (S-408): gộp mọi mảnh vào `[Unreleased]` theo thứ tự tên, ghi nguyên tử, rồi xoá mảnh; mảnh
    hay CHANGELOG sai dạng → exit 1, không đổi gì; không có mảnh → exit 0, không đổi gì."""
    path = Path(args.file)
    folder = path.parent / FRAGMENT_DIR
    frags = fragments(folder)
    if not frags:
        print(f"✓ không có mảnh trong {folder} — CHANGELOG giữ nguyên.")
        return 0
    lines = path.read_text(encoding="utf-8").splitlines()
    bounds = _unreleased_bounds(lines)
    errors = fragment_errors(core, folder) + ([] if bounds else [f"{path}: không có mục `## [Unreleased]`"])
    if errors or bounds is None:
        print("\n".join(f"✗ {e}" for e in errors))
        return 1
    start, end = bounds
    groups = [g for p in frags for g in _read_fragment(core, p)[0]]
    merged = [*lines[: start + 1], *_merge(lines[start + 1 : end], groups), *lines[end:]]
    core.write_atomic(path, "\n".join(merged).rstrip("\n") + "\n", keep_mode=True)
    for p in frags:
        p.unlink()
    print(f"✓ gộp {len(frags)} mảnh vào `## [Unreleased]` của {path}, đã xoá mảnh.")
    return 0


def add_parsers(sub: Any, check: argparse.ArgumentParser, core: ModuleType) -> None:
    """`changelog-check` kiểm thêm mảnh; `changelog compile [FILE]` (S-408)."""
    check.set_defaults(fn=lambda a: changelog_check(core, a))
    compile_ = (
        sub.add_parser("changelog", help="mảnh changelog.d/ (F-132)")
        .add_subparsers(dest="changelog_cmd", required=True)
        .add_parser(
            "compile", help="gộp mảnh changelog.d/ vào [Unreleased] rồi xoá mảnh (phiên điều phối, lúc cắt bản)"
        )
    )
    compile_.add_argument("file", nargs="?", default="CHANGELOG.md")
    compile_.set_defaults(fn=lambda a: compile_fragments(core, a))
