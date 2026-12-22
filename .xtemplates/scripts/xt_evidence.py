"""Evidence v2 theo từng nơi tiêu thụ (T-5416, DE-I05).

Tái dùng schema hiện hành: evidence của `loop record` vẫn là v2 (AUTO-02 — `cmd_sha256`, `scope`, `req_rev`,
`files_digest`), recorder chỉ thêm dấu `schema` để bản lạ nhận ra được; báo cáo `release-check --json` giữ schema của nó.
Mỗi nơi tiêu thụ tự quyết loại bằng chứng nó nhận:

- tick (`loop next`) và giữ kết quả (`loop verify`): tệp thường do recorder ghi (không qua liên kết), schema v2, đúng
  task, đúng revision spec; evidence đời cũ thiếu trường v2 vẫn đọc được để tick, nhưng `loop verify` chạy lại Gate.
- merge: subject là head của PR (`xt.py` `merge_decision` — thiếu head thì chờ đọc lại, không merge không ghim).
- phát hành: báo cáo đọc lại từ tệp chỉ được nhận khi schema là bản nơi gọi khai (`release_doc_problem`).

Một trường tự khai trong JSON không chứng minh nguồn; không tự bổ sung trường còn thiếu. Mô-đun tuỳ chọn: bộ cài tối
giản không có thì `xt.py` giữ luật trước T-5416.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from pathlib import Path
from types import ModuleType
from typing import Any

_SHA256 = re.compile(r"[0-9a-f]{64}")
_REV = re.compile(r"[0-9a-f]{16}")
UNTRUSTED = "nguồn không được tin"


def _hex(rx: re.Pattern[str]) -> Callable[[Any], bool]:
    return lambda v: isinstance(v, str) and rx.fullmatch(v) is not None


def _optional(check: Callable[[Any], bool]) -> Callable[[Any], bool]:
    return lambda v: v is None or check(v)


# Dạng của từng trường khi có mặt (vắng thì `missing`/nơi gọi xét): khác dạng = schema lạ, không phải "cũ".
FIELDS: dict[str, Callable[[Any], bool]] = {
    "task": lambda v: isinstance(v, str),
    "exit_code": lambda v: type(v) is int,  # `False == 0`: bool không phải mã thoát
    "cmd_sha256": _hex(_SHA256),
    "scope": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v),
    "req_rev": _optional(_hex(_REV)),
    "files_digest": _optional(_hex(_SHA256)),
}


def shape_problem(ev: Mapping[str, Any], schema: int) -> str:
    """'' khi `ev` theo schema hiện hành; `schema` khác bản đang đọc (cả kiểu) hoặc trường có mặt mà sai dạng → lý do."""
    if "schema" in ev and (type(ev["schema"]) is not int or ev["schema"] != schema):
        return f"có schema lạ ({ev['schema']!r}, đọc được {schema})"
    bad = [key for key, ok in FIELDS.items() if key in ev and not ok(ev[key])]
    return f"có schema lạ: trường sai dạng {', '.join(bad)}" if bad else ""


def source_problem(state: Path, task: str) -> str:
    """Recorder chỉ ghi tệp thường `<state>/evidence/<task>.json`, không xuyên liên kết (AUD-HAR-405): thư mục
    `evidence` hoặc tệp là symlink, hay đích không phải tệp thường → cùng bytes cũng không nhận. Chính `<state>` là
    liên kết thì vòng lặp đã có đường riêng (`loop record`/`verify` từ chối, Stop hook chặn và báo người), không xét lại."""
    path = state / "evidence" / f"{task}.json"
    linked = [p.name for p in (path.parent, path) if p.is_symlink()]
    if linked:
        return f"đọc qua liên kết {linked[0]} — {UNTRUSTED}"
    return "" if path.is_file() else f"không phải tệp thường do recorder ghi — {UNTRUSTED}"


def task_mismatch(ev: Mapping[str, Any], task_id: str) -> str:
    """Recorder luôn ghi `task` (từ bản đầu): bằng chứng mang dấu `schema` mà thiếu hoặc lệch `task` là không nhận,
    không tự điền ID đang xét. Đời cũ (không dấu `schema`) thiếu `task` thì giữ cách đọc cũ."""
    if "task" not in ev and "schema" not in ev:
        return ""
    return "" if ev.get("task") == task_id else f"ghi cho task khác ({ev.get('task', 'thiếu')})"


def task_problem(core: ModuleType, base: Path, t: Mapping[str, Any], ev: Mapping[str, Any]) -> str:
    """Nơi tiêu thụ của vòng lặp (tick, giữ kết quả): nguồn → schema → task → revision spec; '' = nhận. Trường vắng
    không bị suy ra (evidence đời cũ): `req_rev`/`task` chỉ so khi có mặt."""
    checks: tuple[Callable[[], str], ...] = (
        lambda: source_problem(core.state_dir(base), str(t["id"])),
        lambda: shape_problem(ev, core.EVIDENCE_SCHEMA),
        lambda: task_mismatch(ev, str(t["id"])),
        lambda: "ghi cho đoạn spec cũ (req_rev)" if "req_rev" in ev and ev["req_rev"] != core.task_req_rev(t) else "",
    )
    return next((why for check in checks if (why := check())), "")


def release_doc_problem(doc: Mapping[str, Any], schemas: tuple[int, ...]) -> str:
    """Báo cáo `release-check --json` đọc lại từ tệp: '' khi `schema` là số nguyên nơi gọi khai nhận; nơi gọi không khai
    gì (`()`) → không nhận báo cáo nào."""
    value = doc.get("schema")
    return "" if type(value) is int and value in schemas else f"báo cáo phát hành có schema lạ ({value!r})"
