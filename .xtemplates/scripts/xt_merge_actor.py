"""Ai merge PR: khoá `merge_actor` của xt.yaml (ADR-0130, D-722).

`steward` (mặc định) — job `pr-steward` trên CI merge ghim head, phiên agent chỉ chờ thụ động; `session` — phiên merge
khi đủ điều kiện (ADR-0013), chỉ khi chủ dự án đặt; `human` — người merge, steward cũng không merge. Khoá hiệu lực là
giá trị CHẶT hơn giữa cây làm việc và xt.yaml đã commit ở nhánh đích (như `merge_autonomy`): sửa tại chỗ chỉ siết được.
"""

from __future__ import annotations

import os
import re
import shlex
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Any, TypeVar

from xt_merge_intent import watch_selector

if TYPE_CHECKING:
    from xt_policy_types import ActorFacts

KEY = "merge_actor"
ACTORS = ("session", "steward", "human")  # thứ tự = chặt dần
DEFAULT = "steward"
# Bước chạy `pr steward --apply` ở dòng không phải chú thích của một workflow (mẫu `pr-steward.yml` của khung).
STEWARD_RE = re.compile(r"^[ \t]*[^#\s][^#\n]*\bpr\s+steward\s+--apply\b", re.M)
PASSIVE = (
    "chờ thụ động: không `pr steward --apply`, không `workflow_dispatch`, không đẩy commit hay đăng dấu nhằm kích merge"
    " (LOOP-STOP-025)"
)
NO_STEWARD = (
    "merge_actor: steward nhưng không có workflow chạy `pr steward --apply` — PR không ai merge; chủ dự án chọn: cài"
    " workflow pr-steward (`install.py --with-github`) hoặc đặt `merge_actor: session` (phiên merge) / `human` ở xt.yaml"
)
HUMAN = "merge_actor: human — người merge (ADR-0130)"
T = TypeVar("T")


STEWARD_AGENT = (
    "`pr steward --apply` là hành động merge (T-5272): phiên agent không chạy — làm theo `xt.py pr next`; " + PASSIVE
)
STEWARD_NOT_CI = (
    "`pr steward --apply` là hành động merge (T-5272): chỉ chạy trong job GitHub Actions (workflow pr-steward);"
    " người chạy tay ngoài CI thêm `--human`"
)


def ci_runner(env: Mapping[str, str]) -> bool:
    """Job GitHub Actions: `GITHUB_ACTIONS=true`, `GITHUB_RUN_ID` là số và `GITHUB_EVENT_PATH` là tệp có thật (runner
    luôn đặt đủ ba; giả một biến không đủ). Biến môi trường vẫn giả được — hàng rào trong phiên là guard (T-5272)."""
    run_id = env.get("GITHUB_RUN_ID", "")
    path = env.get("GITHUB_EVENT_PATH", "")
    return env.get("GITHUB_ACTIONS") == "true" and run_id.isascii() and run_id.isdigit() and os.path.isfile(path)


def steward_refused(runtime: ModuleType, human: bool) -> bool:
    """`pr steward --apply`: phiên agent (`agent_session` của xt) luôn từ chối, kể cả `--human` hay trên CI; ngoài CI cần
    `--human`. Từ chối → in lý do ra stderr, trả True."""
    why = STEWARD_AGENT if runtime.agent_session() else "" if human or ci_runner(os.environ) else STEWARD_NOT_CI
    if why:
        print(f"✗ {why}", file=sys.stderr)
    return bool(why)


def actor_of(keys: dict[str, str]) -> str:
    """Giá trị khoá; vắng/rỗng → mặc định; lạ → `human` (giá trị hỏng không nới quyền merge)."""
    value = keys.get(KEY, "")
    return DEFAULT if value == "" else value if value in ACTORS else "human"


def error(keys: dict[str, str]) -> str | None:
    value = keys.get(KEY, "")
    if value == "" or value in ACTORS:
        return None
    return f"xt.yaml: {KEY} '{value}' không hợp lệ ({'|'.join(ACTORS)}) — đang dùng human"


