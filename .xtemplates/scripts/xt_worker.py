"""Worker ngoài phiên, lát 1 (SPEC-factory-parallel §2.3, F-133, T-3853): nhận việc bằng phép tạo ref cùng tên, trần đọc từ
nhánh chính, chi phí cộng dồn đọc từ trailer, `worker next` và `worker status`. Chưa có `loop run --worktree`, `reassign`,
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
EXISTS = "exists"
CREATED = "created"
FAILED = "failed"


class Remote(Protocol):
    """Phần remote worker cần; bản thật là `GhRemote` (REST qua `gh api`), test dùng bản giả."""

    def refs(self, plan: str) -> list[Doc]: ...
    def create_ref(self, name: str, sha: str) -> str: ...
    def ahead(self, base_sha: str, sha: str) -> tuple[int, Optional[str]]: ...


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


def claim(remote: Remote, plan: str, slice_first: str, main_sha: str, epoch: int = 1) -> str:
    """Nhận việc: tạo ref lượt `epoch` trỏ đầu nhánh chính. `created` → có chủ; `exists` (422) → lát đã có chủ, chọn lát
    kế; mọi lỗi khác → `failed`, coi như chưa nhận và không làm việc. Không có bước "liệt kê lại, sớm hơn thắng"."""
    return remote.create_ref(ref_name(plan, slice_first, epoch), main_sha)


def slices(core: ModuleType, plan: Path) -> list[Doc]:
    """Các lát của PLAN theo thứ tự: `{id, first, name, open, after}`. `open` = task chưa xong; `after` = task ngoài lát mà
    task còn mở của lát phụ thuộc (`sau:`). Lát = mục `### ` của PLAN (như sổ lát)."""
    tasks = core.parse_plan(plan)
    done = {t["id"] for t in tasks if t["state"] == "x"}
    order: dict[str, Doc] = {}
    for t in tasks:
        sid = core.slice_of(plan, t["id"])
        entry = order.setdefault(
            sid, {"id": sid, "first": sid.split("/", 1)[1], "name": t["section"], "open": [], "after": []}
        )
        if t["state"] == " ":
            entry["open"].append(t["id"])
            entry["after"] += [d for d in t["after"] if d not in done]
    for entry in order.values():
        own = set(entry["open"])
        entry["after"] = sorted({d for d in entry["after"] if d not in own})
    return list(order.values())


def next_slice(
    plan_slices: list[Doc], held: dict[str, Doc], max_parallel: Optional[int] = None
) -> tuple[Optional[Doc], str]:
    """(lát kế tiếp chưa có ref lượt nào mà phụ thuộc đã xong, lý do rỗng) hoặc (None, mã lý do). Số lát đang có chủ còn
    việc chạm `worker_max_parallel` → `max_parallel`."""
    working = [s for s in plan_slices if s["open"] and s["first"] in held]
    if max_parallel is not None and len(working) >= max_parallel:
        return None, "max_parallel"
    waiting = False
    for s in plan_slices:
        if not s["open"] or s["first"] in held:
            continue
        if s["after"]:
            waiting = True
            continue
        return s, ""
    return None, "waiting_dependencies" if waiting else "no_open_slice"


def committed_keys(core: ModuleType, base: Path) -> Optional[dict[str, str]]:
    """Khoá `xt.yaml` ở bản đã commit trên nhánh chính của remote, không phải cây làm việc (SPEC §2.3: trần không tự nới
    được). Không đọc được nhánh chính hay tệp → None."""
    ref = core.progress_base_ref(base)
    shown = core._git(base, "show", f"{ref}:xt.yaml") if ref else None
    return core._yaml_keys(shown.stdout) if shown is not None and shown.returncode == 0 else None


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


def _age_hours(last: Optional[str], now: dt.datetime) -> Optional[float]:
    try:
        when = dt.datetime.fromisoformat(last.replace("Z", "+00:00")) if last else None
    except ValueError:
        return None
    if when is not None and when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    return round((now - when).total_seconds() / 3600, 2) if when else None


def status(
    remote: Remote, held: dict[str, Doc], main_sha: str, stale_hours: float, now: dt.datetime, open_slices: set[str]
) -> list[Doc]:
    """Lát đang có chủ và còn việc: lượt, nhánh, số commit của worker, tuổi, quá hạn (chỉ báo, không tự tiếp quản)."""
    rows = []
    for first, c in sorted(held.items()):
        if first not in open_slices:
            continue
        ahead, last = remote.ahead(main_sha, c["sha"]) if c["sha"] else (0, None)
        age = _age_hours(last, now) if ahead else None
        rows.append(
            {
                "slice": first,
                "epoch": c["epoch"],
                "ref": c["ref"],
                "commits": ahead,
                "age_hours": age,
                "stale": bool(age is not None and age > stale_hours),
                "age_note": "ok" if age is not None else "chưa rõ tuổi",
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

    def create_ref(self, name: str, sha: str) -> str:
        cmd = ["gh", "api", "-X", "POST", "repos/{owner}/{repo}/git/refs", "-f", f"ref={name}", "-f", f"sha={sha}"]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=self.core.GH_TIMEOUT)
        except (OSError, subprocess.TimeoutExpired):
            return FAILED
        if r.returncode == 0:
            return CREATED
        return EXISTS if "HTTP 422" in r.stderr and "already exists" in r.stderr.lower() else FAILED

    def ahead(self, base_sha: str, sha: str) -> tuple[int, Optional[str]]:
        got = self.core._gh_one(f"repos/{{owner}}/{{repo}}/compare/{base_sha}...{sha}")
        commits = got.get("commits") if isinstance(got.get("commits"), list) else []
        last = commits[-1].get("commit", {}).get("committer", {}).get("date") if commits else None
        ahead = got.get("ahead_by")
        return (ahead if isinstance(ahead, int) else 0), (last if isinstance(last, str) else None)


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
    keys = committed_keys(core, base)
    got, _ = limits(keys)
    if keys is None or ("worker_max_parallel" in keys and "worker_max_parallel" not in got):
        print("✗ không đọc được trần worker_max_parallel ở xt.yaml trên nhánh chính — không nhận việc", file=sys.stderr)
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
        late = " · QUÁ HẠN (chỉ báo)" if r["stale"] else ""
        print(f"{r['slice']} · r{r['epoch']} · {r['commits']} commit · {r['age_note']}{late}")
    return 0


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
