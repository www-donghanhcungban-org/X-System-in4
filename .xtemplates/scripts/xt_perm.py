"""PERM-CHECK lõi chỉ đọc: PC-01…PC-09 (SPEC-perm-check, D-754, ADR-0171, T-5752, T-5753).

Mỗi kiểm là một hàm `pcNN(ctx) -> Result` đăng ký ở `CHECKS`. Không ghi gì, không đổi quyền: mọi lệnh ngoài đi qua MỘT
hàm `Ctx.run` (mặc định `run_cmd`, test thay bằng giả). Không đọc được nguồn → `UNK` kèm cách làm cho biết, không đoán
và không tìm đường khác (`LOOP-STOP-025`). Mức tự chủ, `merge_actor`, khoá `xt.yaml` và mô-đun lõi (`xt`) do bên gọi đọc
rồi truyền vào (một nhà: `xt.py`).
"""

from __future__ import annotations

import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import xt_automode
import xt_denials
import xt_deploy
import xt_merge_actor

OK, WARN, UNK, FAIL = "OK", "WARN", "UNK", "FAIL"
SEVERITY = (OK, WARN, UNK, FAIL)  # tăng dần; gộp nhiều phần lấy mức nặng nhất
TIMEOUT = 30  # giây cho mỗi lệnh ngoài
AUTONOMOUS_MODES = ("auto", "bypassPermissions", "plan")  # ADR-0127: chế độ không đứng chờ hỏi
SETTINGS = xt_automode.FILES  # (".claude/settings.json", ".claude/settings.local.json")
REQUIRED_DENY = (  # mục `deny` bắt buộc (khớp nguyên văn, như `.claude/settings.json` của khung)
    "Bash(sudo *)",
    "Bash(git push --force *)",
    "Bash(git push -f *)",
    "Bash(rm -rf /*)",
    "Bash(rm -rf ~*)",
    "Read(**/*.pem)",
    "Read(**/*.key)",
    "Read(**/*id_rsa*)",
)
SCOPES = ("repo", "workflow")
STEWARD_KEY = "XT_STEWARD_TOKEN"  # tên secret, không bao giờ đọc giá trị
RULESET = ".github/rulesets/main.json"
TMP_MIN_FREE = 0.10
PY_MIN = (3, 13)
SANDBOX_TOOLS = ("socat", "bwrap")
FIX_REFRESH = "gh auth refresh -s repo,workflow"
SETUP = "scripts/xt-perm-setup.sh"  # script chủ chạy (SPEC §3.3); dự án đích: `.xtemplates/scripts/…` (`scripts_dir`)
INSTALLED = ".xtemplates/"  # tiền tố bản cài ở dự án đích
PLAN = "docs/autopilot/PLAN.md"
GRANT_SOURCE = f"grant đọc từ {PLAN} của cây làm việc, không đối chiếu nhánh chính"
DENIAL_WINDOW = datetime.timedelta(hours=24)
DENIAL_FIX = (
    "chủ xem `/permissions` → Recently blocked, `claude auto-mode config`, RUNBOOK-AUTO-MODE §3; "
    "agent `loop defer`/`loop block`, không đổi cách gọi cho cùng hiệu ứng"
)


@dataclass(frozen=True)
class Run:
    code: int
    out: str
    err: str


@dataclass(frozen=True)
class Result:
    """Một dòng kết quả: `fix` là lệnh sửa (FAIL/WARN) hoặc cách làm cho biết (UNK)."""

    id: str
    level: str
    who: str
    reason: str
    fix: str = ""

    def as_dict(self) -> dict[str, str]:
        return {"id": self.id, "level": self.level, "who": self.who, "reason": self.reason, "fix": self.fix}


Part = tuple[str, str, str]  # (mức, lý do, lệnh sửa)
Runner = Callable[[Sequence[str]], Run]


def run_cmd(argv: Sequence[str]) -> Run:
    """Hàm DUY NHẤT gọi lệnh ngoài: không shell, không stdin, có hạn giờ. Thiếu chương trình → 127, quá hạn → 124."""
    env = dict(os.environ, GH_PROMPT_DISABLED="1", NO_COLOR="1")
    try:
        p = subprocess.run(
            list(argv), capture_output=True, text=True, timeout=TIMEOUT, check=False, stdin=subprocess.DEVNULL, env=env
        )
    except FileNotFoundError:
        return Run(127, "", f"không thấy chương trình `{argv[0]}`")
    except subprocess.TimeoutExpired:
        return Run(124, "", f"`{argv[0]}` quá {TIMEOUT} giây")
    except OSError as exc:
        return Run(126, "", f"`{argv[0]}` không chạy được ({type(exc).__name__})")
    return Run(p.returncode, p.stdout, p.stderr)


def home_settings() -> Path | None:
    """`~/.claude/settings.json`; không xác định được HOME → None (PC-09 `UNK`, doctor/SessionStart không văng)."""
    try:
        return Path.home() / ".claude" / "settings.json"
    except RuntimeError:
        return None


def utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


@dataclass
class Ctx:
    """Dữ kiện đầu vào: gốc repo, payload hook, mức tự chủ (0–4) và `merge_actor` đã đọc từ xt.yaml."""

    base: Path
    level: int
    merge_actor: str = xt_merge_actor.DEFAULT
    payload: Mapping[str, Any] = field(default_factory=dict)
    run: Runner = run_cmd
    tmp: Path = field(default_factory=lambda: Path(tempfile.gettempdir()))
    python: tuple[int, int] = (sys.version_info[0], sys.version_info[1])
    platform: str = sys.platform
    which: Callable[[str], str | None] = shutil.which
    repo_info: tuple[str, str, str] | None = None  # (slug, nhánh mặc định, lý do lỗi) — đọc một lần
    config: Mapping[str, str] | None = None  # khoá xt.yaml (PC-06); None → PC-06 `UNK`
    core: xt_deploy.Core | None = None  # mô-đun `xt` (luật canary/grant một nhà); None → PC-06 `UNK`
    clock: Callable[[], datetime.datetime] = utc_now
    user_settings: Path | None = field(default_factory=lambda: home_settings())  # PC-09, chỉ đọc; None → `UNK`
    level_note: str = ""  # vì sao mức hiệu lực thấp hơn cây làm việc (make_ctx); in ở đầu báo cáo


