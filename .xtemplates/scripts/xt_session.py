"""SESSION-CHECK: SC-01…SC-09, khối luật lõi, chống dừng sớm (SPEC-session-check, D-752, ADR-0172, T-5756…T-5759).
Chỉ `stop_nudge` (Stop hook, §2.5) ghi: bộ đếm lượt nhắc, qua `update_state` của `xt.py`; không ghi defer (D-898).

Mỗi kiểm là một hàm `scNN(ctx) -> Result` đăng ký ở `CHECKS`. Các kiểm không ghi gì, không gọi lệnh ngoài, không gọi
mạng. Payload hook, biến môi trường, tên repo/nhánh, khoá `xt.yaml`, settings, việc chờ của vòng và cảnh báo sandbox do
phần nối (`make_ctx`, dùng hàm của `xt.py` — một nhà) đọc rồi đưa vào. Payload không cho biết → `UNK` kèm cách làm cho
biết, không đoán. Hồ sơ mong đợi (`session-profile.json`) sai khoá hay sai kiểu → `ProfileError` (exit 2, không in khối).
"""

from __future__ import annotations

import datetime
import io
import json
import os
import re
import shutil
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import xt_tiers
from xt_review_ceiling import EFFORT_ORDER

OK, WARN, UNK, FAIL = "OK", "WARN", "UNK", "FAIL"
BUDGET = 1800  # ký tự tối đa của khối trạng thái (SPEC §2.1)
EFFORT_ENV = (
    "CLAUDE_EFFORT",
    "CLAUDE_CODE_EFFORT_LEVEL",
)  # thứ tự đọc khi payload không có effort (SPEC §5: chưa xác minh)
REMOTE_ENV = "CLAUDE_CODE_REMOTE"  # "true" ở phiên cloud (chưa xác minh)
PROFILE_KEYS = {"schema", "note", "main", "name_pattern", "settings", "xt_yaml", "core_rules", "accepted"}
MAIN_KEYS = {"recommended", "effort_max", "permission_modes"}
SETTINGS_KEYS = {"env", "forbid_keys", "forbid_env", "required_hooks"}
ACCEPTED_KEYS = {"id", "reason", "until"}
MAX_CORE_RULES = 8
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
SUFFIX_RE = re.compile(r"\[[^\]]*\]\Z")  # `claude-opus-5-5[1m]` → bỏ đuôi ngữ cảnh
OWNER_KEY = "merge_autonomy"  # SC-06: khoá chỉ chủ dự án đổi (người sửa `H`, D-898)
SETTINGS_FILES = (".claude/settings.json", ".claude/settings.local.json")  # SC-05, chỉ đọc
TMP_MIN_FREE = 0.10  # cùng ngưỡng PC-08 (ADR-0171): /tmp còn ≥ 10 % là hết "đầy"
_TMP_AT = r"(?:/tmp\b|tmpfs|(?:thư mục|đĩa) tạm)"  # chỉ thư mục tạm: "đĩa /home đầy" không kiểm được bằng /tmp
_FULL = r"(?:đầy|full|ENOSPC|no space left)"
TMP_RE = re.compile(rf"{_TMP_AT}[^.;\n]{{0,20}}{_FULL}|{_FULL}[^.;\n]{{0,40}}{_TMP_AT}", re.IGNORECASE)
TOOL_BIN = {"socat": "socat", "bwrap": "bwrap", "bubblewrap": "bwrap", "shellcheck": "shellcheck", "gh": "gh"}
CORE_BUDGET = 1200  # ký tự tối đa của khối luật lõi ở SessionStart (≤ 8 dòng luật, SPEC §2.3)
RELOAD_SOURCES = ("resume", "compact")  # SC-08: SessionStart phải nạp lại khối sau hai nguồn này
LOADER = "session-start.sh"  # hook SessionStart in khối luật lõi
# Tên công cụ phải đứng cuối câu hay trước dấu câu ("thiếu gh token…", "missing gh auth" là thiếu quyền, không thiếu
# công cụ); lý do nhắc quyền/đăng nhập thì không bao giờ coi là "thiếu công cụ" (việc cần người).
TOOL_RE = re.compile(
    r"(?:thiếu|missing|chưa cài|not installed)\W{0,3}(socat|bwrap|bubblewrap|shellcheck|gh)`?\s*(?:[.,;:!?)]|\Z|\n)",
    re.I,
)
AUTH_RE = re.compile(r"auth|token|quyền|permission|scope|login|đăng nhập|admin", re.I)
SC07_SHOW = 3  # SC-07 nêu tối đa 3 việc; còn lại ghi số (mỗi dòng ngắn, không đẩy khối khác ra khỏi ngân sách)


def tmp_free() -> float | None:
    """Tỉ lệ còn trống của thư mục tạm; không đọc được → None (SC-07 coi như điều kiện chưa kiểm được)."""
    try:
        usage = shutil.disk_usage(tempfile.gettempdir())
    except OSError:
        return None
    return usage.free / usage.total if usage.total else None


def today_utc() -> str:
    return datetime.datetime.now(datetime.UTC).date().isoformat()


class ProfileError(ValueError):
    """Hồ sơ sai: thông điệp nêu khoá (SC-S07)."""


@dataclass(frozen=True)
class Profile:
    recommended: tuple[str, ...]
    effort_max: str
    permission_modes: tuple[str, ...]
    name_pattern: str
    settings: Mapping[str, Any]
    xt_yaml: Mapping[str, str]
    core_rules: tuple[str, ...]
    accepted: tuple[Mapping[str, str], ...]


@dataclass(frozen=True)
class TierTable:
    """Tên bậc theo thứ tự của `model-tiers.json` và bảng tên model (ID, bí danh; chữ thường) → tên bậc."""

    names: tuple[str, ...]
    models: Mapping[str, str]
    aliases: tuple[str, ...]


