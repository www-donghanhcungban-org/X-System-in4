"""Bản check nào còn hiệu lực trên một head (T-2404, #1075) — hàm thuần, chỉ stdlib, dùng chung cho rollup GraphQL
(`--pr-json`, `gh pr view`) và rollup dựng từ REST (`rest_rollup` của xt.py).

Một head có thể mang nhiều bản check cùng tên: re-run trong cùng lần chạy, hoặc lần chạy (check suite) mới của cùng
workflow — ví dụ PR nháp chạy bản rút gọn (job nặng `skipped`, `quality` đỏ) rồi `ready_for_review` chạy bản đủ. Lần
chạy mới thay toàn bộ lần cũ của cùng workflow: thứ tự lần chạy đứng ĐẦU khi xếp hạng, rồi mới đến thời điểm bắt đầu
và id (bản `skipped` của lần nháp bắt đầu muộn hơn từng che bản thật đỏ của lần đủ — xanh giả).
"""

from __future__ import annotations

import re
from collections.abc import Sequence, Set as AbstractSet
from typing import Any, NamedTuple

RUN_RE = re.compile(r"/actions/runs/(\d+)(?:/|$)")
# Bản chỉ có ở lần chạy cũ mà không chặn gì (xanh, bị bỏ qua) → bỏ hẳn. CANCELLED/STALE KHÔNG nằm đây: bản khởi
# `CI_RED` ở base và job quá `timeout-minutes` cũng ra CANCELLED — bỏ đi là xanh giả; chúng thành `QUEUED` (chờ).
SUPERSEDED_QUIET = {"SUCCESS", "SKIPPED", "NEUTRAL"}
NOT_RUN_QUIET = {"SKIPPED", "NEUTRAL"}  # check-run kết thúc mà không chạy gì (GitHub tính là đạt)

Rank = tuple[int, int, str, int]
Key = tuple[str, str, str, str]


def run_order(c: dict[str, Any]) -> int:
    """Thứ tự lần chạy chứa bản check, lớn hơn = mới hơn: REST → `checkSuiteId` (id check suite, `rest_rollup` đặt);
    GraphQL → run id trong `detailsUrl` (`…/actions/runs/<id>/job/…`). Không biết → -1 (xếp như trước T-1075)."""
    suite = c.get("checkSuiteId")
    if type(suite) is int:
        return suite
    m = RUN_RE.search(str(c.get("detailsUrl") or ""))
    return int(m.group(1)) if m else -1


def rank(c: dict[str, Any]) -> Rank:
    """Thứ hạng "mới nhất": lần chạy trước; trong cùng lần chạy, thời điểm bắt đầu rồi id. Thiếu thời điểm (vừa xếp
    hàng) = mới nhất — chiều chặt, không để bản xanh cũ che lần chạy lại. Id một mình không đủ: suite cũ treo `queued`
    có thể mang id lớn hơn (#208)."""
    raw, cid = c.get("startedAt"), c.get("databaseId")
    started = raw if isinstance(raw, str) else ""
    return (run_order(c), 0 if started else 1, started, cid if type(cid) is int else -1)


def _workflow(c: dict[str, Any]) -> tuple[str, str, str] | None:
    flow = c.get("workflowName")
    if not isinstance(flow, str) or not flow or run_order(c) < 0:
        return None
    return (str(c.get("__typename")), str(c.get("appId")), flow)


def _key(c: dict[str, Any]) -> Key:
    name = str(c.get("name") or c.get("context"))
    return (str(c.get("__typename")), str(c.get("appId")), str(c.get("workflowName")), name)


def _state(c: dict[str, Any]) -> str:
    return str(c.get("conclusion") or "") if c.get("status") == "COMPLETED" else "PENDING"


