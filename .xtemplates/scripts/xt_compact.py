"""Quan sát nén context (SPEC-uacm §2, §3, T-5230): mỗi lần PreCompact ghi một bản ghi vào `.autopilot/compactions.jsonl`
(Git bỏ qua). Chỉ quan sát: không in chỉ dẫn, không đổi trạng thái vòng ngoài bộ đếm `compactions`, không chặn nén —
mọi lỗi → `unknown` kèm mã lý do; hàm gọi ngoài không ném (PreCompact luôn exit 0). Không lưu nội dung hội thoại,
`compact_summary`, đường dẫn transcript hay kết quả công cụ."""

from __future__ import annotations

import datetime as dt
import json
import sys
import time
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

Doc = dict[str, Any]
SCHEMA = 1
FILE = "compactions.jsonl"
BYTE_CAP = 8 * 1024 * 1024  # transcript lớn hơn → `over_byte_cap`, không đọc
TIME_CAP_S = 2.0  # đọc quá hạn → `over_time_cap`
TRIGGERS = ("manual", "auto")
UNKNOWN = "unknown"


def advance(cur: Doc, at: str) -> Doc:
    """Bộ đếm lần nén của vòng (`started`), ghi trong khoá của `update_state` nên hai lần nén đồng thời không trùng `seq`.
    Sang vòng mới → đếm lại từ 1."""
    old = cur.get("compactions")
    old = old if isinstance(old, dict) and old.get("loop") == cur.get("started") else {}
    seq = old.get("seq")
    return {
        "loop": cur.get("started"),
        "seq": (seq if isinstance(seq, int) else 0) + 1,
        "prev_at": old.get("last_at"),
        "last_at": at,
    }


def status_notes(st: Doc) -> list[str]:
    """Một dòng cho `loop status`: số lần nén của vòng hiện tại và lần gần nhất; chưa nén lần nào → không dòng."""
    comp = st.get("compactions")
    if not (isinstance(comp, dict) and comp.get("loop") == st.get("started")):
        return []
    if not (isinstance(comp.get("seq"), int) and isinstance(comp.get("last_at"), str)):
        return []
    return [f"nén context: {comp['seq']} lần trong vòng này, gần nhất {comp['last_at']}"]


def _parse(value: object) -> dt.datetime | None:
    try:
        when = dt.datetime.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None
    return when.replace(tzinfo=dt.timezone.utc) if when and when.tzinfo is None else when


def _count(usage: Doc, key: str) -> int:
    value = usage.get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0


def _merge(by_id: dict[str, Doc], line: str) -> None:
    """`usage` gộp theo `message.id`: dòng lặp chỉ tính một lần, lấy bản lớn nhất (usage tích luỹ, SPEC-uacm §2)."""
    try:
        entry = json.loads(line)
    except (ValueError, RecursionError):
        return
    msg = entry.get("message") if isinstance(entry, dict) else None
    usage = msg.get("usage") if isinstance(msg, dict) else None
    mid = msg.get("id") if isinstance(msg, dict) else None
    if not (isinstance(usage, dict) and isinstance(mid, str)):
        return
    row = {
        "at": entry.get("timestamp"),
        "cr": _count(usage, "cache_read_input_tokens"),
        "total": sum(
            _count(usage, k) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
        ),
    }
    if mid not in by_id or row["total"] >= by_id[mid]["total"]:
        by_id.pop(mid, None)  # lượt xuất hiện lại sau id khác: vị trí theo dòng mới nhất, để "lượt cuối" đúng
        by_id[mid] = row


def read_usage(path: object, clock: Callable[[], float] = time.monotonic) -> tuple[list[Doc], str]:
    """(các lượt có `usage` theo thứ tự, mã lý do rỗng nếu đọc được). Trần byte và trần thời gian; hỏng → mã, không ném."""
    if not isinstance(path, str) or not path:
        return [], "no_transcript"
    target = Path(path)
    try:
        if not target.exists():
            return [], "no_transcript"
        if not target.is_file():  # FIFO/thiết bị có thể treo khi đọc
            return [], "unreadable"
        if target.stat().st_size > BYTE_CAP:
            return [], "over_byte_cap"
        deadline = clock() + TIME_CAP_S
        by_id: dict[str, Doc] = {}
        with target.open(encoding="utf-8") as fh:
            for line in fh:
                if clock() > deadline:
                    return [], "over_time_cap"
                _merge(by_id, line)
    except (OSError, UnicodeDecodeError):
        return [], "unreadable"
    return (list(by_id.values()), "") if by_id else ([], "no_usage")