@dataclass(frozen=True)
class Result:
    """Một dòng kết quả: `fix` là lệnh sửa (WARN/FAIL), cách làm cho biết (UNK) hoặc ghi chú (OK)."""

    id: str
    level: str
    who: str
    reason: str
    fix: str = ""

    def as_dict(self) -> dict[str, str]:
        return {"id": self.id, "level": self.level, "who": self.who, "reason": self.reason, "fix": self.fix}

    def line(self) -> str:
        tail = f" → {self.fix}" if self.fix else ""
        return f"{self.id} {self.level} [{self.who}] {self.reason}{tail}"


@dataclass
class Ctx:
    """Đầu vào của các kiểm; mọi trường do bên gọi đọc rồi đưa vào (test truyền giả)."""

    profile: Profile
    tiers: TierTable | None = None
    payload: Mapping[str, Any] = field(default_factory=dict)
    env: Mapping[str, str] = field(default_factory=dict)
    repo: str = ""
    branch: str = ""
    xt_yaml: Mapping[str, str] | None = None
    settings: Mapping[str, Mapping[str, Any]] | None = None  # SC-05: tệp → object; None = chưa đọc/không đọc được
    settings_error: str = ""
    waiting: Sequence[tuple[str, str]] | None = (
        None  # SC-07: (task, lý do); task "" = cờ chặn cả vòng; None = không đọc được
    )
    sandbox: Sequence[str] | None = None  # SC-09: cảnh báo sandbox của `doctor`; None = chưa đọc
    today: str = field(default_factory=today_utc)
    core_loaded: bool = False  # SC-08: lượt SessionStart này đã in khối luật lõi (chỉ `--hook` biết)
    pending_hooks: Sequence[str] = ()  # SC-08: bản mới của hook loader chưa gộp (`*.xtemplates-new`)
    xt: str = "python3 scripts/xt.py"
    free_tmp: Callable[[], float | None] = tmp_free
    which: Callable[[str], str | None] = shutil.which


# Hồ sơ và bảng bậc