def scripts_dir(base: Path) -> str:
    """Thư mục script trong lời sửa: `scripts/` ở repo khung, `.xtemplates/scripts/` ở dự án đích (như `xt.xt_cmd`)."""
    return f"{INSTALLED}scripts/" if (base / INSTALLED / "scripts" / "xt.py").is_file() else "scripts/"


def first_line(text: str) -> str:
    return next((ln.strip() for ln in text.splitlines() if ln.strip()), "")[:200]


def gh_json(ctx: Ctx, args: Sequence[str]) -> tuple[Any, str]:
    """`gh <args>` qua `ctx.run`: (JSON, "") hoặc (None, lý do lấy từ dòng lỗi đầu của gh)."""
    r = ctx.run(["gh", *args])
    if r.code != 0:
        return None, first_line(r.err) or f"`gh {args[0]}` thoát {r.code}"
    try:
        return json.loads(r.out), ""
    except ValueError:
        return None, f"`gh {args[0]}` trả dữ liệu không phải JSON"


def repo(ctx: Ctx) -> tuple[str, str, str]:
    """(owner/repo, nhánh mặc định, "") hoặc ("", "", lý do) — `gh repo view` chạy một lần cho mọi kiểm."""
    if ctx.repo_info is None:
        data, why = gh_json(ctx, ["repo", "view", "--json", "nameWithOwner,defaultBranchRef"])
        info = data if isinstance(data, dict) else {}
        slug = info.get("nameWithOwner")
        ref = info.get("defaultBranchRef")
        branch = ref.get("name") if isinstance(ref, dict) else None
        if isinstance(slug, str) and slug.count("/") == 1 and isinstance(branch, str) and branch:
            ctx.repo_info = (slug, branch, "")
        else:
            ctx.repo_info = ("", "", why or "`gh repo view` thiếu nameWithOwner/defaultBranchRef")
    return ctx.repo_info


def merge(pc: str, who: str, parts: Sequence[Part]) -> Result:
    """Gộp các phần của một kiểm: mức nặng nhất; lý do và lệnh sửa của các phần khác OK (hết OK thì lý do của tất cả)."""
    level = max((p[0] for p in parts), key=SEVERITY.index)
    shown = [p for p in parts if p[0] != OK] or list(parts)
    fixes = dict.fromkeys(p[2] for p in shown if p[2])
    return Result(pc, level, who, "; ".join(p[1] for p in shown), "; ".join(fixes))


# PC-01 — chế độ quyền phiên


def pc01(ctx: Ctx) -> Result:
    mode = ctx.payload.get("permission_mode")
    if not isinstance(mode, str) or not mode:
        how = "chạy từ hook phiên (payload có permission_mode) hoặc xem chế độ ở dòng trạng thái của Claude Code"
        return Result("PC-01", UNK, "H", "payload không có permission_mode", how)
    if mode in AUTONOMOUS_MODES:
        return Result("PC-01", OK, "H", f"chế độ {mode}")
    fix = "chọn Auto: Shift+Tab hoặc `claude --permission-mode auto` (ADR-0127)"
    return Result("PC-01", WARN, "H", f"chế độ {mode[:40]} sẽ dừng chờ hỏi", fix)


# PC-02 — settings dự án


def read_settings(base: Path, rel: str) -> tuple[dict[str, Any] | None, str]:
    """(object, "") · (None, "") khi vắng tệp · (None, lý do) khi không đọc/không phân tích được."""
    path = base / rel
    if not path.is_file():
        return None, ""
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return None, f"{rel}: không đọc được ({type(exc).__name__})"
    if not isinstance(obj, dict):
        return None, f"{rel}: không phải object JSON"
    return obj, ""


def rules(objs: Mapping[str, dict[str, Any]], key: str) -> set[str]:
    perms = [p for o in objs.values() if isinstance(p := o.get("permissions"), dict)]
    return {r for p in perms if isinstance(lst := p.get(key), list) for r in lst if isinstance(r, str)}


def covers_bash(entry: Any) -> bool:
    if not isinstance(entry, dict):
        return False
    matcher = entry.get("matcher")
    return matcher in (None, "", "*") or (isinstance(matcher, str) and "Bash" in matcher.split("|"))


def guard_hooked(obj: dict[str, Any]) -> bool:
    """Có hook PreToolUse áp cho Bash mà lệnh gọi guard."""
    hooks = obj.get("hooks")
    entries = hooks.get("PreToolUse") if isinstance(hooks, dict) else None
    if not isinstance(entries, list):
        return False
    cmds = [
        h.get("command")
        for e in entries
        if covers_bash(e) and isinstance(e.get("hooks"), list)
        for h in e["hooks"]
        if isinstance(h, dict)
    ]
    return any(isinstance(c, str) and "guard" in c for c in cmds)


def mode_keys(rel: str, obj: dict[str, Any]) -> list[str]:
    """Khoá chế độ sai chỗ của một tệp: `autoMode`/`defaultMode` (mọi giá trị) và `disableAutoMode: disable`."""
    perms = obj.get("permissions")
    perms = perms if isinstance(perms, dict) else {}
    found = xt_automode.problems(obj)
    if "defaultMode" in perms and perms.get("defaultMode") != "auto":
        found.append("permissions.defaultMode")
    if "disable" in (obj.get("disableAutoMode"), perms.get("disableAutoMode")):
        found.append("disableAutoMode: disable (autopilot cần Auto)")
    return [f"{rel}: {k}" for k in found]