def loosened(runtime: ModuleType, before: str, after: str, tip: str | None) -> bool:
    """PR (xt.yaml ở đáy `before` → đầu `after`) nới khoá: hiệu lực ở đầu lỏng hơn ở đáy HOẶC ở đầu nhánh đích hiện tại
    `tip` (human > steward > session; vắng = steward, lạ = human), hoặc khoá lặp ở đáy, đầu PR hay `tip` (`_repeated`).
    So cả `tip` (AUD-HAR-705): PR tách trước khi chủ siết khoá, chỉ dời dòng cũ, merge sạch mà đè khoá mới khi nhánh
    đích không bật strict up-to-date. `tip` None = không đọc được → cần người. Thêm `steward`, siết sang `human`, giữ
    nguyên → không cần người vì khoá này. Luật nâng `merge_autonomy`: `autonomy_raised`; luật so ba điểm chung: ADR-0138."""
    if tip is None:
        return True
    head, *bases = (ACTORS.index(actor_of(runtime._yaml_keys(text))) for text in (after, before, tip))
    loose = _repeated(runtime, (before, after, tip), KEY) or head < max(bases)
    return loose or autonomy_raised(runtime, before, after, tip)


def _repeated(runtime: ModuleType, texts: tuple[str, ...], key: str) -> bool:
    """Khoá lặp ở BẤT KỲ bản nào (đáy, đầu PR, đầu nhánh đích): dòng bị che vẫn lộ ra được sau merge 3 chiều — ở đầu PR
    do dời dòng (review #105); ở đầu nhánh đích do chủ thêm dòng lỏng hơn nằm trên dòng chặt mà PR xoá (AUD-HAR-853,
    T-5323); ở đáy theo chiều ngược lại. Hiệu lực cuối là kết quả merge, không phải một trong ba bản."""
    return any(sum(1 for m in map(runtime.YAML_KEY_RE.match, t.splitlines()) if m and m[1] == key) > 1 for t in texts)


def autonomy_raised(runtime: ModuleType, before: str, after: str, tip: str | None) -> bool:
    """PR nâng `merge_autonomy` (mức hiệu lực ở đầu cao hơn ở đáy HOẶC ở đầu nhánh đích `tip`, cùng `_autonomy`: vắng =
    L1, lạ = L1) hoặc khoá lặp ở đáy, đầu PR hay `tip` (AUD-HAR-853) → cần người (ADR-0136 §5: lên mức do chủ khai). So cả `tip` (AUD-HAR-790, ADR-0138):
    PR chỉ dời dòng mức cũ, merge 3 chiều sạch đè mức thấp chủ mới đặt. `tip` None = không đọc được → cần người. Hạ mức,
    giữ nguyên → không: hạ là siết (`merge_autonomy_level`)."""
    if tip is None:
        return True
    head, *bases = (runtime._autonomy(runtime._yaml_keys(text))[0] for text in (after, before, tip))
    return _repeated(runtime, (before, after, tip), "merge_autonomy") or head > min(bases)


def off_target(lines_of: Callable[[str], list[T]], head: list[T], tip: str | None) -> bool:
    """Điểm thứ ba của luật so ba điểm (ADR-0138, AUD-HAR-808) cho dòng chỉ người đổi (khoá `HARD_GATED_KEYS`/tiền tố,
    grant PLAN.md): nơi gọi đã đòi danh sách ở đầu PR `head` trùng đáy (merge-base); ở đây đòi trùng cả xt.yaml/PLAN.md ở
    đầu nhánh đích hiện tại — PR chỉ dời dòng, merge 3 chiều sạch đè giá trị chủ đổi hay xoá sau khi PR tách. `tip` None
    (không đọc được) → đổi; vắng file ở nhánh đích = rỗng (đầu PR có dòng → đổi)."""
    return tip is None or lines_of(tip) != head


def has_steward(runtime: ModuleType, base: Path) -> bool:
    """Repo có workflow GitHub Actions chạy `pr steward --apply` (đọc lỗi → coi như không có). Tìm ở gốc repo git — nơi
    duy nhất GitHub chạy workflow — chứ không ở thư mục dự án (dự án ở thư mục con, AUD-HAR-707); ngoài git → `base`."""
    top = runtime._git(base, "rev-parse", "--show-toplevel", env=runtime._go_git_env())
    root = (Path(top.stdout.strip()) if top.returncode == 0 and top.stdout.strip() else base) / ".github" / "workflows"
    try:
        files = sorted(p for p in root.iterdir() if p.suffix in (".yml", ".yaml") and p.is_file())
        return any(STEWARD_RE.search(p.read_text(encoding="utf-8", errors="replace")) for p in files)
    except OSError:
        return False


STALE = "không fetch được nhánh đích `{branch}` từ origin — chính sách merge trên remote chưa xác minh, người merge (T-5323)"
STALE_KEY = "base_stale"  # lý do `refresh_base` trong quyết định của `_merge_eval`; chỉ chặn khi phiên tự merge
NO_PROMPT = {"GIT_TERMINAL_PROMPT": "0"}  # fetch không treo đợi mật khẩu (như `local_merge_conflicts`)
NO_SSH_PROMPT = "ssh -o BatchMode=yes"  # remote `git@…`: ssh không hỏi passphrase/host key (AUD-HAR-867)
_FRESH: dict[tuple[str, str], str] = {}  # (thư mục dự án, nhánh đích) → kết quả fetch của lần đọc PR đang dở