def read_json(path: Path) -> Any:
    """JSON của tệp; không đọc/không phân tích được → `ProfileError` nêu tệp."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise ProfileError(f"{path.name}: không đọc được ({type(exc).__name__})") from exc


def tier_table(doc: Any) -> TierTable | None:
    """Bảng bậc từ nội dung `model-tiers.json` (dựng bằng `xt_tiers.build`); bảng hỏng → None (SC-01 báo `UNK`)."""
    if not isinstance(doc, dict):
        return None
    built = xt_tiers.build(doc)
    if not built.ok:
        return None
    names = tuple(str(n) for n in doc["tiers"])
    models: dict[str, str] = {}
    for family, rank in {**built.by_alias, **built.by_id}.items():
        models[family.lower()] = names[rank - 1]
        models[built.ids[family].lower()] = names[rank - 1]
    return TierTable(names, models, tuple(sorted(f.lower() for f in built.by_alias)))


def _str_list(obj: Any, key: str) -> tuple[str, ...]:
    if not isinstance(obj, list) or not all(isinstance(x, str) and x for x in obj):
        raise ProfileError(f"{key}: phải là danh sách chuỗi khác rỗng")
    return tuple(obj)


def _str_map(obj: Any, key: str) -> dict[str, str]:
    if not isinstance(obj, dict) or not all(isinstance(v, str) for v in obj.values()):
        raise ProfileError(f"{key}: phải là object chuỗi → chuỗi")
    return {str(k): v for k, v in obj.items()}


def _object(obj: Any, key: str, keys: set[str], optional: frozenset[str] = frozenset()) -> dict[str, Any]:
    """Object có đúng các khoá `keys` (trừ `optional` được vắng); khoá lạ hay thiếu → `ProfileError` nêu khoá."""
    if not isinstance(obj, dict):
        raise ProfileError(f"{key}: phải là object")
    extra = sorted(set(obj) - keys)
    if extra:
        raise ProfileError(f"{key}: khoá lạ {', '.join(extra)}")
    missing = sorted(keys - optional - set(obj))
    if missing:
        raise ProfileError(f"{key}: thiếu khoá {', '.join(missing)}")
    return obj


def _is_date(text: str) -> bool:
    """Ngày lịch thật dạng `YYYY-MM-DD` (regex chặn dạng rút gọn `YYYYMMDD` mà `fromisoformat` vẫn nhận)."""
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return DATE_RE.fullmatch(text) is not None


def _accepted(obj: Any) -> tuple[Mapping[str, str], ...]:
    if not isinstance(obj, list):
        raise ProfileError("accepted: phải là danh sách")
    out = []
    for i, item in enumerate(obj):
        entry = _str_map(_object(item, f"accepted[{i}]", ACCEPTED_KEYS, frozenset({"reason"})), f"accepted[{i}]")
        if not _is_date(entry["until"]):
            raise ProfileError(f"accepted[{i}].until: phải là ngày thật dạng YYYY-MM-DD")
        out.append(entry)
    return tuple(out)


def _pattern(obj: Any) -> str:
    """`name_pattern` chỉ dùng `{repo}` và `{branch}`; mẫu khác (khoá lạ, ngoặc lẻ) → `ProfileError`."""
    if not isinstance(obj, str) or not obj:
        raise ProfileError("name_pattern: phải là chuỗi khác rỗng")
    try:
        obj.format(repo="r", branch="b")
    except (KeyError, IndexError, ValueError) as exc:
        raise ProfileError(f"name_pattern: chỉ dùng {{repo}} và {{branch}} ({type(exc).__name__})") from exc
    return obj


def _main(obj: Any, tiers: TierTable | None) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
    main = _object(obj, "main", MAIN_KEYS)
    recommended = _str_list(main["recommended"], "main.recommended")
    unknown = [t for t in recommended if tiers is not None and t not in tiers.names]
    if unknown:
        raise ProfileError(f"main.recommended: bậc không có trong model-tiers.json: {', '.join(unknown)}")
    effort_max = main["effort_max"]
    if effort_max not in EFFORT_ORDER:
        raise ProfileError(f"main.effort_max: phải là một trong {', '.join(EFFORT_ORDER)}")
    return recommended, str(effort_max), _str_list(main["permission_modes"], "main.permission_modes")


def _settings(obj: Any) -> dict[str, Any]:
    settings = _object(obj, "settings", SETTINGS_KEYS, frozenset({"forbid_env"}))
    _str_map(settings["env"], "settings.env")
    for key in ("forbid_keys", "forbid_env", "required_hooks"):
        if key in settings:
            _str_list(settings[key], f"settings.{key}")
    return settings


def _core_rules(obj: Any) -> tuple[str, ...]:
    rules = _str_list(obj, "core_rules")
    if len(rules) > MAX_CORE_RULES:
        raise ProfileError(f"core_rules: tối đa {MAX_CORE_RULES} dòng")
    return rules


def parse_profile(doc: Any, tiers: TierTable | None) -> Profile:
    """Hồ sơ schema 1 (SPEC §2.6): khoá lạ, thiếu khoá, kiểu sai hay bậc lạ → `ProfileError` nêu khoá (không đoán).
    Bảng bậc vắng (`tiers` None) thì không kiểm được tên bậc; SC-01 sẽ báo `UNK`."""
    top = _object(doc, "hồ sơ", PROFILE_KEYS, frozenset({"note"}))
    if top["schema"] != 1:
        raise ProfileError("schema: chỉ nhận 1")
    recommended, effort_max, modes = _main(top["main"], tiers)
    return Profile(
        recommended=recommended,
        effort_max=effort_max,
        permission_modes=modes,
        name_pattern=_pattern(top["name_pattern"]),
        settings=_settings(top["settings"]),
        xt_yaml=_str_map(top["xt_yaml"], "xt_yaml"),
        core_rules=_core_rules(top["core_rules"]),
        accepted=_accepted(top["accepted"]),
    )


# SC-01 — model phiên chính (chỉ thông tin, không bao giờ WARN/FAIL)


def model_name(payload: Mapping[str, Any]) -> str:
    """`model` của payload: chuỗi, hoặc object có `id`/`display_name`; vắng → ""."""
    raw = payload.get("model")
    if isinstance(raw, dict):
        raw = raw.get("id") or raw.get("display_name")
    return raw.strip() if isinstance(raw, str) else ""


def tier_of(name: str, table: TierTable) -> str | None:
    """Bậc của model: khớp ID/bí danh nguyên văn, ID có đuôi ngày, hoặc bí danh đứng thành từ (`Opus 5.5`)."""
    key = SUFFIX_RE.sub("", name.lower()).rpartition("/")[2]
    if key in table.models:
        return table.models[key]
    for model, tier in table.models.items():
        if model not in table.aliases and key.startswith(model + "-"):
            return tier
    for alias in table.aliases:
        if re.search(rf"\b{re.escape(alias)}\b", key):
            return table.models[alias]
    return None


def sc01(ctx: Ctx) -> Result:
    name = model_name(ctx.payload)
    if not name:
        return Result("SC-01", UNK, "H", "payload không có model", "chạy `/status` để xem model")
    if ctx.tiers is None:
        return Result("SC-01", UNK, "H", f"model {name[:60]}; không đọc được model-tiers.json", "cập nhật khung")
    tier = tier_of(name, ctx.tiers)
    want = ", ".join(ctx.profile.recommended)
    if tier is None:
        return Result("SC-01", OK, "H", f"model {name[:60]} không có trong model-tiers.json", f"khuyến nghị {want}")
    if tier in ctx.profile.recommended:
        return Result("SC-01", OK, "H", f"model {name[:60]} (bậc {tier}, đúng khuyến nghị)")
    return Result(
        "SC-01", OK, "H", f"model {name[:60]} (bậc {tier}, người dùng chọn)", f"khuyến nghị {want} (`/model`, tuỳ ý)"
    )


# SC-02 — effort


def effort_of(ctx: Ctx) -> str:
    raw = ctx.payload.get("effort")
    level = raw.get("level") if isinstance(raw, dict) else raw
    if isinstance(level, str) and level.strip():
        return level.strip().lower()
    return next((ctx.env[k].strip().lower() for k in EFFORT_ENV if ctx.env.get(k, "").strip()), "")


def sc02(ctx: Ctx) -> Result:
    level = effort_of(ctx)
    cap = ctx.profile.effort_max
    if not level:
        return Result("SC-02", UNK, "H", "payload và môi trường không có effort", "chạy `/effort` để xem mức")
    if level not in EFFORT_ORDER:
        return Result(
            "SC-02", UNK, "H", f"effort lạ {level[:20]}", f"đặt `/effort` một trong {', '.join(EFFORT_ORDER)}"
        )
    if EFFORT_ORDER.index(level) > EFFORT_ORDER.index(cap):
        return Result("SC-02", WARN, "H", f"effort {level} vượt {cap} (chỉ tốn chi phí)", f"`/effort {cap}`")
    return Result("SC-02", OK, "H", f"effort {level}")


# SC-03 — chế độ quyền


def sc03(ctx: Ctx) -> Result:
    mode = ctx.payload.get("permission_mode")
    if not isinstance(mode, str) or not mode:
        return Result(
            "SC-03", UNK, "H", "payload không có permission_mode", "xem chế độ ở dòng trạng thái của Claude Code"
        )
    allowed = ctx.profile.permission_modes
    if mode in allowed:
        return Result("SC-03", OK, "H", f"chế độ {mode}")
    fix = "chọn Auto: Shift+Tab hoặc `claude --permission-mode auto`; phiên cloud: bộ chọn chế độ quyền"
    return Result("SC-03", WARN, "H", f"chế độ {mode[:40]} ngoài {', '.join(allowed)}", fix)


# SC-04 — tên phiên (LOOP-HARNESS-028)


def sc04(ctx: Ctx) -> Result:
    if not ctx.repo or not ctx.branch:
        return Result(
            "SC-04", UNK, "H", "không biết tên repo hoặc nhánh", "chạy trong cây git có nhánh (không detached)"
        )
    if "session_title" not in ctx.payload:
        return Result("SC-04", UNK, "H", "payload không có session_title", "xem tên phiên ở đầu cửa sổ Claude Code")
    want = ctx.profile.name_pattern.format(repo=ctx.repo, branch=ctx.branch)
    title = ctx.payload.get("session_title")
    if isinstance(title, str) and title.strip() == want:
        return Result("SC-04", OK, "A" if remote(ctx) else "H", f"tên phiên {want}")
    shown = title.strip()[:60] if isinstance(title, str) and title.strip() else "(trống)"
    if remote(ctx):
        return Result("SC-04", WARN, "A", f"tên phiên {shown} khác {want}", f'tool set_session_title "{want}"')
    return Result("SC-04", WARN, "H", f"tên phiên {shown} khác {want}", f"`/rename {want}`")


def remote(ctx: Ctx) -> bool:
    return ctx.env.get(REMOTE_ENV, "").strip().lower() == "true"


# SC-06 — xt.yaml


def sc06(ctx: Ctx) -> Result:
    if ctx.xt_yaml is None:
        return Result("SC-06", UNK, "A", "chưa đọc được xt.yaml", "chạy ở gốc repo có xt.yaml")
    diffs = [
        f"{k}: {ctx.xt_yaml.get(k, '(vắng)')[:40]} ≠ {v}"
        for k, v in ctx.profile.xt_yaml.items()
        if ctx.xt_yaml.get(k) != v
    ]
    if not diffs:
        return Result("SC-06", OK, "A", f"xt.yaml khớp hồ sơ ({len(ctx.profile.xt_yaml)} khoá)")
    if OWNER_KEY in ctx.profile.xt_yaml and ctx.xt_yaml.get(OWNER_KEY) != ctx.profile.xt_yaml[OWNER_KEY]:
        # mức tự chủ là lựa chọn của chủ (stop-points-and-escalation.md, bảng mức): người sửa `H`, agent không tự đổi
        fix = f"chủ dự án chọn {OWNER_KEY} ở xt.yaml (L4 cần phê duyệt quản trị)"
        other = "; khoá khác: Edit xt.yaml theo hồ sơ" if len(diffs) > 1 else ""
        return Result("SC-06", WARN, "H", "; ".join(diffs), fix + other)
    return Result("SC-06", WARN, "A", "; ".join(diffs), "Edit xt.yaml theo hồ sơ")


# SC-05 — settings dự án


def _file_gaps(rel: str, obj: Mapping[str, Any], spec: Mapping[str, Any]) -> list[str]:
    """Khoá cấm (ở gốc hay `permissions`) và biến `env` cấm của một tệp settings."""
    perms = obj.get("permissions")
    perms = perms if isinstance(perms, dict) else {}
    env = obj.get("env")
    env = env if isinstance(env, dict) else {}
    gaps = [f"{rel}: có {k}" for k in spec.get("forbid_keys", ()) if k in obj or k in perms]
    return gaps + [f"{rel}: env có {k}" for k in spec.get("forbid_env", ()) if k in env]


def settings_gaps(objs: Mapping[str, Mapping[str, Any]], spec: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    """(lệch `FAIL`, lệch `WARN`): thiếu hook bắt buộc là `FAIL` (SPEC §2.4) — sự kiện có danh sách mục khác rỗng mới tính
    là có, `disableAllHooks: true` ở tệp nào cũng coi như không hook nào; `env` mong đợi (tệp sau đè tệp trước), khoá và
    biến cấm là `WARN`."""
    env: dict[str, Any] = {}
    hooks: set[str] = set()
    warn: list[str] = []
    for rel, obj in objs.items():
        env.update(e if isinstance(e := obj.get("env"), dict) else {})
        h = obj.get("hooks")
        hooks |= {k for k, v in h.items() if isinstance(v, list) and v} if isinstance(h, dict) else set()
        warn += _file_gaps(rel, obj, spec)
    if any(obj.get("disableAllHooks") is True for obj in objs.values()):
        hooks = set()
    for key, want in spec["env"].items():
        if str(env.get(key)) != want:
            warn.append(f"env {key} = {str(env.get(key, '(vắng)'))[:20]} ≠ {want}")
    return [f"thiếu hook {h}" for h in spec["required_hooks"] if h not in hooks], warn


def sc05(ctx: Ctx) -> Result:
    if ctx.settings is None:
        return Result(
            "SC-05", UNK, "A", ctx.settings_error or "chưa đọc settings", "đọc .claude/settings.json bằng Read"
        )
    if not ctx.settings:
        return Result("SC-05", UNK, "A", "không thấy .claude/settings*.json", "cài harness của khung (install.py)")
    fail, warn = settings_gaps(ctx.settings, ctx.profile.settings)
    fix = "Edit .claude/settings.json theo mẫu docs/ops/SESSION-SETUP.md §3, nêu lý do trong commit"
    if fail or warn:
        return Result("SC-05", FAIL if fail else WARN, "A", "; ".join(fail + warn)[:300], fix)
    return Result("SC-05", OK, "A", f"settings khớp hồ sơ ({', '.join(ctx.settings)})")


# SC-07 — trạng thái autopilot lỗi thời (việc chờ vì điều kiện máy kiểm được, nay đã hết)


def condition_over(reason: str, ctx: Ctx) -> str:
    """Mô tả điều kiện đã hết khi lý do chờ kiểm máy được và nay sai; còn lại "" (không đoán)."""
    if TMP_RE.search(reason):
        free = ctx.free_tmp()
        return f"thư mục tạm nay còn {free:.0%}" if free is not None and free >= TMP_MIN_FREE else ""
    tool = None if AUTH_RE.search(reason) else TOOL_RE.search(reason)
    if tool and ctx.which(TOOL_BIN[tool.group(1).lower()]):
        return f"{tool.group(1)} nay đã có"
    return ""


def reopen_cmd(xt: str, task: str, why: str) -> str:
    if task:
        return f'`{xt} loop resolve --task {task[:40]} --reason "{why}"`'
    return f'`{xt} loop unblock --reason "{why}"`'


def sc07(ctx: Ctx) -> Result:
    """Người sửa `H` (D-896): gỡ việc chờ hay cờ chặn của chính agent là tự nới giám sát; agent chỉ báo kèm lệnh."""
    if ctx.waiting is None:
        return Result("SC-07", UNK, "H", "không đọc được .autopilot/state.json", f"`{ctx.xt} loop status`")
    stale = [(task, why) for task, reason in ctx.waiting if (why := condition_over(reason, ctx))]
    if not stale:
        return Result("SC-07", OK, "H", f"{len(ctx.waiting)} việc chờ, không việc nào lỗi thời")
    head, more = stale[:SC07_SHOW], len(stale) - SC07_SHOW
    shown = "; ".join(f"{task[:40] or 'cả vòng'}: {why}" for task, why in head) + (
        f"; +{more} việc" if more > 0 else ""
    )
    fix = " · ".join(reopen_cmd(ctx.xt[:80], *s) for s in head) + (
        f" · `{ctx.xt[:80]} loop status`" if more > 0 else ""
    )
    return Result("SC-07", WARN, "H", f"chờ vì điều kiện đã hết — {shown}", fix)


# SC-09 — sandbox (cảnh báo của `doctor`; chấp nhận có hạn qua `accepted[]` của hồ sơ)

ACCEPT_MAX_DAYS = 90  # hạn chấp nhận xa hơn 90 ngày kể từ hôm nay không tính (cùng nhịp xét lại LOOP-DESIGN-014, D-898)


def _days(today: str, until: str) -> int:
    """Số ngày từ `today` tới `until` (hai ngày đã kiểm dạng; `today` hỏng → 0, không chặn kiểm)."""
    try:
        return (datetime.date.fromisoformat(until) - datetime.date.fromisoformat(today)).days
    except ValueError:
        return 0


def sc09(ctx: Ctx) -> Result:
    if ctx.sandbox is None:
        return Result("SC-09", UNK, "H", "chưa đọc cảnh báo sandbox của doctor", f"`{ctx.xt} doctor`")
    if not ctx.sandbox:
        return Result("SC-09", OK, "H", "doctor không cảnh báo sandbox")
    until = max((a["until"] for a in ctx.profile.accepted if a["id"] == "SC-09"), default="")
    far = _days(ctx.today, until) > ACCEPT_MAX_DAYS if until else False
    if until >= ctx.today and not far:
        return Result("SC-09", OK, "H", f"cảnh báo sandbox đã chấp nhận đến {until}")
    fix = "chủ bật sandbox (docs/ops/SESSION-SETUP.md §5) hoặc gia hạn accepted[] của hồ sơ kèm D-NNN"
    head = f"chấp nhận hết hạn {until}: " if until else ""
    head = f"hạn chấp nhận {until} quá {ACCEPT_MAX_DAYS} ngày, không tính: " if far else head
    return Result("SC-09", WARN, "H", (head + ctx.sandbox[0].split(" — ")[0])[:200], fix)


# SC-08 — luật lõi còn nhớ: SessionStart nạp lại khối luật lõi (§2.3) sau `resume`/`compact`


def _covers(matcher: Any, source: str) -> bool:
    """Matcher của SessionStart phủ `source`: vắng, rỗng hay `*` phủ mọi nguồn; còn lại khớp trọn như regex."""
    if matcher in (None, "", "*"):
        return True
    try:
        return isinstance(matcher, str) and re.fullmatch(matcher, source) is not None
    except re.error:
        return False


def _calls_loader(entry: Any) -> bool:
    cmds = entry.get("hooks") if isinstance(entry, dict) else None
    return isinstance(cmds, list) and any(isinstance(h, dict) and LOADER in str(h.get("command")) for h in cmds)


def loader_matchers(objs: Mapping[str, Mapping[str, Any]]) -> list[Any]:
    """Matcher của mọi mục SessionStart có lệnh gọi `session-start.sh` (mục khác không in khối luật lõi)."""
    out = []
    for obj in objs.values():
        hooks = obj.get("hooks")
        entries = hooks.get("SessionStart") if isinstance(hooks, dict) else None
        out += [e.get("matcher") for e in (entries if isinstance(entries, list) else ()) if _calls_loader(e)]
    return out


def sc08(ctx: Ctx) -> Result:
    if not ctx.profile.core_rules:
        fix = "thêm core_rules vào .claude/session-profile.json theo mẫu của khung (SPEC §2.3)"
        return Result("SC-08", WARN, "A", "hồ sơ không có core_rules: không có khối luật lõi để nạp", fix)
    if not ctx.settings:
        why = ctx.settings_error or "không thấy .claude/settings*.json"
        return Result("SC-08", UNK, "A", why, "đọc .claude/settings.json bằng Read")
    matchers = loader_matchers(ctx.settings)
    gaps = [s for s in RELOAD_SOURCES if not any(_covers(m, s) for m in matchers)]
    if gaps:
        why = f"SessionStart không gọi {LOADER} khi {', '.join(gaps)}: khối luật lõi không được nạp lại"
        fix = f"Edit .claude/settings.json: SessionStart gọi {LOADER} không matcher (mọi nguồn), nêu lý do trong commit"
        return Result("SC-08", WARN, "A", why, fix)
    if ctx.pending_hooks:
        why = f"hook {LOADER} đang chạy là bản cũ: còn {', '.join(ctx.pending_hooks)} chưa gộp, khối luật lõi có thể chưa nạp"
        fix = f"người gộp .claude/hooks/{LOADER}.xtemplates-new vào {LOADER} (giữ bản vá riêng) rồi xoá tệp .xtemplates-new"
        return Result("SC-08", WARN, "H", why, fix)
    source = ctx.payload.get("source")
    if ctx.core_loaded and source in RELOAD_SOURCES:
        return Result("SC-08", OK, "A", f"khối luật lõi đã nạp lại sau {source}")
    return Result("SC-08", OK, "A", f"SessionStart nạp lại khối luật lõi sau {', '.join(RELOAD_SOURCES)}")


CHECKS: dict[str, Callable[[Ctx], Result]] = {
    "SC-01": sc01,
    "SC-02": sc02,
    "SC-03": sc03,
    "SC-04": sc04,
    "SC-05": sc05,
    "SC-06": sc06,
    "SC-07": sc07,
    "SC-08": sc08,
    "SC-09": sc09,
}

EXPLAIN: dict[str, str] = {
    "SC-01": "Đọc payload.model, tra bậc ở model-tiers.json. Chỉ thông tin: không WARN/FAIL. Ai sửa: người (`/model`, tuỳ ý).",
    "SC-02": "Đọc payload.effort.level hoặc $CLAUDE_EFFORT; vượt main.effort_max → WARN. Ai sửa: người (`/effort`).",
    "SC-03": "Đọc payload.permission_mode; ngoài main.permission_modes → WARN. Ai sửa: người (Shift+Tab, bộ chọn).",
    "SC-04": "So payload.session_title với name_pattern (LOOP-HARNESS-028). Ai sửa: agent ở cloud, người ở CLI (`/rename`).",
    "SC-05": "Đọc .claude/settings*.json: env, khoá/biến cấm → WARN; thiếu hook bắt buộc → FAIL. Ai sửa: agent (Edit).",
    "SC-06": "So khoá xt.yaml với xt_yaml của hồ sơ. Ai sửa: agent (Edit); riêng merge_autonomy là người (lựa chọn của chủ).",
    "SC-07": "Việc chờ (deferred, cờ chặn) vì /tmp đầy hay thiếu công cụ mà nay hết → WARN. Ai sửa: người (loop resolve/unblock).",
    "SC-08": "Hồ sơ có core_rules và SessionStart gọi session-start.sh khi resume, compact; thiếu → WARN. Ai sửa: agent (Edit).",
    "SC-09": "Cảnh báo sandbox của doctor: accepted[] còn hạn → OK kèm hạn; hết hạn hay chưa chấp nhận → WARN. Ai sửa: người.",
}


def run_all(ctx: Ctx) -> list[Result]:
    """Chạy mọi kiểm theo thứ tự ID; kiểm này đọc lỗi không chặn kiểm khác."""
    return [check(ctx) for check in CHECKS.values()]


def render(results: Sequence[Result], budget: int = BUDGET) -> str:
    """Khối trạng thái ≤ `budget` ký tự: vượt thì bỏ dần dòng `OK` từ cuối, giữ mọi dòng khác (SPEC §2.1)."""
    head = "===== Session check ====="
    lines = [r.line() for r in results]
    keep = [True] * len(results)
    for i in reversed(range(len(results))):
        if len("\n".join([head, *(ln for ln, k in zip(lines, keep, strict=True) if k)])) <= budget:
            break
        keep[i] = results[i].level != OK
    return "\n".join([head, *(ln for ln, k in zip(lines, keep, strict=True) if k)])


def exit_code(results: Sequence[Result], strict: bool) -> int:
    """0 kể cả khi lệch; 1 khi `strict` và có `FAIL` (SPEC §2.1). Hồ sơ sai (exit 2) do bên gọi bắt `ProfileError`."""
    return 1 if strict and any(r.level == FAIL for r in results) else 0


# Nối vào `xt.py session-check`, `doctor` và SessionStart (T-5757, SPEC §2.1). Một nhà: mọi đường gọi qua `make_ctx`;
# mọi dữ kiện đọc bằng hàm của `xt.py` (`core`). Đường lùi: gỡ "xt_session" khỏi `doctor` và khối session của hook.

PROFILE_OWN = ".claude/session-profile.json"  # hồ sơ riêng của dự án (copy từ mẫu rồi chỉnh); vắng → mẫu của khung
PROFILE_TEMPLATE = ("framework", "templates", "harness", "session-profile.json")
DOCTOR_IDS = ("SC-05", "SC-06", "SC-07")  # không cần payload; SC-09 là chính cảnh báo sandbox doctor đã in
PAYLOAD_MAX = 1 << 16
SEVERITY = {FAIL: 0, WARN: 1, UNK: 2}


def profile_path(core: Any, base: Path) -> Path:
    """Hồ sơ riêng của dự án, vắng thì mẫu cạnh thư mục script của `xt.py` đang chạy (`core.SCRIPT_DIR`, không dùng
    `__file__` của mô-đun: bản đã nạp có thể là của bộ cài khác trong cùng tiến trình)."""
    own = base / PROFILE_OWN
    return own if own.is_file() else Path(core.SCRIPT_DIR).parent.joinpath(*PROFILE_TEMPLATE)


def load_profile(core: Any, base: Path) -> tuple[Profile, TierTable | None]:
    """Hồ sơ đã kiểm và bảng bậc của khung (bảng không đọc được → None, SC-01 `UNK`)."""
    try:
        doc = json.loads(xt_tiers.table_path(Path(core.SCRIPT_DIR)).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        doc = None
    tiers = tier_table(doc)
    return parse_profile(read_json(profile_path(core, base)), tiers), tiers


def read_settings(base: Path) -> tuple[dict[str, dict[str, Any]] | None, str]:
    """Các tệp settings dự án có mặt; một tệp không đọc/không phân tích được → (None, lý do)."""
    objs: dict[str, dict[str, Any]] = {}
    for rel in SETTINGS_FILES:
        path = base / rel
        if not path.is_file():
            continue
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            return None, f"{rel}: không đọc được ({type(exc).__name__})"
        if not isinstance(obj, dict):
            return None, f"{rel}: không phải object JSON"
        objs[rel] = obj
    return objs, ""


def waiting_of(st: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Việc chờ người của state (`loop defer`) và cờ chặn cả vòng (`loop block`), kèm lý do."""
    deferred = st.get("deferred")
    rows = [
        (str(task), str(item.get("reason") or "") if isinstance(item, dict) else "")
        for task, item in (deferred.items() if isinstance(deferred, dict) else ())
    ]
    return rows + ([("", str(st.get("blocked_reason") or ""))] if st.get("blocked") else [])