def settings_gaps(objs: Mapping[str, dict[str, Any]]) -> list[str]:
    gaps: list[str] = []
    if "Bash" not in rules(objs, "allow"):
        gaps.append("permissions.allow thiếu `Bash`")
    missing = [d for d in REQUIRED_DENY if d not in rules(objs, "deny")]
    if missing:
        gaps.append("permissions.deny thiếu " + ", ".join(missing))
    ask = rules(objs, "ask")
    if ask:
        gaps.append(f"permissions.ask không rỗng ({len(ask)} mục)")
    if not any(guard_hooked(o) for o in objs.values()):
        gaps.append("không có hook PreToolUse gọi guard cho Bash")
    for rel, obj in objs.items():
        gaps.extend(mode_keys(rel, obj))
    return gaps


def pc02(ctx: Ctx) -> Result:
    objs: dict[str, dict[str, Any]] = {}
    unread: list[str] = []
    for rel in SETTINGS:
        obj, why = read_settings(ctx.base, rel)
        if why:
            unread.append(why)
        elif obj is not None:
            objs[rel] = obj
    if unread:
        return Result("PC-02", UNK, "A", "; ".join(unread), "sửa JSON của tệp settings rồi chạy lại")
    if SETTINGS[0] not in objs:
        return Result("PC-02", FAIL, "A", f"thiếu {SETTINGS[0]}", "khôi phục tệp từ bản cài của khung (install.py)")
    gaps = settings_gaps(objs)
    if gaps:
        fix = "sửa .claude/settings*.json bằng Edit, nêu lý do trong commit (RUNBOOK-AUTO-MODE)"
        return Result("PC-02", FAIL, "A", "; ".join(gaps), fix)
    return Result("PC-02", OK, "A", "settings dự án đủ allow/deny/ask/guard, không khoá chế độ sai chỗ")


# PC-03 — GitHub CLI


def gh_account(ctx: Ctx) -> tuple[dict[str, Any] | None, Part]:
    """Tài khoản `gh` đang dùng: (mục hosts, phần OK) hoặc (None, phần FAIL/UNK)."""
    data, why = gh_json(ctx, ["auth", "status", "--active", "--json", "hosts"])
    hosts = data.get("hosts") if isinstance(data, dict) else None
    if not isinstance(hosts, dict):
        return None, (UNK, f"không đọc được `gh auth status` ({why or 'dạng lạ'})", "cài gh có `auth status --json`")
    active = [
        a for lst in hosts.values() if isinstance(lst, list) for a in lst if isinstance(a, dict) and a.get("active")
    ]
    if not active:
        return None, (FAIL, "gh chưa đăng nhập", "gh auth login")
    acct = active[0]
    login = str(acct.get("login", "?"))[:60]
    if acct.get("state") != "success":
        return None, (FAIL, f"phiên gh của `{login}` lỗi", "gh auth login")
    return acct, (OK, f"gh đăng nhập `{login}`", "")


def scope_part(acct: Mapping[str, Any]) -> Part:
    raw = acct.get("scopes")
    have = {s.strip() for s in raw.split(",")} - {""} if isinstance(raw, str) else set()
    if not have:
        how = "token fine-grained hoặc từ biến môi trường: kiểm quyền Contents và Workflows của token trên GitHub"
        return (UNK, "gh không báo scope của token", how)
    missing = [s for s in SCOPES if s not in have]
    if missing:
        return (FAIL, "token gh thiếu scope " + ", ".join(missing), FIX_REFRESH)
    return (OK, "scope repo, workflow", "")


def push_part(ctx: Ctx, login: str) -> Part:
    slug, _branch, why = repo(ctx)
    if why:
        return (UNK, f"không xác định được repo ({why})", "chạy trong repo có remote GitHub")
    perms, why = gh_json(ctx, ["api", f"repos/{slug}", "--jq", ".permissions"])
    if not isinstance(perms, dict):
        return (UNK, f"không đọc được quyền trên {slug} ({why or 'dạng lạ'})", f"gh api repos/{slug} --jq .permissions")
    if perms.get("push") is True:
        return (OK, f"`{login}` có push trên {slug}", "")
    return (
        FAIL,
        f"`{login}` không có push trên {slug}",
        f"chủ repo cấp quyền Write cho `{login}` (Settings → Collaborators)",
    )


def pc03(ctx: Ctx) -> Result:
    acct, auth = gh_account(ctx)
    if acct is None:
        return merge("PC-03", "H", [auth])
    login = str(acct.get("login", "?"))[:60]
    return merge("PC-03", "H", [auth, scope_part(acct), push_part(ctx, login)])


# PC-04 — máy merge


def secret_names(data: Any, key: str) -> set[str] | None:
    """Tên trong danh sách secret (`gh secret list --json name` là list; API organization-secrets là {secrets: [...]})."""
    items = data.get(key) if key and isinstance(data, dict) else data
    if not isinstance(items, list):
        return None
    return {n for d in items if isinstance(d, dict) and isinstance(n := d.get("name"), str)}


def page_names(data: Any) -> set[str] | None:
    """Tên secret qua mọi trang: `gh api --paginate --slurp` trả list các trang `{secrets: [...]}`; trang lạ → None."""
    pages = [secret_names(p, "secrets") for p in data] if isinstance(data, list) else [None]
    return None if any(p is None for p in pages) else {n for p in pages if p is not None for n in p}


