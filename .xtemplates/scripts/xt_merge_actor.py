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
from collections.abc import Mapping
from pathlib import Path
from types import ModuleType
from typing import Any

from xt_merge_intent import watch_selector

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


def loosened(runtime: ModuleType, before: str, after: str) -> bool:
    """PR (xt.yaml ở đáy `before` → đầu `after`) nới khoá: hiệu lực ở đầu lỏng hơn ở đáy (human > steward > session;
    vắng = steward, lạ = human), hoặc khoá lặp ở đầu (dời dòng đảo được thứ tự sau merge 3 chiều — review #105). Thêm
    `steward`, siết sang `human`, giữ nguyên → không cần người vì khoá này."""
    hits = [m for m in map(runtime.YAML_KEY_RE.match, after.splitlines()) if m and m[1] == KEY]
    head, bottom = (actor_of(runtime._yaml_keys(text)) for text in (after, before))
    return len(hits) > 1 or ACTORS.index(head) < ACTORS.index(bottom)


def has_steward(base: Path) -> bool:
    """Repo có workflow GitHub Actions chạy `pr steward --apply` (đọc lỗi → coi như không có)."""
    root = base / ".github" / "workflows"
    try:
        files = sorted(p for p in root.iterdir() if p.suffix in (".yml", ".yaml") and p.is_file())
        return any(STEWARD_RE.search(p.read_text(encoding="utf-8", errors="replace")) for p in files)
    except OSError:
        return False


def effective(runtime: ModuleType, pr: dict[str, Any]) -> str:
    """Khoá hiệu lực cho PR: chặt hơn giữa cây làm việc và xt.yaml đã commit ở nhánh đích của PR."""
    base = runtime.project_dir()
    ref = runtime._pr_policy_ref(base, pr.get("baseRefName"))
    found = (actor_of(runtime._xt_keys(base)), actor_of(runtime._committed_xt_keys(base, ref)))
    return max(found, key=ACTORS.index)


def on_check(runtime: ModuleType, pr: dict[str, Any], decision: dict[str, Any]) -> dict[str, Any]:
    """`merge-check` của phiên (cả guard và `merge-watch` đọc): verdict `merge` mà phiên không phải bên merge → `wait`
    (chờ steward, `merge-watch` theo dõi tiếp tới khi PR đóng) hoặc `human`."""
    if decision.get("verdict") != "merge":
        return decision
    actor = effective(runtime, pr)
    if actor == "session":
        return decision
    out = {k: v for k, v in decision.items() if k != "next_rest"}
    if actor == "steward" and has_steward(runtime.project_dir()):
        why = f"merge_actor: steward — chờ pr-steward merge ghim head; {PASSIVE}"
        nxt = f"chạy nền xt.py merge-watch --pr {shlex.quote(watch_selector(decision))}"
        return {**out, "verdict": "wait", "reasons": [*decision["reasons"], why], "next": nxt, "eligible": False}
    why = HUMAN if actor == "human" else NO_STEWARD
    return {**out, "verdict": "human", "reasons": [*decision["reasons"], why], "next": f"báo người: {why}"}


def on_next(
    runtime: ModuleType, pr: dict[str, Any], decision: dict[str, Any], out: dict[str, Any], steward: bool = False
) -> dict[str, Any]:
    """Bước `merge` của `pr next` theo `merge_actor`. `steward=True` (job CI): chỉ `human` giữ PR lại. Làn derived giữ
    luật riêng (ADR-0087: chỉ steward merge)."""
    if out.get("action") != "merge" or (decision.get("lane") == "derived" and not steward):
        return out
    actor = effective(runtime, pr)
    if actor == "session" or (steward and actor == "steward"):
        return out
    rest = {k: v for k, v in out.items() if k != "merge_intent"}
    if actor == "steward" and has_steward(runtime.project_dir()):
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
    if actor_of(keys) == "steward" and not has_steward(base):
        return [runtime.Finding("merge", "warn", NO_STEWARD)]
    return []