def read_waiting(core: Any, base: Path) -> list[tuple[str, str]] | None:
    """Như `loop status` (cùng `read_state`): chưa có vòng → []; tệp có mà không đọc được → None (SC-07 `UNK`)."""
    st = core.read_state(base)
    if st is None:
        return None if (core.state_dir(base) / "state.json").exists() else []
    return waiting_of(st)


def git_names(core: Any, base: Path) -> tuple[str, str]:
    """(repo, nhánh) như dòng tên phiên của `session-start.sh`: đuôi URL `origin` bỏ `.git`, vắng thì tên thư mục."""
    branch = core._git(base, "branch", "--show-current").stdout.strip()
    url = core._git(base, "remote", "get-url", "origin").stdout.strip()
    repo = re.split(r"[/:]", re.sub(r"\.git$", "", url.rstrip("/")))[-1] if url else base.name
    return repo, branch


def make_ctx(
    core: Any, base: Path, payload: Mapping[str, Any] | None = None, env: Mapping[str, str] | None = None
) -> Ctx:
    """Ctx đủ dữ kiện cho mọi kiểm; hồ sơ sai → `ProfileError`."""
    profile, tiers = load_profile(core, base)
    settings, settings_error = read_settings(base)
    repo, branch = git_names(core, base)
    return Ctx(
        profile=profile,
        tiers=tiers,
        payload=payload or {},
        env=dict(os.environ) if env is None else env,
        repo=repo,
        branch=branch,
        xt_yaml=core._xt_keys(base) if (base / "xt.yaml").is_file() else None,
        settings=settings,
        settings_error=settings_error,
        waiting=read_waiting(core, base),
        sandbox=[str(f.msg) for f in core._doctor_sandbox(base)],
        pending_hooks=[p.name for p in (base / ".claude" / "hooks").glob(f"{LOADER}.xtemplates-new")],
        xt=core.xt_cmd(base),
    )