def org_shared(ctx: Ctx, slug: str) -> Part | None:
    """Secret tổ chức chia cho repo: có tên → OK; chủ không phải tổ chức (404/422) → None; lỗi khác → UNK."""
    data, why = gh_json(ctx, ["api", "--paginate", "--slurp", f"repos/{slug}/actions/organization-secrets"])
    names = page_names(data)
    if names is None:
        if "HTTP 404" in why or "HTTP 422" in why:
            return None
        return (UNK, f"không đọc được secret tổ chức ({why or 'dạng lạ'})", "chủ xem Settings → Secrets → Actions")
    return (OK, f"{STEWARD_KEY} là secret tổ chức", "") if STEWARD_KEY in names else None


def pc04(ctx: Ctx) -> Result:
    actor = ctx.merge_actor
    if actor not in xt_merge_actor.ACTORS:
        return Result("PC-04", UNK, "H", f"merge_actor lạ: {actor[:40]}", "đặt merge_actor: steward|session|human")
    if actor != "steward":
        return Result("PC-04", OK, "H", f"merge_actor: {actor} — không cần {STEWARD_KEY}")
    slug, _branch, why = repo(ctx)
    if why:
        return Result("PC-04", UNK, "H", f"không xác định được repo ({why})", "chạy trong repo có remote GitHub")
    data, why = gh_json(ctx, ["secret", "list", "--repo", slug, "--json", "name"])
    names = secret_names(data, "")
    if names is None:
        how = f"cần quyền admin: chủ chạy `gh secret list --repo {slug}`"
        return Result("PC-04", UNK, "H", f"không đọc được danh sách secret ({why or 'dạng lạ'})", how)
    if STEWARD_KEY in names:
        return Result("PC-04", OK, "H", f"có secret {STEWARD_KEY}")
    shared = org_shared(ctx, slug)
    if shared is not None:
        return merge("PC-04", "H", [shared])
    fix = f"gh secret set {STEWARD_KEY} --repo {slug}"
    return Result("PC-04", FAIL, "H", f"merge_actor: steward mà thiếu secret {STEWARD_KEY}", fix)


# PC-05 — ruleset nhánh chính


def parse_rules(data: Any) -> tuple[set[str], bool] | None:
    """(tên check bắt buộc, strict up-to-date) từ list rule dạng `rules/branches/{b}` hoặc `rules` của tệp ruleset."""
    if not isinstance(data, list):
        return None
    names: set[str] = set()
    strict = False
    for rule in data:
        if not isinstance(rule, dict):
            return None
        if rule.get("type") != "required_status_checks":
            continue
        params = rule.get("parameters")
        if not isinstance(params, dict):
            return None
        checks = params.get("required_status_checks")
        if not isinstance(checks, list):
            return None
        strict |= params.get("strict_required_status_checks_policy") is True
        names |= {c["context"] for c in checks if isinstance(c, dict) and isinstance(c.get("context"), str)}
    return names, strict


def classic_checks(ctx: Ctx, slug: str, ref: str) -> tuple[set[str], bool] | str:
    """Bảo vệ nhánh kiểu cũ: 404 = không bảo vệ (rỗng); lỗi khác → lý do."""
    data, why = gh_json(ctx, ["api", f"repos/{slug}/branches/{ref}/protection/required_status_checks"])
    if data is None and "HTTP 404" in why:
        return set(), False
    contexts = data.get("contexts") if isinstance(data, dict) else None
    if not isinstance(contexts, list):
        return f"không đọc được bảo vệ nhánh ({why or 'dạng lạ'})"
    return {c for c in contexts if isinstance(c, str)}, data.get("strict") is True


def live_checks(ctx: Ctx, slug: str, branch: str) -> tuple[set[str], bool] | str:
    """Check bắt buộc đang hiệu lực của nhánh: rules (đọc được với quyền đọc), không có thì bảo vệ kiểu cũ."""
    ref = urllib.parse.quote(branch, safe="")
    data, why = gh_json(ctx, ["api", f"repos/{slug}/rules/branches/{ref}?per_page=100"])
    parsed = parse_rules(data)
    if parsed is None:
        return f"không đọc được rules của nhánh {branch} ({why or 'dạng lạ'})"
    return parsed if parsed[0] else classic_checks(ctx, slug, ref)


def declared_checks(base: Path) -> tuple[set[str], bool] | str:
    """(check, strict) khai ở `.github/rulesets/main.json` của repo; vắng tệp → rỗng (chỉ đòi có ít nhất một check)."""
    obj, why = read_settings(base, RULESET)
    if why:
        return why
    parsed = parse_rules(obj.get("rules")) if obj is not None else (set(), False)
    return parsed if parsed is not None else f"{RULESET}: `rules` dạng lạ"


def pc05_fix(ctx: Ctx, edit_strict: bool) -> str:
    """Lời sửa PC-05. Tệp khai chưa strict mà mức cần strict: phải sửa tệp trước — áp lại tệp chưa đổi không hết lỗi
    (tệp mẫu để `false` có chủ ý, BASE-GATE-007; D-898). Script áp tự tạo ruleset khi repo chưa có, nên không in lệnh
    POST riêng (chủ chạy từ trên xuống sẽ tạo trùng)."""
    apply = (
        f"chủ (admin) áp {RULESET} bằng `{scripts_dir(ctx.base)}xt-perm-setup.sh --apply` "
        "(cập nhật ruleset cùng tên hoặc tạo mới)"
    )
    if not edit_strict:
        return apply
    edit = (
        f"đặt strict_required_status_checks_policy=true trong {RULESET} rồi mới áp "
        f"(tệp mẫu để false có chủ ý theo BASE-GATE-007, L{ctx.level} cần true)"  # không `; `: `commands` tách ở đó
    )
    return f"{edit}; {apply}"