def fetch_env(runtime: ModuleType, base: Path) -> dict[str, str]:
    """Môi trường cho `git fetch`/`ls-remote` chạy không người (nhánh đích, trần worker): không hỏi mật khẩu qua terminal;
    ssh ở chế độ batch chỉ khi người dùng chưa chọn lệnh ssh nào — `GIT_SSH_COMMAND` vắng, `GIT_SSH` vắng và
    `core.sshCommand` của repo `base` rỗng/không đọc được. Biến `GIT_SSH_COMMAND` thắng cả `core.sshCommand` lẫn `GIT_SSH`,
    nên chèn nó khi người dùng đã chọn sẽ đè lựa chọn đó và làm fetch hỏng (review T-5327)."""
    env = {**os.environ, **NO_PROMPT}
    if env.get("GIT_SSH_COMMAND") or env.get("GIT_SSH"):
        return env
    chosen = runtime._git(base, "config", "--get", "core.sshCommand")
    return env if chosen.returncode == 0 and chosen.stdout.strip() else {**env, "GIT_SSH_COMMAND": NO_SSH_PROMPT}


def refresh_base(runtime: ModuleType, base: Path, branch: object, keep: bool = False) -> str:
    """Phiên agent đọc chính sách merge (`merge_actor`, `merge_hard_exceptions`, `merge_autonomy`…) từ ref theo dõi
    `origin/<nhánh đích>` (`_pr_policy_ref`): fetch đúng nhánh đó trước — chủ siết trên remote mà phiên chưa fetch thì bản
    cũ cho `merge` (lô B delta 2026-12-07, cùng lớp AUD-SEC-625/637). Không phải phiên agent (steward trên CI checkout
    mới; người ở terminal) hoặc repo không có remote `origin` (không có ref theo dõi nào để cũ) → không fetch, "". Fetch
    lỗi → lý do; `mark_stale` gắn vào quyết định, `hold_stale`/`on_next` giữ người khi phiên tự merge (fail-closed).
    `keep` (đọc PR có kiểm cục bộ, trước `review_config` — AUD-HAR-861): luôn fetch và nhớ kết quả theo (dự án, nhánh);
    lần gọi kế không `keep` (`_merge_eval` của cùng lần đọc) dùng kết quả đó một lần thay vì fetch lại. Nhớ một lần chứ
    không suốt tiến trình: `merge-watch` gọi `merge-check` lặp trong cùng tiến trình, mỗi vòng phải fetch mới."""
    name = str(branch or "main")
    key = (str(base), name)
    if not keep and key in _FRESH:
        return _FRESH.pop(key)
    why = _fetch_base(runtime, base, name)
    if keep:
        _FRESH[key] = why
    return why


def _fetch_base(runtime: ModuleType, base: Path, name: str) -> str:
    if not runtime.agent_session() or runtime._git(base, "remote", "get-url", "origin").returncode != 0:
        return ""
    spec = f"+refs/heads/{name}:refs/remotes/origin/{name}"
    got = runtime._git(base, "fetch", "-q", "--no-tags", "origin", spec, env=fetch_env(runtime, base))
    return "" if got.returncode == 0 else STALE.format(branch=name)


def mark_stale(decision: dict[str, Any], why: str) -> dict[str, Any]:
    """Gắn lý do fetch lỗi (`STALE_KEY`) vào quyết định, không đổi verdict: `merge_actor: steward`/`human` thì phiên không
    merge — fetch lỗi thoáng qua không được đổi `wait` thành `human` (review T-5323)."""
    return {**decision, STALE_KEY: why} if why else decision


def hold_stale(decision: dict[str, Any]) -> dict[str, Any]:
    """Phiên tự merge (`merge_actor: session`, `on_check`): verdict `merge` mà quyết định mang `STALE_KEY` → `human`;
    verdict khác giữ nguyên."""
    why = str(decision.get(STALE_KEY) or "")
    if not why or decision.get("verdict") != "merge":
        return decision
    out = {k: v for k, v in decision.items() if k != "next_rest"}
    held = {"verdict": "human", "reasons": [*decision["reasons"], why], "next": f"báo người: {why}"}
    return {**out, **held, "eligible": False, "auto_merge_ok": False}