def doctor(runtime: Any, base: Path) -> list[Any]:
    """`doctor`: SC-05, SC-06, SC-07 (không cần payload); chỉ dòng lệch, mức `warn` — không đổi exit của doctor (D-895).
    Bộ cài thiếu cả hồ sơ riêng lẫn mẫu → bỏ qua (cài dở không làm doctor báo sai, như AUD-HAR-736)."""
    if not profile_path(runtime, base).is_file():
        return []
    try:
        ctx = make_ctx(runtime, base, env={})
    except ProfileError as exc:
        return [runtime.Finding("session", "warn", f"session-profile.json sai: {exc}")]
    results = [CHECKS[i](ctx) for i in DOCTOR_IDS]
    return [runtime.Finding("session", "warn", r.line()) for r in results if r.level != OK]


def read_payload(stream: Any) -> dict[str, Any]:
    """Payload JSON của hook; rỗng, hỏng hay không phải object → {} (các kiểm theo payload thành `UNK`)."""
    try:
        obj = json.loads(stream.read(PAYLOAD_MAX) or "{}")
    except (OSError, UnicodeDecodeError, ValueError):
        return {}
    return obj if isinstance(obj, dict) else {}


def hook_text(results: Sequence[Result], xt: str) -> str:
    """Khối SessionStart: chỉ dòng lệch (`FAIL`, `WARN` rồi `UNK`), ≤ `BUDGET` ký tự theo dòng nguyên; không lệch → ""."""
    rows = [r.line() for r in sorted((r for r in results if r.level != OK), key=lambda r: SEVERITY[r.level])]
    return _fit(f"===== Session check (`{xt} session-check`) =====", rows, BUDGET)