def pc05(ctx: Ctx) -> Result:
    slug, branch, why = repo(ctx)
    live = live_checks(ctx, slug, branch) if not why else f"không xác định được repo ({why})"
    declared = declared_checks(ctx.base)
    if isinstance(live, str) or isinstance(declared, str):
        reason = live if isinstance(live, str) else str(declared)
        return Result("PC-05", UNK, "H", reason, f"chủ (admin) chạy `gh api repos/{slug or '{owner}/{repo}'}/rulesets`")
    names, strict = live
    want, want_strict = declared
    gaps = [] if names else [f"nhánh {branch} không có check bắt buộc"]
    missing = sorted(want - names)
    if missing:
        gaps.append("thiếu check bắt buộc " + ", ".join(missing))
    strict_gap = ctx.level >= 3 and not strict
    if strict_gap:
        gaps.append(f"L{ctx.level} cần strict up-to-date")
    if gaps:
        return Result("PC-05", FAIL, "H", "; ".join(gaps), pc05_fix(ctx, strict_gap and not want_strict))
    return Result("PC-05", OK, "H", f"nhánh {branch}: {len(names)} check bắt buộc" + (", strict" if strict else ""))


# PC-08 — môi trường


def tmp_part(ctx: Ctx) -> Part:
    try:
        usage = shutil.disk_usage(ctx.tmp)
    except OSError as exc:
        return (UNK, f"không đo được {ctx.tmp} ({type(exc).__name__})", f"df -h {ctx.tmp}")
    free = usage.free / usage.total if usage.total else 0.0
    if free < TMP_MIN_FREE:
        return (
            FAIL,
            f"{ctx.tmp} còn {free:.0%} (< {TMP_MIN_FREE:.0%})",
            f"python3 {scripts_dir(ctx.base)}xt.py tmp-clean",
        )
    return (OK, f"{ctx.tmp} còn {free:.0%}", "")


def python_part(ctx: Ctx) -> Part:
    ver = ".".join(map(str, ctx.python))
    if ctx.python < PY_MIN:
        return (WARN, f"CPython {ver} < 3.13", "cài CPython ≥ 3.13")
    return (OK, f"CPython {ver}", "")


def sandbox_part(ctx: Ctx) -> Part:
    """Sandbox Claude bật trên Linux mà thiếu socat/bubblewrap → phiên chạy ngoài sandbox (LOOP-HARNESS-022)."""
    obj, _why = read_settings(ctx.base, SETTINGS[0])
    sandbox = obj.get("sandbox") if obj is not None else None
    if not (isinstance(sandbox, dict) and sandbox.get("enabled") is True and ctx.platform.startswith("linux")):
        return (OK, "không cần socat/bubblewrap", "")
    missing = [t for t in SANDBOX_TOOLS if ctx.which(t) is None]
    if missing:
        return (WARN, "sandbox bật mà thiếu " + ", ".join(missing), "sudo apt-get install socat bubblewrap")
    return (OK, "socat, bubblewrap có", "")


def pc08(ctx: Ctx) -> Result:
    return merge("PC-08", "A+H", [tmp_part(ctx), python_part(ctx), sandbox_part(ctx)])


# PC-06 — canary L4 (cùng luật với `deploy run`: một nhà là `xt_deploy.canary_config`)


def canary_names(config: Mapping[str, str]) -> list[str]:
    raw = config.get("canary_envs", "").strip()
    return [] if raw in (*xt_deploy._NULL_MARKERS, "[]") else raw.split()


def grant_part(ctx: Ctx, core: xt_deploy.Core, names: Sequence[str]) -> Part:
    """Mỗi env của `canary_envs` cần `- grant: deploy | env=<E>` ở Ủy quyền production của PLAN.md (LOOP-STOP-026)."""
    path = ctx.base / PLAN
    try:
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
    except (OSError, UnicodeDecodeError) as exc:
        return (UNK, f"{PLAN}: không đọc được ({type(exc).__name__})", f"mở {PLAN} xem mục Ủy quyền production")
    grants = core.parse_grants(text)
    missing = [env for env in names if core.grant_violations(grants, "deploy", {"env": env})]
    if missing:
        lines = "; ".join(f"`- grant: deploy | env={env}`" for env in missing)
        why = f"thiếu grant deploy cho {', '.join(missing)} ({GRANT_SOURCE})"
        return (FAIL, why, f"chủ thêm vào {PLAN} (LOOP-STOP-026): {lines}")
    return (OK, f"có grant deploy cho {', '.join(names)} ({GRANT_SOURCE})", "")


def pc06(ctx: Ctx) -> Result:
    if ctx.config is None or ctx.core is None:
        how = f"bên gọi (xt.py) truyền khoá xt.yaml; hoặc chạy `python3 {scripts_dir(ctx.base)}xt.py deploy status`"
        return Result("PC-06", UNK, "A", "chưa có cấu hình xt.yaml để kiểm canary", how)
    core = ctx.core
    config = {**ctx.config, "merge_autonomy": f"L{ctx.level}"}  # mức hiệu lực do bên gọi tính (chặt hơn với nhánh đích)
    names = canary_names(config)
    problems: dict[str, None] = {}
    for env in names or ["dev"]:
        try:
            xt_deploy.canary_config(core, env, config, {})
        except core.DeployError as exc:
            problems[str(exc)] = None
    fix = "sửa canary_* ở xt.yaml hoặc nâng merge_autonomy lên L4 (người merge), nêu lý do trong commit"
    parts: list[Part] = [(FAIL, msg, fix) for msg in problems]
    if not names:
        return merge("PC-06", "A", parts or [(OK, "không khai canary", "")])
    grant = grant_part(ctx, core, names)
    who = {(True, False): "A", (False, True): "H"}.get((bool(parts), grant[0] != OK), "A+H")
    return merge("PC-06", who, [*parts, grant])


# PC-07 — bộ phân loại Auto đã chặn (sổ `.autopilot/denials.jsonl` của hook PermissionDenied, chỉ siêu dữ liệu)


def stamp(row: Mapping[str, Any]) -> datetime.datetime | None:
    raw = row.get("at")
    try:
        at = datetime.datetime.fromisoformat(raw) if isinstance(raw, str) else None
    except ValueError:
        return None
    return at if at is not None and at.tzinfo is not None else None


