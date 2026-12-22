"""Kiểu dữ liệu tại biên của quyết định chính sách merge (T-5407, SPEC-deterministic-engineering lớp 2).

Nơi gọi đọc dữ kiện (git, tệp workflow, xt.yaml) rồi đóng vào kiểu bất biến ở đây; hàm quyết định thuần (như
`xt_merge_actor.check_verdict`) chỉ nhận kiểu này cùng quyết định đã có, không gọi git/gh, không đọc tệp — cùng dữ kiện
luôn cho cùng kết quả và test được không cần repo giả. Mô-đun chỉ stdlib, không import mô-đun nào của khung.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

Actor = Literal["session", "steward", "human"]
# Thứ tự = chặt dần; trùng `xt_merge_actor.ACTORS` (test giữ hai bộ khớp nhau).
ACTORS: Final[tuple[Actor, ...]] = ("session", "steward", "human")


def actor_from(value: str) -> Actor:
    """Chuỗi khoá `merge_actor` đã chuẩn hoá (`xt_merge_actor.effective`) → `Actor`. Giá trị lạ là lỗi lập trình ở nơi
    gọi (chuẩn hoá đã đổi giá trị lạ thành `human`), nên văng `ValueError` thay vì tự đoán."""
    for actor in ACTORS:
        if actor == value:
            return actor
    raise ValueError(f"merge_actor chưa chuẩn hoá: {value!r}")


@dataclass(frozen=True)
class ActorFacts:
    """Dữ kiện `merge_actor` của một PR, đọc xong trước khi quyết.

    `actor`: khoá hiệu lực (chặt hơn giữa cây làm việc và nhánh đích). `steward_workflow`: repo có workflow chạy
    `pr steward --apply`; chỉ có nghĩa khi `actor` là `steward` (nơi gọi chỉ đọc tệp workflow khi đó), nên với bên merge
    khác phải là False."""

    actor: Actor
    steward_workflow: bool = False

    def __post_init__(self) -> None:
        actor_from(self.actor)
        if self.steward_workflow and self.actor != "steward":
            raise ValueError("steward_workflow chỉ đặt khi merge_actor là steward")