def _fit(head: str, rows: Sequence[str], budget: int) -> str:
    """Tiêu đề và các dòng nguyên vẹn theo thứ tự, ≤ `budget` ký tự; dòng không vừa thì bỏ riêng nó, xét tiếp dòng sau
    (một dòng quá dài không làm mất cả khối); không vừa dòng nào → ""."""
    keep = [head]
    for row in rows:
        if len("\n".join([*keep, row])) > budget:
            continue
        keep.append(row)
    return "\n".join(keep) if len(keep) > 1 else ""


def core_block(ctx: Ctx) -> str:
    """Khối luật lõi (SPEC §2.3): dòng khẳng định `core_rules` của hồ sơ (nhà duy nhất, không chép luật) và mức tự chủ
    đọc ở `xt.yaml`; ≤ `CORE_BUDGET` ký tự theo dòng nguyên. Hồ sơ không có dòng nào → ""."""
    level = (ctx.xt_yaml or {}).get("merge_autonomy") or "chưa đọc được"
    head = f"===== Luật lõi (merge_autonomy {level[:20]} ở xt.yaml; nguồn session-profile.json) ====="
    return _fit(head, [f"- {rule}" for rule in ctx.profile.core_rules], CORE_BUDGET)


# Chống dừng sớm (SPEC §2.5, T-5759, D-898): nhánh thêm của Stop hook, gọi từ `xt.py loop hook-stop` khi nhánh autopilot
# không quyết (vòng không bật). Vòng đang bật giữ nguyên luật cũ (`loop wait`, trần vòng; không xét `stop_hook_active`,
# D-677). Hook không bao giờ ghi `deferred` (D-898): hết trần thì chỉ ngừng nhắc.

