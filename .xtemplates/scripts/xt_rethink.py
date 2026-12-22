"""Trần `pr rethink` mỗi PR (ADR-0061): vị từ hết trần dùng chung (AUD-CODE-033) và nguồn của trần thực dùng
(AUD-HAR-176). Hàm thuần, chỉ stdlib; `xt.py` gọi vào đây để không tăng dòng."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, NamedTuple, Optional

KEY = "max_rethink"
TREE = f"xt.yaml {KEY}"


class Limit(NamedTuple):
    """Trần thực dùng (`value`, 0 = không trần) và nguồn của nó để nêu trong thông báo (`source`)."""

    value: int
    source: str


def exhausted(cap: int, used: int, release: object = False) -> bool:
    """PR đã hết trần: `0 < cap <= used`, trừ PR cắt bản (`release`, ADR-0059 §6). `used` = số phần tử dict của
    `rethinks[]` do nơi gọi đếm trên sổ của nó: `pr next`/`pr debt` đếm sổ của PR đã gộp dấu đăng (`xt.rethink_count`,
    `rethinks[]` vẫn là của sổ cục bộ), `pr rethink` đếm sổ cục bộ (`xt._rec_rethinks`) — cả lần kiểm lại trong khoá
    (`append`) trên sổ đọc mới; cùng cách đếm, khác thời điểm đọc."""
    return 0 < cap <= used and not release


def limit(work: int, committed: int, branch: str, found: bool) -> Limit:
    """Trần CHẶT hơn giữa cây làm việc (`work`) và xt.yaml đã commit ở `origin/<branch>` (`committed`; `found` = khoá có
    giá trị hợp lệ ở đó, không thì mặc định); `0` lỏng nhất. Nhánh đích chặt hơn → nguồn nêu rõ như ghi chú
    `merge_autonomy_level`, để người đọc xt.yaml ở cây (vd 3) hiểu vì sao bị chặn ở trần nhỏ hơn."""
    caps = [c for c in (work, committed) if c > 0]
    cap = min(caps) if caps else 0
    if cap == work:
        return Limit(cap, TREE)
    ref = f"origin/{branch}"
    where = f"{KEY} ở {ref} là {committed}" if found else f"{ref} không khai {KEY} hợp lệ (mặc định {committed})"
    return Limit(cap, f"{where} < cây làm việc {work or '0 (không trần)'} — dùng {cap}")


def cap_error(key: str, used: int, lim: Limit) -> str:
    return (
        f"✗ PR #{key} đã dùng {used}/{lim.value} lần `pr rethink` ({lim.source}, ADR-0061) — tách PR nhỏ hơn hoặc đóng,"
        " ghi sổ phần đã học; không mở thêm lượt"
    )


def append(entry: Dict[str, Any], cap: int, full: List[int]) -> Callable[[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """`fn` cho `update_reviews`: thêm `entry` vào `rethinks[]` sau khi kiểm lại trần TRÊN sổ đọc trong khoá — kiểm ngoài
    khoá ở `_pr_rethink` để báo sớm; hai `pr rethink` đồng thời không cùng qua trần (AUD-CODE-040). Hết trần → None (không
    ghi), số lần đã dùng vào `full`. `cap` 0 = không trần (cả PR cắt bản, nên không truyền `release`)."""

    def fn(rec: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        old = rec.get("rethinks")
        rethinks = [r for r in old if isinstance(r, dict)] if isinstance(old, list) else []
        if exhausted(cap, len(rethinks)):
            full.append(len(rethinks))
            return None
        return {**rec, "rethinks": [*rethinks, entry]}

    return fn
