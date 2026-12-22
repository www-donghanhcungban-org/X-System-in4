"""Ghim một lượt mở chu kỳ vào revision nguồn; không trao quyền hay khóa xuyên checkout."""

from __future__ import annotations

import re
from typing import Any, cast

Doc = dict[str, Any]
REQUEST_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}\Z")
REVISION_RE = re.compile(r"[a-f0-9]{64}\Z")


def _valid_event(ev: Doc) -> bool:
    req, rev = ev.get("request_id"), ev.get("expected_revision")
    return all(
        (
            ev.get("event") == "init",
            ev.get("cycle") != "C-001",
            ev.get("stage") == 1,
            isinstance(req, str) and REQUEST_ID_RE.fullmatch(req) is not None,
            isinstance(rev, str) and REVISION_RE.fullmatch(rev) is not None,
            isinstance(ev.get("reason"), str),
        )
    )


def history_problem(led: Doc) -> str:
    """Sổ cũ không có metadata; sổ mới phải giữ ID duy nhất ở event new-cycle."""
    seen: set[str] = set()
    for ev in led["history"]:
        if "request_id" not in ev and "expected_revision" not in ev:
            continue
        if not _valid_event(ev):
            return "metadata request-id ở init/new-cycle không hợp lệ"
        req = ev["request_id"]
        if req in seen:
            return "request-id bị dùng trùng trong lịch sử"
        seen.add(req)
    return ""


def new_cycle(core: Any, led: Doc | None, reason: str, request_id: str | None, expected_revision: str | None) -> Doc:
    """Chạy trong state.lock: cùng ID và payload trả sổ hiện tại, không thêm event."""
    if request_id is None:
        return cast(Doc, core._stage_new_cycle(core._stage_expected(led, expected_revision), reason))
    if REQUEST_ID_RE.fullmatch(request_id) is None:
        raise core.StageError("--request-id cần 1–64 ký tự chữ/số, dấu . _ : - (bắt đầu chữ/số)")
    if expected_revision is None or REVISION_RE.fullmatch(expected_revision) is None:
        raise core.StageError("--request-id cần --expect-revision SHA-256 của sổ trước khi mở chu kỳ")
    if led is not None:
        for event in led["history"]:
            if event.get("request_id") != request_id:
                continue
            if event.get("reason") != reason or event.get("expected_revision") != expected_revision:
                raise core.StageError("request-id đã dùng cho payload khác; đọc lại stage status --json")
            return led
    result = cast(Doc, core._stage_new_cycle(core._stage_expected(led, expected_revision), reason))
    result["history"][-1].update(request_id=request_id, expected_revision=expected_revision)
    return result
