"""Worker ngoài phiên, lát 1 (SPEC-factory-parallel §2.3, F-133, T-3853): nhận việc bằng phép tạo ref cùng tên (ref
trỏ một commit rỗng mang giờ nhận — AUD-HAR-1008/1009), trần đọc từ nhánh chính, chi phí cộng dồn đọc từ trailer, `worker next` (xét `sau:` và `files:`) và `worker status` (có
`Xt-Claimed-At`, AUD-HAR-704). Chưa có `loop run --worktree`, `reassign`,
`stop` hay hàng đợi nhiều dự án (các lát sau). Mọi lệnh chỉ đọc remote trừ `claim`, và `claim` chưa có lệnh gọi."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Optional, Protocol

Doc = dict[str, Any]
PLAN_DEFAULT = "docs/autopilot/PLAN.md"
LIMIT_KEYS = (
    "worker_budget_usd",
    "worker_max_turns",
    "worker_max_parallel",
    "worker_max_reassign",
)  # đọc ở nhánh chính
REQUIRED_LIMITS = ("worker_budget_usd", "worker_max_turns")  # thiếu một trong hai → `loop run --worktree` exit 2
STALE_HOURS_DEFAULT = 24
REF_RE = re.compile(r"^refs/heads/xt/(?P<plan>[^/]+)/(?P<slice>[A-Z][A-Z0-9]*-[0-9]+)/r(?P<epoch>[1-9][0-9]*)$")
COST_TRAILER = "Xt-Cost-Usd"
CLAIMED_TRAILER = "Xt-Claimed-At"  # thời điểm nhận, trên commit nhận việc đầu mỗi lượt (SPEC §2.3, D-927)
SHA_RE = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
EXISTS = "exists"
CREATED = "created"
FAILED = "failed"


class Remote(Protocol):
    """Phần remote worker cần; bản thật là `GhRemote` (REST qua `gh api`), test dùng bản giả."""

    def refs(self, plan: str) -> list[Doc]: ...
    def create_claim(self, base_sha: str, message: str) -> Optional[str]: ...
    def create_ref(self, name: str, sha: str) -> str: ...
    def ahead(self, base_sha: str, sha: str) -> tuple[int, Optional[str], Optional[str]]: ...


def ref_name(plan: str, slice_first: str, epoch: int) -> str:
    """`refs/heads/xt/<plan>/<task đầu của lát>/r<N>`; tên không mang thời điểm (SPEC §2.3, P-1)."""
    return f"refs/heads/xt/{plan}/{slice_first}/r{epoch}"


def parse_ref(ref: object) -> Optional[tuple[str, str, int]]:
    """(plan, task đầu của lát, lượt) của ref worker; ref khác → None."""
    m = REF_RE.fullmatch(ref) if isinstance(ref, str) else None
    return (m["plan"], m["slice"], int(m["epoch"])) if m else None


def claims(refs: list[Doc]) -> dict[str, Doc]:
    """{task đầu của lát: {epoch cao nhất, ref, sha}} từ danh sách ref; ref lạ bị bỏ qua (Q-3: lọc theo lượt)."""
    best: dict[str, Doc] = {}
    for item in refs:
        parsed = parse_ref(item.get("ref")) if isinstance(item, dict) else None
        if parsed and (parsed[1] not in best or parsed[2] > best[parsed[1]]["epoch"]):
            sha = item.get("object", {}).get("sha") if isinstance(item.get("object"), dict) else None
            best[parsed[1]] = {"epoch": parsed[2], "ref": item["ref"], "sha": sha}
    return best


def claim(
    remote: Remote, plan: str, slice_first: str, base_sha: str, epoch: int = 1, now: Optional[dt.datetime] = None
) -> str:
    """Nhận việc hoặc giao lại: tạo commit rỗng mang `Xt-Claimed-At` trên `base_sha` (đầu nhánh chính; giao lại: đầu nhánh
    lượt trước) rồi tạo ref lượt `epoch` trỏ vào đó, nên lát có tuổi ngay cả khi worker chết trước commit đầu
    (AUD-HAR-1008) và lượt mới không thừa hưởng tuổi lượt cũ (AUD-HAR-1009). `created` → có chủ; `exists` (422) → lát đã
    có chủ, chọn lát kế; mọi lỗi khác, kể cả không tạo được commit → `failed`, coi như chưa nhận và không làm việc. Không
    có bước "liệt kê lại, sớm hơn thắng"; commit của bên thua không ref nào trỏ tới."""
    when = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    message = f"chore(worker): nhận {slice_first} lượt r{epoch}\n\n{CLAIMED_TRAILER}: {when}"
    sha = remote.create_claim(base_sha, message)
    return remote.create_ref(ref_name(plan, slice_first, epoch), sha) if sha else FAILED


def _clashes(core: ModuleType, entries: list[Doc]) -> None:
    """Ghi `clash` = task đầu của các lát còn việc có phạm vi giao lát này (SPEC §2.1: trùng, thư mục chứa nhau, glob —
    đúng phép so của `plan waves`). Lát có task còn mở thiếu `files:` giao với mọi lát còn việc khác."""
    live = [e for e in entries if e["open"]]
    for e in entries:
        e["clash"] = [
            o["first"]
            for o in live
            if o is not e
            and (
                e["unscoped"] or o["unscoped"] or any(core._path_overlap(x, y) for x in e["files"] for y in o["files"])
            )
        ]


def slices(core: ModuleType, plan: Path) -> list[Doc]:
    """Các lát của PLAN theo thứ tự: `{id, first, name, open, after, files, unscoped, clash}`. `open` = task chưa xong;
    `after` = task ngoài lát mà task còn mở của lát phụ thuộc (`sau:`); `files` = hợp `files:` của task còn mở; `unscoped`
    = có task còn mở thiếu `files:`; `clash` xem `_clashes`. Lát = mục `### ` của PLAN (như sổ lát)."""
    tasks = core.parse_plan(plan)
    done = {t["id"] for t in tasks if t["state"] == "x"}
    order: dict[str, Doc] = {}
    for t in tasks:
        sid = core.slice_of(plan, t["id"])
        fresh = {"id": sid, "first": sid.split("/", 1)[1], "name": t["section"], "open": [], "after": [], "files": []}
        entry = order.setdefault(sid, {**fresh, "unscoped": False})
        if t["state"] == " ":
            entry["open"].append(t["id"])
            entry["after"] += [d for d in t["after"] if d not in done]
            entry["files"] += t["files"]
            entry["unscoped"] = entry["unscoped"] or not t["files"]
    for entry in order.values():
        own = set(entry["open"])
        entry["after"] = sorted({d for d in entry["after"] if d not in own})
        entry["files"] = list(dict.fromkeys(entry["files"]))
    out = list(order.values())
    _clashes(core, out)
    return out


def next_slice(
    plan_slices: list[Doc], held: dict[str, Doc], max_parallel: Optional[int] = None
) -> tuple[Optional[Doc], str]:
    """(lát kế tiếp chưa có ref lượt nào, phụ thuộc đã xong và phạm vi không giao lát đang có chủ, lý do rỗng) hoặc (None,
    mã lý do). Số lát đang có chủ còn việc chạm `worker_max_parallel` → `max_parallel`; còn lát chưa có chủ nhưng không
    giao được → lý do chặn của lát đầu tiên theo thứ tự PLAN (`waiting_dependencies` hoặc `files_overlap`); không còn
    lát nào → `no_open_slice`."""
    working = {s["first"] for s in plan_slices if s["open"] and s["first"] in held}
    if max_parallel is not None and len(working) >= max_parallel:
        return None, "max_parallel"
    why = ""
    for s in plan_slices:
        if not s["open"] or s["first"] in held:
            continue
        blocked = "waiting_dependencies" if s["after"] else ("files_overlap" if working & set(s["clash"]) else "")
        if not blocked:
            return s, ""
        why = why or blocked
    return None, why or "no_open_slice"


def committed_keys(core: ModuleType, base: Path, why: Optional[list[str]] = None) -> Optional[dict[str, str]]:
    """Khoá `xt.yaml` ở bản đã commit trên nhánh chính của remote, không phải cây làm việc (SPEC §2.3: trần không tự nới
    được). Nhánh chính = nhánh đầu tiên của `STAGE_MAIN_REFS` (origin/main, origin/master) fetch được NGAY LÚC ĐỌC; đọc
    ref theo dõi vừa fetch bằng tên đầy đủ `refs/remotes/origin/<nhánh>` (tag hay nhánh cục bộ tên `origin/main` không che
    được) — không qua `progress_base_ref`: `XT_PROGRESS_BASE`/`origin/HEAD` trỏ được sang nhánh làm việc và ref theo dõi
    chưa fetch là bản cũ (lô F delta 2026-12-07, T-5323). Chỉ thử nhánh kế khi remote THẬT không có nhánh này
    (`_absent`); lỗi fetch khác (khoá ref sót, mạng) → None, không lùi sang trần lỏng của `master` (AUD-HAR-862). Không
    fetch được, không đọc được tệp → None; `why` (nếu có) nhận lý do từng lần thử để người gọi in."""
    errs: list[str] = [] if why is None else why
    core._sibling_imports()  # `python -I`: thư mục bộ cài chưa có trong sys.path
    from xt_merge_actor import fetch_env

    env = fetch_env(core, base)  # không treo đợi mật khẩu hay ssh, giữ lệnh ssh người dùng chọn (AUD-HAR-867)
    for ref in core.STAGE_MAIN_REFS:
        branch = ref.split("/", 1)[1]
        full = f"refs/remotes/origin/{branch}"
        got = core._git(base, "fetch", "-q", "--no-tags", "origin", f"+refs/heads/{branch}:{full}", env=env)
        if got.returncode:
            errs.append(f"fetch {ref}: {' '.join(got.stderr.split())[:200] or 'lỗi'}")
            if _absent(core, base, branch, got.stderr, env):
                continue
            return None
        shown = core._git(base, "show", f"{full}:xt.yaml")
        if shown.returncode == 0:
            found: dict[str, str] = core._yaml_keys(shown.stdout)
            return found
        errs.append(f"{ref} không có xt.yaml")
        return None
    return None


def _absent(core: ModuleType, base: Path, branch: str, stderr: str, env: dict[str, str]) -> bool:
    """Remote không có nhánh `branch`: fetch báo "couldn't find remote ref" hoặc `ls-remote --exit-code` trả 2 (đọc được
    remote, không có ref khớp). Khác đi (mạng, khoá ref cục bộ…) → False: lỗi không chứng minh nhánh vắng."""
    if "couldn't find remote ref" in stderr:
        return True
    probe = ("ls-remote", "--exit-code", "--heads", "origin", f"refs/heads/{branch}")
    return bool(core._git(base, *probe, env=env).returncode == 2)


def carry_worktrees(core: ModuleType, prev: Doc, state: Doc) -> list[str]:
    """`loop init`: bảng worktree đã đăng ký (`xt_parallel.STATE_KEY`) so theo ID task của PLAN nên chỉ mang sang state mới
    khi CÙNG đường PLAN — mất bảng thì worktree đăng ký thành cây tuần tự, mất S-420 (T-5323). PLAN khác (đợt mới đánh số
    lại từ T-001) thì bỏ kèm một dòng báo: mang sang làm `loop record` của task trùng ID đỏ vĩnh viễn (review T-5323).
    Bộ cài không có `xt_parallel`, bảng vắng/rỗng/sai kiểu → không mang, không báo."""
    par = core.addon("parallel")
    table = prev.get(par.STATE_KEY) if par else None
    if not isinstance(table, dict) or not table:
        return []
    if prev.get("plan") == state.get("plan"):
        state[par.STATE_KEY] = table
        return []
    return [
        f"⚠ Bỏ bảng worktree đã đăng ký của PLAN cũ {prev.get('plan')} ({len(table)} mục): mục so theo ID task của PLAN"
        " đó — đăng ký lại worktree cho PLAN mới"
    ]


def _number(raw: Optional[str], integer: bool) -> Optional[float]:
    try:
        value = float(raw) if raw is not None else None
    except ValueError:
        return None
    if value is None or value != value or value in (float("inf"), float("-inf")) or value < 0:
        return None
    return int(value) if integer and value.is_integer() else (None if integer else value)


def limits(keys: Optional[dict[str, str]]) -> tuple[Doc, list[str]]:
    """({trần đã đọc}, lỗi). Thiếu `worker_budget_usd` hay `worker_max_turns` ở nhánh chính, hoặc giá trị không hợp lệ → lỗi
    (người gọi từ chối, exit 2). Khoá không bắt buộc vắng thì không có trong kết quả."""
    got: Doc = {}
    errors = []
    for key in LIMIT_KEYS:
        raw = (keys or {}).get(key)
        value = _number(raw, integer=key != "worker_budget_usd")
        if value is not None:
            got[key] = value
        elif key in REQUIRED_LIMITS or raw is not None:
            errors.append(f"{key} thiếu hoặc không hợp lệ ở xt.yaml trên nhánh chính (cần số ≥ 0)")
    return got, errors


def parse_cost(blocks: list[str]) -> Optional[float]:
    """Chi phí cộng dồn từ trailer `Xt-Cost-Usd` của commit gần nhất CÓ khoá đó (mới nhất trước). Giá trị hỏng hoặc nhiều
    giá trị trong commit đó → None (không lùi về giá trị cũ hơn: chi phí không được báo thấp đi); không có → None."""
    for block in blocks:
        lines = [x for x in block.splitlines() if x.strip()]
        if lines:
            value = _number(lines[0], integer=False) if len(lines) == 1 else None
            return float(value) if value is not None else None
    return None


def spent(core: ModuleType, base: Path, ref: str, main_ref: str, epoch: int) -> Optional[float]:
    """Chi phí đã tiêu của lát theo trailer cuối trên `--first-parent` của `<merge-base với nhánh chính>..<ref>` (bỏ qua commit
    không trailer, không đọc lịch sử nhánh chính). Không commit nào có trailer → None, trừ lượt 1 của lát chưa từng được
    giao: 0. Ref không đọc được → None."""
    merge_base = core._git(base, "merge-base", main_ref, ref)
    if merge_base.returncode != 0:
        return None
    fmt = f"--format=%(trailers:key={COST_TRAILER},valueonly)%x1e"
    log = core._git(base, "log", "--first-parent", fmt, f"{merge_base.stdout.strip()}..{ref}")
    if log.returncode != 0:
        return None
    found = parse_cost(log.stdout.split("\x1e"))
    return found if found is not None else (0.0 if epoch == 1 else None)


def _when(raw: Optional[str]) -> Optional[dt.datetime]:
    """Giờ ISO 8601 (`Z` hoặc không múi giờ = UTC); rỗng hoặc hỏng → None."""
    try:
        when = dt.datetime.fromisoformat(raw.replace("Z", "+00:00")) if raw else None
    except ValueError:
        return None
    return when.replace(tzinfo=dt.timezone.utc) if when is not None and when.tzinfo is None else when


def _age_hours(last: Optional[str], now: dt.datetime) -> Optional[float]:
    when = _when(last)
    return round((now - when).total_seconds() / 3600, 2) if when else None


def claimed_at(message: object) -> Optional[str]:
    """Giá trị trailer `Xt-Claimed-At` (khoá không phân biệt hoa thường, như git) ở đoạn cuối của thông điệp commit có từ
    hai đoạn trở lên; đúng một giá trị và là giờ ISO 8601. Khác đi → None ("chưa rõ")."""
    found = _claims(message)
    return found[0] if len(found) == 1 and _when(found[0]) is not None else None


def _claims(message: object) -> list[str]:
    """Mọi giá trị trailer `Xt-Claimed-At` ở đoạn cuối (từ đoạn thứ hai trở đi), kể cả giá trị hỏng."""
    paragraphs = re.split(r"\n[ \t]*\n", message.strip()) if isinstance(message, str) else []
    prefix = CLAIMED_TRAILER.lower() + ":"
    tail = paragraphs[-1].splitlines() if len(paragraphs) > 1 else []
    return [line.split(":", 1)[1].strip() for line in tail if line.lower().startswith(prefix)]


def status(
    remote: Remote, held: dict[str, Doc], main_sha: str, stale_hours: float, now: dt.datetime, open_slices: set[str]
) -> list[Doc]:
    """Lát đang có chủ và còn việc: lượt, nhánh, số commit trên nhánh lượt (gồm commit nhận việc), tuổi = giờ từ lần nhận
    hoặc commit cuối, lấy mốc muộn hơn; quá hạn (chỉ báo, không tự tiếp quản). Ref cũ không có commit nhận việc: tuổi theo
    commit cuối, chưa có commit thì chưa rõ. Thời điểm nhận `claimed_at` = trailer `Xt-Claimed-At` của commit mới nhất mang nó — lượt hiện tại, AUD-HAR-845 (chưa có
    hay không đọc được → None)."""
    rows = []
    for first, c in sorted(held.items()):
        if first not in open_slices:
            continue
        ahead, last, claim_msg = remote.ahead(main_sha, c["sha"]) if c["sha"] else (0, None, None)
        claimed = claimed_at(claim_msg) if ahead else None
        ages = [a for a in (_age_hours(last, now), _age_hours(claimed, now)) if a is not None]
        age = min(ages) if ahead and ages else None
        rows.append(
            {
                "slice": first,
                "epoch": c["epoch"],
                "ref": c["ref"],
                "commits": ahead,
                "age_hours": age,
                "stale": bool(age is not None and age > stale_hours),
                "age_note": "ok" if age is not None else "chưa rõ tuổi",
                "claimed_at": claimed,
            }
        )
    return rows


class GhRemote:
    """Remote thật: REST qua `gh api` (không GraphQL, như phần còn lại của xt.py)."""

    def __init__(self, core: ModuleType) -> None:
        self.core = core

    def refs(self, plan: str) -> list[Doc]:
        pages = self.core._gh_api(f"repos/{{owner}}/{{repo}}/git/matching-refs/heads/xt/{plan}/", paginate=True)
        return [item for page in pages if isinstance(page, list) for item in page if isinstance(item, dict)]

    def _post(self, path: str, *fields: str) -> Optional[subprocess.CompletedProcess[str]]:
        """POST `git/<path>` với các trường chuỗi; không chạy được `gh` hay quá giờ → None."""
        cmd = ["gh", "api", "-X", "POST", f"repos/{{owner}}/{{repo}}/git/{path}"]
        cmd += [part for field in fields for part in ("-f", field)]
        try:
            return subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=self.core.GH_TIMEOUT)
        except (OSError, subprocess.TimeoutExpired):
            return None

    def create_claim(self, base_sha: str, message: str) -> Optional[str]:
        """SHA commit rỗng (cùng cây với cha `base_sha`) mang `message`; đọc cha hay tạo commit lỗi → None."""
        try:
            tree = self.core._gh_one(f"repos/{{owner}}/{{repo}}/git/commits/{base_sha}").get("tree")
            tree_sha = tree.get("sha") if isinstance(tree, dict) else None
            fields = (f"message={message}", f"tree={tree_sha}", f"parents[]={base_sha}")
            r = self._post("commits", *fields) if isinstance(tree_sha, str) else None
            made = json.loads(r.stdout) if r is not None and r.returncode == 0 else None
        except (self.core.PrInputError, ValueError):
            return None
        sha = made.get("sha") if isinstance(made, dict) else None
        return sha if isinstance(sha, str) and SHA_RE.fullmatch(sha) else None

    def create_ref(self, name: str, sha: str) -> str:
        r = self._post("refs", f"ref={name}", f"sha={sha}")
        if r is None:
            return FAILED
        if r.returncode == 0:
            return CREATED
        return EXISTS if "HTTP 422" in r.stderr and "already exists" in r.stderr.lower() else FAILED

    def ahead(self, base_sha: str, sha: str) -> tuple[int, Optional[str], Optional[str]]:
        """(số commit của worker, giờ commit cuối, thông điệp commit MỚI NHẤT có dòng `Xt-Claimed-At`). Compare trả commit
        cũ trước, tối đa 250: chỉ đọc thông điệp khi danh sách đủ (`ahead_by` bằng số đã trả), không đoán. Mới nhất như
        `spent()` (AUD-HAR-845): ref lượt r2 tạo từ đầu nhánh r1 nên commit cũ nhất là của r1. Dừng ở commit có dòng dù giá
        trị hỏng (`claimed_at` → None, như `parse_cost`): không lùi về giờ nhận của lượt trước (AUD-HAR-865)."""
        got = self.core._gh_one(f"repos/{{owner}}/{{repo}}/compare/{base_sha}...{sha}")
        commits = got.get("commits") if isinstance(got.get("commits"), list) else []
        last = commits[-1].get("commit", {}).get("committer", {}).get("date") if commits else None
        raw = got.get("ahead_by")
        ahead = raw if isinstance(raw, int) else 0
        msgs = [c.get("commit", {}).get("message") for c in reversed(commits)] if ahead == len(commits) else []
        claim = next((m for m in msgs if _claims(m)), None)
        return ahead, (last if isinstance(last, str) else None), claim


def _context(core: ModuleType, args: argparse.Namespace) -> Optional[tuple[Path, Path, str]]:
    base = core.project_dir()
    plan_arg = args.plan or str((core.read_state(base) or {}).get("plan") or PLAN_DEFAULT)
    plan = base / plan_arg
    if not plan.is_file():
        print(f"✗ không thấy PLAN: {plan_arg}", file=sys.stderr)
        return None
    return base, plan, plan.stem


def _main_sha(core: ModuleType, base: Path) -> Optional[tuple[str, str]]:
    ref = core.progress_base_ref(base)
    sha = core._git(base, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").stdout.strip() if ref else ""
    return (ref, sha) if ref and sha else None


def cmd_next(core: ModuleType, args: argparse.Namespace, remote: Optional[Remote] = None) -> int:
    ctx = _context(core, args)
    if ctx is None:
        return 2
    base, plan, stem = ctx
    attempts: list[str] = []
    keys = committed_keys(core, base, attempts)
    got, _ = limits(keys)
    if keys is None or ("worker_max_parallel" in keys and "worker_max_parallel" not in got):
        tried = f" ({'; '.join(attempts)})" if attempts else ""
        print(
            f"✗ không đọc được trần worker_max_parallel ở xt.yaml trên nhánh chính (đã thử origin/main, origin/master{tried})"
            " — không nhận việc",
            file=sys.stderr,
        )
        return 2
    try:
        held = claims((remote or GhRemote(core)).refs(stem))
    except (core.PrInputError, ValueError) as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2
    chosen, why = next_slice(slices(core, plan), held, got.get("worker_max_parallel"))
    out = {"slice": chosen["id"] if chosen else None, "name": chosen["name"] if chosen else None, "reason": why}
    print(
        json.dumps(out, ensure_ascii=False)
        if args.json
        else (f"lát kế: {out['slice']} — {out['name']}" if chosen else f"không có lát để nhận ({why})")
    )
    return 0 if chosen else 1


def cmd_status(
    core: ModuleType, args: argparse.Namespace, remote: Optional[Remote] = None, now: Optional[dt.datetime] = None
) -> int:
    ctx = _context(core, args)
    if ctx is None:
        return 2
    base, plan, stem = ctx
    main = _main_sha(core, base)
    if main is None:
        print("✗ không đọc được nhánh chính của remote (git fetch origin)", file=sys.stderr)
        return 2
    stale = _number(core._xt_keys(base).get("worker_stale_hours"), False)  # đọc ở cây: chỉ ảnh hưởng việc báo
    live = remote or GhRemote(core)
    open_slices = {s["first"] for s in slices(core, plan) if s["open"]}
    try:
        held = claims(live.refs(stem))
        rows = status(
            live,
            held,
            main[1],
            stale if stale is not None else STALE_HOURS_DEFAULT,
            now or dt.datetime.now(dt.timezone.utc),
            open_slices,
        )
    except (core.PrInputError, ValueError) as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, sort_keys=True))
        return 0
    for r in rows:
        print(_status_line(r))
    return 0


def _status_line(r: Doc) -> str:
    """Một dòng `worker status`: lát, lượt, nhánh, số commit, tuổi, `Xt-Claimed-At`, quá hạn (SPEC §2.3)."""
    age = f"tuổi {r['age_hours']} h" if r["age_hours"] is not None else r["age_note"]
    late = " · QUÁ HẠN (chỉ báo)" if r["stale"] else ""
    branch = str(r["ref"]).removeprefix("refs/heads/")
    claimed = r["claimed_at"] or "chưa rõ"
    return (
        f"{r['slice']} · r{r['epoch']} · {branch} · {r['commits']} commit · {age} · {CLAIMED_TRAILER} {claimed}{late}"
    )


def add_parsers(sub: Any, core: ModuleType) -> None:
    """`worker next|status` (SPEC-factory-parallel §2.3)."""
    worker = sub.add_parser("worker", help="worker ngoài phiên: lát kế tiếp và trạng thái nhận việc (F-133)")
    cmds = worker.add_subparsers(dest="worker_cmd", required=True)
    for name, fn, help_ in (
        ("next", cmd_next, "lát kế tiếp chưa có ref lượt nào của PLAN đang mở"),
        ("status", cmd_status, "lát đang có chủ, lượt, tuổi, nhánh quá hạn"),
    ):
        p = cmds.add_parser(name, help=help_)
        p.add_argument("--plan", help=f"PLAN (mặc định PLAN của vòng, hoặc {PLAN_DEFAULT})")
        p.add_argument("--json", action="store_true")
        p.set_defaults(fn=lambda a, f=fn: f(core, a))