STOP_CAP = 3  # số lượt nhắc liên tiếp tối đa không có `loop record` mới xen giữa (mỗi chuỗi Stop chặn một lần)
NUDGE_KEY = "stop_nudge"  # bộ đếm trong state, ghi qua `update_state` của `xt.py loop`, không ghi tay
STOP_OK = ("blocked", "budget", "done-pending-human", "stopped")  # vòng kết thúc thế này → cho dừng
QUIET = (
    f"đã nhắc {STOP_CAP} lượt liên tiếp không có loop record; ngừng nhắc tới khi có loop record mới, không defer"
    " (SPEC-session-check §2.5, D-898)"
)


def ready_tasks(core: Any, base: Path, st: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Task tự làm được như verdict của vòng: `[ ]`, sau đã đóng, không `loop defer`, không bị giữ chờ duyệt thiết kế."""
    design = core.addon("design")
    held = design.defer_held(core, base, dict(st)) if design else st
    return list(core.plan_ready(core._plan_tasks(base, st), core._deferred(held)))


def _nudge(cur: dict[str, Any], runs: int, out: list[int]) -> dict[str, Any] | None:
    """`fn` của `update_state`: đếm lượt nhắc (về 0 khi có `loop record` mới) và ghi lượt mới (`out` = [lần]); lượt
    `STOP_CAP + 1` vẫn ghi để báo ngừng nhắc đúng một lần. Đã quá trần hay vòng vừa bật lại → None, không ghi, `out`
    rỗng. Không bao giờ chạm `deferred` (D-898)."""
    if not cur or cur.get("active"):
        return None
    prev = cur.get(NUDGE_KEY)
    count = (
        prev["count"] if isinstance(prev, dict) and prev.get("runs") == runs and type(prev.get("count")) is int else 0
    )
    if count > STOP_CAP:
        return None
    cur[NUDGE_KEY] = {"count": count + 1, "runs": runs}
    out.append(count + 1)
    return cur


def stop_nudge(core: Any, base: Path, stdin_text: str) -> tuple[str, int]:
    """Vòng không bật (kết thúc không phải chặn/ngân sách/chờ người/`loop stop`) mà PLAN còn task tự làm được và
    `stop_hook_active` false → chặn dừng, nêu task kế và `loop status`. `stop_hook_active` true (lượt Stop do chính lần
    chặn kích) → cho dừng, không đếm: mỗi chuỗi Stop chặn tối đa một lần. Sau `STOP_CAP` lượt nhắc liên tiếp không có
    `loop record` mới → báo một lần rồi ngừng nhắc; không defer (D-898). Không có state, payload hỏng hay không ghi được
    bộ đếm → cho dừng (fail-open)."""
    if read_payload(io.StringIO(stdin_text)).get("stop_hook_active") is not False:
        return "", 0
    st = core.read_state(base)
    final = st.get("final_verdict") if st else None
    if not st or st.get("active") or st.get("blocked") or (isinstance(final, dict) and final.get("verdict") in STOP_OK):
        return "", 0
    ready = ready_tasks(core, base, st)
    if not ready:
        return "", 0
    task, runs, out = ready[0], len(core.read_runs(base)), list[int]()
    core.update_state(base, lambda cur: _nudge(cur, runs, out))
    if not out:
        return "", 0
    xt = core.xt_cmd(base)
    if out[0] > STOP_CAP:
        return json.dumps({"systemMessage": f"[session] {QUIET}; xem `{xt} loop status`"}, ensure_ascii=False), 0
    why = (
        f"Còn việc tự làm được: {task['id']} {str(task.get('title', ''))[:80]} (luật lõi: chỉ dừng khi defer, block hoặc"
        f" hết việc — SPEC-session-check §2.5). Xem `{xt} loop status`; việc cần người thì `{xt} loop defer --task"
        f" {task['id']} --reason …`. Nhắc lượt {out[0]}/{STOP_CAP}; hết {STOP_CAP} lượt không có `loop record` thì máy"
        " ngừng nhắc (không defer)."
    )
    return json.dumps({"decision": "block", "reason": why}, ensure_ascii=False), 0


def explain(sc: str) -> int:
    if sc not in EXPLAIN:
        print(f"✗ ID lạ: {sc[:40]} (có {', '.join(EXPLAIN)})", file=sys.stderr)
        return 2
    print(f"{sc}: {EXPLAIN[sc]}")
    return 0


def payload_of(args: Any) -> dict[str, Any] | None:
    """Payload: stdin khi `--hook`, tệp `--payload`, còn lại {} (biến môi trường bù effort); tệp không mở được → None."""
    if args.hook:
        return read_payload(sys.stdin)
    if not args.payload:
        return {}
    try:
        with open(args.payload, encoding="utf-8") as stream:
            return read_payload(stream)
    except OSError as exc:
        print(f"✗ --payload: không mở được ({type(exc).__name__})", file=sys.stderr)
        return None


def command(core: Any, args: Any) -> int:
    """`xt.py session-check`: 0 (mặc định luôn) · 1 có `FAIL` khi `--strict` · 2 hồ sơ sai, payload không mở được hay
    `--explain` ID lạ. `--hook`: luôn 0, lỗi thì không in gì (fail-open)."""
    if args.explain is not None:
        return explain(args.explain)
    payload = payload_of(args)
    if payload is None:
        return 2
    try:
        ctx = make_ctx(core, core.project_dir(), payload)
    except ProfileError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        if not args.hook:
            return 2
        # hook: một dòng báo để phiên biết hồ sơ hỏng (mất cả khối luật lõi lẫn khối phiên), vẫn exit 0 (fail-open)
        xt = core.xt_cmd(core.project_dir())
        print(f"===== Session check =====\nsession-profile.json sai → chạy `{xt} session-check`", end="")
        return 0
    core = core_block(ctx) if args.hook else ""
    ctx.core_loaded = bool(core)
    results = run_all(ctx)
    if args.hook:  # khối luật lõi, dòng trống, khối lệch: hook tách ở dòng trống đầu để mỗi khối cắt riêng
        print("\n\n".join(b for b in (core, hook_text(results, ctx.xt)) if b), end="")
        return 0
    if args.json:
        unk = sum(r.level == UNK for r in results)  # đo tần suất `UNK` (SPEC §5, LOOP-ORCH-020)
        print(json.dumps({"results": [r.as_dict() for r in results], "unk": unk}, ensure_ascii=False))
    else:
        print(render(results))
    return exit_code(results, args.strict)