def supersede(rollup: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Lần chạy cũ của cùng workflow (cùng loại, app, `workflowName`) khi đã có lần mới hơn: bản trùng tên với lần mới
    để `rank` loại; bản chỉ có ở lần cũ — xanh/bỏ qua → bỏ, còn lại (đỏ, huỷ, đang chạy) → `QUEUED`: lần mới chưa tạo
    bản thay (job `needs` chỉ sinh check-run khi job con xong), chờ chứ không báo đỏ, cũng không coi là xanh. Lần mới đã
    xong hẳn (`runDone`, chỉ REST biết) mà không sinh bản cùng tên thì không còn gì để chờ: bản cũ giữ nguyên trạng thái
    — đỏ thì báo đỏ thay vì `wait` tới hết hạn (AUD-HAR-743)."""
    newest: dict[tuple[str, str, str], int] = {}
    for c in rollup:
        flow = _workflow(c)
        if flow is not None:
            newest[flow] = max(newest.get(flow, -1), run_order(c))
    current = [(f, c) for c in rollup if (f := _workflow(c)) is not None and run_order(c) == newest[f]]
    fresh = {_key(c) for _, c in current}
    done = {f for f, c in current if c.get("runDone") is True}
    out: list[dict[str, Any]] = []
    for c in rollup:
        flow = _workflow(c)
        if flow is None or run_order(c) == newest[flow] or _key(c) in fresh:
            out.append(c)
        elif _state(c) not in SUPERSEDED_QUIET:
            out.append(c if flow in done else {**c, "status": "QUEUED", "conclusion": ""})
    return out


def _unknown_run(c: dict[str, Any]) -> bool:
    """Biết bản check thuộc lần chạy nào nhưng không biết workflow (token thiếu `actions: read`) và bản chưa đạt. Hai lần
    chạy cùng app/tên khi đó có thể là hai workflow, nên bản này không bị bản xanh của lần khác thay (AUD-HAR-617)."""
    return run_order(c) >= 0 and _workflow(c) is None and _state(c) not in SUPERSEDED_QUIET


def latest(rollup: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Mỗi khoá (loại, app, workflow, tên) chỉ giữ bản xếp hạng cao nhất; hoà (không có gì để xếp) → giữ cả. Khác app,
    khác workflow hoặc khác nguồn (check-run/commit status) là check khác (AUD-CODE-007), trừ `not_run_shadows`. Không
    biết workflow thì khoá thêm lần chạy (suite) cho bản chưa đạt: đỏ hoặc đang chạy ở suite nào cũng còn hiệu lực."""
    rollup = supersede(rollup)
    best: dict[Key, Rank] = {}
    by_run: dict[tuple[Key, int], Rank] = {}
    for c in rollup:
        key, order = _key(c), rank(c)
        best[key] = max(best.get(key, order), order)
        by_run[key, run_order(c)] = max(by_run.get((key, run_order(c)), order), order)
    return not_run_shadows(
        [c for c in rollup if rank(c) == (by_run[_key(c), run_order(c)] if _unknown_run(c) else best[_key(c)])]
    )


def not_run_shadows(rollup: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Bỏ commit status xanh trùng tên một check-run còn hiệu lực đang `SKIPPED`/`NEUTRAL` (G3a của T-5217, AUD-HAR-619):
    GitHub đòi cả hai đạt và tính bản bỏ qua là đạt, nên rule không ghim app nhận status do bất kỳ ai có quyền ghi đăng
    thay cho job không chạy. Chỉ che đúng ca đó: check-run `CANCELLED`/`STALE` (hay xanh, đỏ, đang chạy) không che status
    `SUCCESS` cùng tên — hàm giữ nguyên cả hai, không chọn bản bất lợi, nên check bắt buộc có cặp đó vẫn có thể tính là
    đạt nhờ status (AUD-HAR-1045; đường REST thật không sinh cặp này)."""
    idle = {str(c.get("name")) for c in rollup if c.get("__typename") == "CheckRun" and _state(c) in NOT_RUN_QUIET}
    return [
        c
        for c in rollup
        if not (c.get("__typename") == "StatusContext" and c.get("state") == "SUCCESS" and c.get("context") in idle)
    ]


def rest_entry(c: dict[str, Any], flows: dict[int, str], done: AbstractSet[int] = frozenset()) -> dict[str, Any]:
    """Một check-run REST (`GET commits/{sha}/check-runs`) → bản dạng rollup GraphQL, kèm `databaseId`,
    `checkSuiteId` và `workflowName` (tra `flows` theo id suite) khi có; `runDone` khi lần chạy của suite đã xong."""
    app, suite = c.get("app"), c.get("check_suite")
    sid = suite.get("id") if isinstance(suite, dict) else None
    out: dict[str, Any] = {
        "__typename": "CheckRun",
        "name": c.get("name"),
        "status": str(c.get("status", "")).upper(),
        "conclusion": str(c.get("conclusion") or "").upper(),
    }
    extra = {
        "startedAt": c.get("started_at") if isinstance(c.get("started_at"), str) else None,
        "appId": app["id"] if isinstance(app, dict) and "id" in app else None,
        "databaseId": c.get("id") if type(c.get("id")) is int else None,
        "checkSuiteId": sid if type(sid) is int else None,
        "workflowName": flows.get(sid) if type(sid) is int else None,
        "runDone": True if sid in done else None,
    }
    return out | {k: v for k, v in extra.items() if v is not None}


def rest_checks(
    runs: list[dict[str, Any]], flows: dict[int, str], suites: Sequence[Suite] = ()
) -> list[dict[str, Any]]:
    """Check-run REST → bản rollup, cộng một bản `QUEUED` cho mỗi lần chạy chưa xong của workflow đã có trên head mà
    chưa tạo check-run nào (AUD-HAR-744: sau `gh pr ready` lần đủ đã xếp hàng, bản đỏ của lần nháp không được ra `fix`)."""
    done = {s.sid for s in suites if s.done}
    entries = [rest_entry(c, flows, done) for c in runs]
    seen = {e.get("checkSuiteId") for e in entries}
    for s in suites:
        older = [e for e in entries if e.get("workflowName") == s.flow and int(e.get("checkSuiteId") or 0) < s.sid]
        if not s.done and s.sid not in seen and older:
            seen.add(s.sid)
            entries.append(
                {"__typename": "CheckRun", "name": s.name, "status": "QUEUED", "conclusion": ""}
                | {"appId": older[0].get("appId"), "checkSuiteId": s.sid, "workflowName": s.flow}
            )
    return entries


def wants_runs(runs: list[dict[str, Any]]) -> bool:
    """Cần hỏi `actions/runs` của head: có tên check ở ≥ 2 suite, hoặc có check-run đỏ (có thể là lần nháp đã bị lần
    mới thay mà lần mới chưa tạo check-run nào)."""
    red = any(_state(rest_entry(c, {})) not in SUPERSEDED_QUIET | {"SUCCESS", "PENDING"} for c in runs)
    return red or shared_suites(runs)


def shared_suites(runs: list[dict[str, Any]]) -> bool:
    """Có tên check (cùng app) nằm ở ≥ 2 check suite của head — dấu hiệu một workflow chạy nhiều lần, chỉ khi đó mới
    cần hỏi thêm bản đồ suite → workflow (`suite_workflows`)."""
    seen: dict[tuple[str, str], int] = {}
    for c in runs:
        entry = rest_entry(c, {})
        sid = entry.get("checkSuiteId")
        if sid is None:
            continue
        key = (str(entry.get("appId")), str(entry.get("name")))
        if seen.setdefault(key, sid) != sid:
            return True
    return False


class Suite(NamedTuple):
    """Một lần chạy workflow trên head: id check suite, định danh workflow, đã xong hẳn chưa, tên hiển thị."""

    sid: int
    flow: str
    done: bool
    name: str


def suite_runs(pages: list[Any]) -> list[Suite]:
    """`GET actions/runs?head_sha=…` (các trang) → các lần chạy. Lần chạy chỉ `completed` khi mọi job (kể cả job
    `needs`) đã xong, nên lần đã xong không còn sinh thêm check-run."""
    out: list[Suite] = []
    for page in pages:
        for run in page.get("workflow_runs") or [] if isinstance(page, dict) else []:
            if isinstance(run, dict) and type(run.get("check_suite_id")) is int and run.get("workflow_id") is not None:
                event, name = run.get("event"), run.get("name")
                # Cùng workflow nhưng khác sự kiện (push + pull_request trên một head) là hai dòng chạy độc lập.
                flow = f"workflow:{run['workflow_id']}" + (f":{event}" if isinstance(event, str) else "")
                done = run.get("status") == "completed"
                out.append(Suite(run["check_suite_id"], flow, done, name if isinstance(name, str) else flow))
    return out


def suite_workflows(pages: list[Any]) -> dict[int, str]:
    """{id check suite: định danh workflow} từ `actions/runs`. REST check-run không mang workflow; thiếu bản đồ thì
    `supersede` không áp cho REST và bản chưa đạt của mọi suite còn hiệu lực (`_unknown_run`)."""
    return {s.sid: s.flow for s in suite_runs(pages)}