def trailing_run(rows: Sequence[Mapping[str, Any]]) -> int:
    """Số dòng cuối liên tiếp cùng phiên với dòng cuối (chặn trên của chuỗi liên tiếp thật, xem `xt_denials`)."""
    session = rows[-1].get("session")
    n = 0
    for row in reversed(rows):
        if row.get("session") != session:
            break
        n += 1
    return n


def current_session(ctx: Ctx) -> str | None:
    """`session_id` của payload, cắt như sổ (`xt_denials.record`, 80 ký tự); vắng/rỗng → None (không trùng dòng nào)."""
    sid = ctx.payload.get("session_id")
    return sid[:80] if isinstance(sid, str) and sid else None


def pc07(ctx: Ctx) -> Result:
    path = ctx.base / ".autopilot" / xt_denials.FILE
    if path.exists() and (path.is_dir() or not os.access(path, os.R_OK)):  # `xt_denials.read` nuốt lỗi → kiểm trước
        how = f"chủ xem `/permissions` → Recently blocked; kiểm quyền đọc .autopilot/{xt_denials.FILE}"
        return Result("PC-07", UNK, "H", f".autopilot/{xt_denials.FILE}: không đọc được", how)
    since = ctx.clock() - DENIAL_WINDOW
    recent = [r for r in xt_denials.read(ctx.base) if (at := stamp(r)) is not None and at >= since]
    if not recent:
        return Result("PC-07", OK, "H", "không có lần bị chặn trong 24 giờ")
    groups: dict[str, int] = {}
    for row in recent:
        key = str(row.get("label") or row.get("kind") or "?")[:80]
        groups[key] = groups.get(key, 0) + 1
    top = ", ".join(f"{k} ×{v}" for k, v in sorted(groups.items(), key=lambda kv: (-kv[1], kv[0]))[:3])
    run = trailing_run(recent)
    reason = f"bộ phân loại Auto đã chặn {len(recent)} lần trong 24 giờ ({top}) — bị chặn là kết luận (LOOP-STOP-025)"
    if run < xt_denials.REMIND_SESSION:
        return Result("PC-07", WARN, "H", reason, DENIAL_FIX)
    if current_session(ctx) == recent[-1].get("session"):
        return Result("PC-07", FAIL, "H", f"{reason}; {run} lần liên tiếp cùng phiên, Auto sắp tạm dừng", DENIAL_FIX)
    note = f"{run} lần liên tiếp của phiên khác phiên hiện tại (hoặc không biết phiên hiện tại) — chỉ cảnh báo"
    return Result("PC-07", WARN, "H", f"{reason}; {note}", DENIAL_FIX)


# PC-09 — settings người dùng: chỉ tên khoá, không đọc ra hay in giá trị


def pc09(ctx: Ctx) -> Result:
    shown = "~/.claude/settings.json"
    path = ctx.user_settings
    if path is None:
        return Result("PC-09", UNK, "H", "không xác định được thư mục HOME", f"chủ mở {shown} xem khoá disableAutoMode")
    try:
        obj = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        how = f"chủ mở {shown} xem khoá disableAutoMode, autoMode.environment"
        return Result("PC-09", UNK, "H", f"{shown}: không đọc được ({type(exc).__name__})", how)
    if not isinstance(obj, dict):
        return Result("PC-09", UNK, "H", f"{shown}: không phải object JSON", f"chủ mở {shown} kiểm cú pháp")
    perms = obj.get("permissions")
    perms = perms if isinstance(perms, dict) else {}
    auto = obj.get("autoMode")
    has_env = isinstance(auto, dict) and "environment" in auto
    deny = "có" if "denyInsteadOfPrompting" in perms else "không có"
    info = f"permissions.denyInsteadOfPrompting: {deny}; autoMode.environment: {'có' if has_env else 'không có'}"
    if "disableAutoMode" in obj or "disableAutoMode" in perms:
        fix = f"chủ mở {shown} xem khoá disableAutoMode (RUNBOOK-AUTO-MODE); agent không sửa tệp này"
        return Result("PC-09", WARN, "H", f"{shown} có khoá disableAutoMode; {info}", fix)
    hint = "" if has_env else "thông tin: thêm autoMode.environment theo RUNBOOK-AUTO-MODE §3 (chủ tự dán)"
    return Result("PC-09", OK, "H", f"{shown} không có disableAutoMode; {info}", hint)


CHECKS: dict[str, Callable[[Ctx], Result]] = {
    "PC-01": pc01,
    "PC-02": pc02,
    "PC-03": pc03,
    "PC-04": pc04,
    "PC-05": pc05,
    "PC-06": pc06,
    "PC-07": pc07,
    "PC-08": pc08,
    "PC-09": pc09,
}


def run_all(ctx: Ctx) -> list[Result]:
    """Chạy mọi kiểm theo thứ tự ID; kiểm này đọc lỗi không chặn kiểm khác (S-902, S-907)."""
    return [check(ctx) for check in CHECKS.values()]


# --fix-plan — kế hoạch sửa gom theo người làm (SPEC §3.1, S-911). Chỉ in; không bao giờ có dòng `autoMode.allow` (D-754).

FORBIDDEN = "autoMode.allow"
# Đầu lời sửa là một trong số này → dòng lệnh chạy được (script chủ chạy: đường của repo khung và của dự án đích).
PROGRAMS = ("gh", "claude", "sudo", "df", "python3", SETUP, INSTALLED + SETUP)
AGENT_ONLY = ("python3",)  # lệnh agent tự chạy: không đưa vào khối Chủ chạy của kiểm `A+H`
AGENT_HEAD = "## Agent tự sửa (Edit/Write, nêu lý do trong commit)"
OWNER_HEAD = "## Chủ chạy (mỗi dòng một lệnh; dòng `#` là ghi chú hoặc việc làm tay)"