def measure(rows: list[Doc], prev_at: object) -> tuple[Doc, Doc]:
    """({ctx_before, hit_since_prev}, {trường: mã lý do}). Tỉ lệ trúng = Σ đọc cache / Σ tổng vào của các lượt sau lần nén
    trước, cộng rồi chia một lần; mẫu số 0 → `unknown`, không phải 0."""
    prev = _parse(prev_at)
    since = [r for r in rows if prev is None or ((t := _parse(r.get("at"))) is not None and t > prev)]
    den = sum(r["total"] for r in since)
    values: Doc = {"ctx_before": rows[-1]["total"], "hit_since_prev": UNKNOWN}
    reasons: Doc = {}
    if den:
        values["hit_since_prev"] = round(sum(r["cr"] for r in since) / den, 6)
    else:
        reasons["hit_since_prev"] = "no_usage"
    return values, reasons


def _gap(prev_at: object, at: str) -> tuple[object, str]:
    if prev_at is None:
        return None, ""
    before, now = _parse(prev_at), _parse(at)
    if before is None or now is None:
        return UNKNOWN, "unreadable"
    return round((now - before).total_seconds(), 3), ""


def _payload(text: str) -> Doc:
    try:
        data = json.loads(text or "{}")
    except (ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def build(core: ModuleType, base: Path, payload_text: str, comp: Doc) -> Doc:
    """Bản ghi quan sát (SPEC-uacm §2). Số đo và suy đoán tách trường: nhận định nguyên nhân chỉ ở `inferred`."""
    payload, at = _payload(payload_text), str(comp["last_at"])
    reasons: Doc = {}
    trigger = payload.get("trigger")
    if trigger not in TRIGGERS:
        trigger, reasons["trigger"] = UNKNOWN, "bad_schema"
    head = core._git_head(base)
    if not head:
        head, reasons["head"] = UNKNOWN, "unreadable"
    gap, why = _gap(comp.get("prev_at"), at)
    if why:
        reasons["gap_s"] = why
    rows, why = read_usage(payload.get("transcript_path"))
    values, found = (
        measure(rows, comp.get("prev_at")) if rows else ({"ctx_before": UNKNOWN, "hit_since_prev": UNKNOWN}, {})
    )
    if not rows:
        reasons.update(ctx_before=why, hit_since_prev=why)
    reasons.update(found)
    inferred = []
    if values["hit_since_prev"] != UNKNOWN and comp.get("prev_at") is not None:
        inferred.append(
            {"claim": "tỉ lệ trúng cache có thể chịu ảnh hưởng của lần nén trước", "basis": "suy đoán, chưa kiểm"}
        )
    unknown = sorted(k for k in ("ctx_before", "hit_since_prev") if values[k] == UNKNOWN)
    return {
        "schema": SCHEMA,
        "at": at,
        "loop": comp.get("loop"),
        "trigger": trigger,
        "head": head,
        "seq": comp["seq"],
        "gap_s": gap,
        "reasons": reasons,
        "inferred": inferred,
        "label": {"name": "CONTINUE", "unknown": unknown},  # chỉ ghi nhãn; không tác dụng phụ (SPEC-uacm §5)
        **values,
    }


def record(core: ModuleType, base: Path, payload_text: str, comp: object) -> None:
    """Ghi một bản ghi sau khi bộ đếm đã vào state. Lỗi ghi → một dòng stderr, không ném."""
    if not (isinstance(comp, dict) and isinstance(comp.get("seq"), int) and isinstance(comp.get("last_at"), str)):
        return
    try:
        core._append_line(
            base, FILE, json.dumps(build(core, base, payload_text, comp), ensure_ascii=False, sort_keys=True)
        )
    except OSError as exc:
        print(f"[xt checkpoint] không ghi được bản ghi quan sát nén: {type(exc).__name__}", file=sys.stderr)