def effective(runtime: ModuleType, pr: dict[str, Any]) -> str:
    """Khoá hiệu lực cho PR: chặt hơn giữa cây làm việc và xt.yaml đã commit ở nhánh đích của PR."""
    base = runtime.project_dir()
    ref = runtime._pr_policy_ref(base, pr.get("baseRefName"))
    found = (actor_of(runtime._xt_keys(base)), actor_of(runtime._committed_xt_keys(base, ref)))
    return max(found, key=ACTORS.index)


def on_check(runtime: ModuleType, pr: dict[str, Any], decision: dict[str, Any]) -> dict[str, Any]:
    """`merge-check` của phiên (cả guard và `merge-watch` đọc): verdict `merge` mà phiên không phải bên merge → `wait`
    (chờ steward, `merge-watch` theo dõi tiếp tới khi PR đóng) hoặc `human`. Phần I/O: chỉ đọc khoá hiệu lực khi verdict
    là `merge`, chỉ tìm workflow steward khi khoá là `steward` (như trước T-5407); quyết định ở `check_verdict`."""
    if decision.get("verdict") != "merge":
        return decision
    # Nạp trong hàm: bộ harness tối giản chép vài mô-đun anh em để chạy `loop init`/`doctor` vẫn import được mô-đun này.
    from xt_policy_types import ActorFacts, actor_from

    actor = actor_from(effective(runtime, pr))
    workflow = actor == "steward" and has_steward(runtime, runtime.project_dir())
    return check_verdict(decision, ActorFacts(actor, workflow))


def check_verdict(decision: dict[str, Any], facts: ActorFacts) -> dict[str, Any]:
    """Quyết định thuần của `on_check` (T-5407): không I/O, kết quả chỉ phụ thuộc `decision` và `facts`. Verdict khác
    `merge` → trả nguyên `decision`; `session` → `hold_stale`; `steward` có workflow → `wait`; còn lại → `human`."""
    if decision.get("verdict") != "merge":
        return decision
    if facts.actor == "session":
        return hold_stale(decision)
    out = {k: v for k, v in decision.items() if k != "next_rest"}
    if facts.actor == "steward" and facts.steward_workflow:
        why = f"merge_actor: steward — chờ pr-steward merge ghim head; {PASSIVE}"
        nxt = f"chạy nền xt.py merge-watch --pr {shlex.quote(watch_selector(decision))}"
        return {**out, "verdict": "wait", "reasons": [*decision["reasons"], why], "next": nxt, "eligible": False}
    why = HUMAN if facts.actor == "human" else NO_STEWARD
    return {**out, "verdict": "human", "reasons": [*decision["reasons"], why], "next": f"báo người: {why}"}


def on_next(
    runtime: ModuleType, pr: dict[str, Any], decision: dict[str, Any], out: dict[str, Any], steward: bool = False
) -> dict[str, Any]:
    """Bước `merge` của `pr next` theo `merge_actor`. `steward=True` (job CI): chỉ `human` giữ PR lại. Làn derived giữ
    luật riêng (ADR-0087: chỉ steward merge)."""
    if out.get("action") != "merge" or (decision.get("lane") == "derived" and not steward):
        return out
    actor = effective(runtime, pr)
    stale = "" if steward else str(decision.get(STALE_KEY) or "")  # job CI không fetch (không phải phiên agent)
    if (actor == "session" and not stale) or (steward and actor == "steward"):
        return out
    rest = {k: v for k, v in out.items() if k != "merge_intent"}
    if actor == "session":
        return {**rest, "action": "defer-human", "why": f"{out['why']} — {stale}", "do": f"báo người: {stale}"}
    if actor == "steward" and has_steward(runtime, runtime.project_dir()):
        do = f"chạy nền xt.py merge-watch --pr {shlex.quote(watch_selector(decision))}"
        return {
            **rest,
            "action": "wait",
            "why": f"{out['why']} — merge_actor: steward, chờ pr-steward; {PASSIVE}",
            "do": do,
        }
    why = HUMAN if actor == "human" else NO_STEWARD
    return {**rest, "action": "defer-human", "why": f"{out['why']} — {why}", "do": f"báo người: {why}"}


def doctor(runtime: ModuleType, base: Path) -> list[Any]:
    """`doctor`: khoá lạ → lỗi; `steward` (kể cả mặc định) mà không có workflow steward → cảnh báo (PR nằm chờ)."""
    keys = runtime._xt_keys(base)
    err = error(keys)
    if err:
        return [runtime.Finding("merge", "error", err)]
    if actor_of(keys) == "steward" and not has_steward(runtime, base):
        return [runtime.Finding("merge", "warn", NO_STEWARD)]
    return []