def one_line(text: str) -> str:
    return " ".join(text.split())


def commands(fix: str) -> tuple[list[str], list[str]]:
    """(lệnh, việc tay) từ lời sửa: mỗi phần (tách `; ` như `merge`) và mỗi đoạn trong `…` bắt đầu bằng chương trình
    ở `PROGRAMS` là một lệnh; phần không có lệnh nào là việc làm tay."""
    cmds: list[str] = []
    notes: list[str] = []
    for part in fix.split("; "):
        whole = [part.strip()] if is_command(part) else []
        found = whole or [c.strip() for c in part.split("`")[1::2] if is_command(c)]
        cmds.extend(found)
        if not found and part.strip():
            notes.append(one_line(part))
    return cmds, notes


def is_command(text: str) -> bool:
    return text.strip().split(" ", 1)[0] in PROGRAMS


def owner_lines(r: Result) -> list[str]:
    cmds, notes = commands(r.fix)
    if r.who != "H":
        cmds = [c for c in cmds if c.split(" ", 1)[0] not in AGENT_ONLY]
    return [f"# {r.id} {r.level}: {one_line(r.reason)}", *(f"# việc tay: {n}" for n in notes), *cmds]


def fix_plan(results: Sequence[Result]) -> str:
    """Kế hoạch sửa từ kết quả PC-xx (mọi mức khác OK): khối Agent (`A`, `A+H`) và khối Chủ (`H`, `A+H`)."""
    todo = [r for r in results if r.level != OK]
    agent = [f"- {r.id} {r.level}: {one_line(r.reason)} → {one_line(r.fix)}" for r in todo if "A" in r.who]
    owner = [ln for r in todo if "H" in r.who for ln in owner_lines(r)]
    agent = [ln for ln in agent if FORBIDDEN not in ln] or ["(không có)"]
    owner = [ln for ln in owner if FORBIDDEN not in ln] or ["(không có)"]
    head = "Kế hoạch sửa quyền (perm-check --fix-plan): chỉ in, không đổi gì."
    return "\n".join([head, "", AGENT_HEAD, *agent, "", OWNER_HEAD, *owner]) + "\n"


# Nối vào `xt.py perm-check`, `doctor` và SessionStart (T-5755, SPEC §3.1). Một nhà: mọi đường gọi qua `make_ctx`.
# Đường lùi: gỡ "xt_perm" khỏi vòng `doctor` của xt.py và khối perm của `session-start.sh`.

LOCAL = ("PC-01", "PC-02", "PC-06", "PC-07", "PC-08", "PC-09")  # không gọi mạng: hook SessionStart có hạn 20 giây
HOOK_MAX = 900  # ký tự khối perm của SessionStart (trong trần 9 800 của session-start.sh, AUD-HAR-461)
PAYLOAD_MAX = 1 << 16  # ký tự payload hook đọc tối đa
EXPLAIN: dict[str, tuple[str, str, str]] = {  # ID → (cách kiểm, nguồn, lệnh sửa); ai sửa ở `WHO`
    "PC-01": ("chế độ quyền phiên: auto/bypassPermissions/plan là OK", "payload.permission_mode của hook", "Shift+Tab"),
    "PC-02": (
        "settings dự án: allow Bash, deny bắt buộc, ask rỗng, hook guard, không khoá chế độ sai chỗ",
        ".claude/settings.json, .claude/settings.local.json",
        "Edit settings, nêu lý do trong commit",
    ),
    "PC-03": ("gh đăng nhập, scope repo+workflow, quyền push", "gh auth status; gh api repos/{o}/{r}", FIX_REFRESH),
    "PC-04": (f"merge_actor: steward cần secret {STEWARD_KEY}", "xt.yaml; gh secret list (cần admin)", "gh secret set"),
    "PC-05": (
        "check bắt buộc của nhánh chính khớp .github/rulesets/main.json; L3+ cần strict",
        "gh api repos/{o}/{r}/rules/branches/{b}",
        "xt-perm-setup.sh --apply (chủ, admin)",
    ),
    "PC-06": ("canary_* hợp lệ và có grant deploy", "xt.yaml, docs/autopilot/PLAN.md", "sửa xt.yaml; chủ thêm grant"),
    "PC-07": ("bộ phân loại Auto chặn trong 24 giờ", ".autopilot/denials.jsonl", "chủ xem /permissions"),
    "PC-08": ("/tmp ≥ 10 %, CPython ≥ 3.13, socat/bwrap khi bật sandbox", "đĩa, trình thông dịch, PATH", "tmp-clean"),
    "PC-09": ("tên khoá disableAutoMode, autoMode.environment", "~/.claude/settings.json (chỉ tên khoá)", "chủ tự sửa"),
}
WHO = {"PC-01": "H", "PC-02": "A", "PC-03": "H", "PC-04": "H", "PC-05": "H", "PC-06": "A+H"}
WHO |= {"PC-07": "H", "PC-08": "A+H", "PC-09": "H"}


ORIGIN = "refs/remotes/origin/"


def target_branch(core: Any, base: Path) -> str | None:
    """Nhánh đích từ `refs/remotes/origin/HEAD` (git cục bộ, không mạng; D-898); vắng → None (`_pr_policy_ref` thử
    `origin/main`). Chỉ để chẩn đoán: mức vẫn là min với cây làm việc; cổng merge tự đọc nhánh đích của PR."""
    r = core._git(base, "symbolic-ref", "-q", f"{ORIGIN}HEAD", env=core._go_git_env())
    ref = str(r.stdout).strip() if r.returncode == 0 else ""
    return ref.removeprefix(ORIGIN) or None if ref.startswith(ORIGIN) else None


def autonomy(core: Any, base: Path) -> tuple[int, str]:
    """(mức hiệu lực, lý do khi thấp hơn cây làm việc) — chặt hơn giữa cây làm việc và xt.yaml ở nhánh đích."""
    branch = target_branch(core, base)
    level, notes = core.merge_autonomy_level(base, core._pr_policy_ref(base, branch))
    where = f"origin/{branch}" if branch else "origin/main (không có refs/remotes/origin/HEAD)"
    return int(level), (f"nhánh đích {where}: " + "; ".join(map(str, notes)) if notes else "")


def make_ctx(core: Any, base: Path, level: int | None = None, payload: Mapping[str, Any] | None = None) -> Ctx:
    """Ctx do `xt.py` đọc (ADR-0171 quyết định 3): khoá xt.yaml, mức tự chủ chặt hơn giữa cây làm việc và nhánh đích
    (`level` từ `--level` thì dùng nguyên), `merge_actor` thô (giá trị lạ → PC-04 `UNK`)."""
    keys = core._xt_keys(base)
    level, note = autonomy(core, base) if level is None else (level, "")
    actor = keys.get(xt_merge_actor.KEY) or xt_merge_actor.DEFAULT
    return Ctx(base, level, actor, payload or {}, config=keys, core=core, level_note=note)


def run_some(ctx: Ctx, ids: Sequence[str]) -> list[Result]:
    return [CHECKS[i](ctx) for i in ids]


def line(r: Result) -> str:
    fix = f" → {one_line(r.fix)}" if r.fix else ""
    return f"{r.id} {r.level} [{r.who}]: {one_line(r.reason)}{fix}"


def doctor(runtime: Any, base: Path) -> list[Any]:
    """`doctor`: kiểm cục bộ trừ PC-01 (không có payload); chỉ dòng lệch, mức `warn` — không đổi exit của doctor."""
    results = run_some(make_ctx(runtime, base), [i for i in LOCAL if i != "PC-01"])
    return [runtime.Finding("perm", "warn", line(r)) for r in results if r.level != OK]


def read_payload(stream: Any) -> dict[str, Any]:
    """Payload JSON của hook; rỗng, hỏng hay không phải object → {} (PC-01 thành `UNK`)."""
    try:
        obj = json.loads(stream.read(PAYLOAD_MAX) or "{}")
    except (OSError, UnicodeDecodeError, ValueError):
        return {}
    return obj if isinstance(obj, dict) else {}


def hook_text(results: Sequence[Result], xt_cmd: str) -> str:
    """Khối SessionStart: chỉ dòng `WARN`/`FAIL`/`UNK`, ≤ `HOOK_MAX` ký tự; hết lệch → rỗng (không in gì)."""
    rows = [line(r) for r in results if r.level != OK]
    if not rows:
        return ""
    text = "\n".join(["===== Quyền (perm-check) =====", *rows, f"Kế hoạch sửa đủ: `{xt_cmd} perm-check --fix-plan`"])
    return text if len(text) <= HOOK_MAX else text[: HOOK_MAX - 1] + "…"


def hook(core: Any, base: Path, stream: Any) -> int:
    """SessionStart: payload ở stdin, chỉ kiểm cục bộ; luôn exit 0 (lỗi thì hook bỏ qua đầu ra — fail-open)."""
    ctx = make_ctx(core, base, payload=read_payload(stream))
    print(hook_text(run_some(ctx, LOCAL), core.xt_cmd(base)), end="")
    return 0


def explain(pc: str) -> int:
    if pc not in EXPLAIN:
        print(f"✗ ID lạ: {pc[:40]} (có {', '.join(EXPLAIN)})", file=sys.stderr)
        return 2
    what, source, fix = EXPLAIN[pc]
    print(f"{pc}: {what}\nnguồn: {source}\nai sửa: {WHO[pc]}\nlệnh sửa: {fix} (đủ theo dữ kiện: perm-check --fix-plan)")
    return 0


def config_errors(core: Any, keys: dict[str, str]) -> list[str]:
    """Khoá xt.yaml sai (exit 2): `merge_autonomy` ngoài L0–L4, `merge_actor` lạ."""
    notes = [str(n) for n in core._autonomy(keys)[1]]
    err = xt_merge_actor.error(keys)
    return notes + ([err] if err else [])


def report(ctx: Ctx, results: Sequence[Result]) -> None:
    note = f" — {one_line(ctx.level_note)}" if ctx.level_note else ""
    print(f"perm-check — L{ctx.level} ({ctx.base}){note}")
    for r in results:
        print(f"{'✓' if r.level == OK else '✗'} {line(r)}")
    counts = ", ".join(f"{sum(r.level == lv for r in results)} {lv}" for lv in (FAIL, UNK, WARN))
    print(f"{counts} — kế hoạch sửa: perm-check --fix-plan")


def command(core: Any, args: Any) -> int:
    """`xt.py perm-check`: 0 (mặc định luôn) · 1 có FAIL khi `--strict` · 2 cấu hình sai hoặc `--explain` ID lạ."""
    if args.explain is not None:
        return explain(args.explain)
    base = core.project_dir()
    if args.hook:
        return hook(core, base, sys.stdin)
    errors = config_errors(core, core._xt_keys(base))
    for e in errors:
        print(f"✗ {e}", file=sys.stderr)
    if errors:
        return 2
    ctx = make_ctx(core, base, int(args.level[1]) if args.level else None)
    results = run_all(ctx)
    if args.fix_plan:
        print(fix_plan(results), end="")
    elif args.json:
        doc = {"level": f"L{ctx.level}", "level_note": ctx.level_note, "results": [r.as_dict() for r in results]}
        print(json.dumps(doc, ensure_ascii=False))
    else:
        report(ctx, results)
    return 1 if args.strict and not args.fix_plan and any(r.level == FAIL for r in results) else 0
