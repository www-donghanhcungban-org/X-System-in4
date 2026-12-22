"""Bậc model tự nhận diện từ `framework/templates/harness/model-tiers.json`, ghim bằng băm (ADR-0134, D-735).

Một nguồn cho bậc của mọi nhà cung cấp: thêm nhà cung cấp hay model mới = sửa bảng JSON (vai → bậc → ID), `xt.py` suy
bậc, họ và nhà cung cấp từ đó, không còn dict khoá cứng trong mã. Hàng rào ADR-0114 giữ nguyên: bảng chỉ có hiệu lực khi
băm nội dung (`canonical`) khớp `PIN` đóng trong mã cổng, nên dự án đích sửa bảng của mình không nới được luật review.
Bảng thiếu, hỏng, lệch băm, có nhà cung cấp thiếu bậc, họ trùng giữa các nhà hay không có mục hợp lệ nào → `Tiers.ok`
là False và mọi bảng rỗng (fail-closed: reviewer không vào được trần, không họ nào có bậc). Đổi bảng thì chạy `python3 scripts/xt_tiers.py` lấy băm mới đặt vào `PIN`. Chỉ stdlib."""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
import zlib
from pathlib import Path
from typing import Any, NamedTuple

TABLE_REL = ("framework", "templates", "harness", "model-tiers.json")  # cạnh `scripts/` ở repo khung lẫn `.xtemplates/`
PIN = "217235e53d597f86796530b248217a094e363ca288d9855e06d7039bba98eccd"  # băm `canonical` của bảng đã duyệt; test buộc khớp bảng của khung


class Tiers(NamedTuple):
    by_alias: dict[str, int]  # họ khai bằng bí danh (`opus`) → bậc (1 = nhẹ nhất)
    by_id: dict[str, int]  # họ khai bằng ID đầy đủ (`gpt-6.2-sol`) → bậc
    vendor: dict[str, str]  # họ → nhà cung cấp
    ok: bool  # False: bảng thiếu/hỏng/lệch băm, nhà thiếu bậc, họ trùng hay không mục hợp lệ — các bảng trên rỗng
    ids: dict[str, str] = {}  # họ → ID đầy đủ (`opus` → `claude-opus-5-5`); trần reviewer khớp theo đó (AUD-HAR-714)


# Họ nhận ra bằng tên nhưng không có bậc trong bảng: chỉ để biết nhà cung cấp (khác nhà cung cấp → nhận, D-045).
NAME_VENDORS = {"mythos": "anthropic", "gpt": "openai", "codex": "openai", "gemini": "google", "gemma": "google"}
EMPTY = Tiers({}, {}, dict(NAME_VENDORS), False)


def _entries(doc: dict[str, Any]) -> list[tuple[str, str, int, str]]:
    """(nhà cung cấp, họ, bậc, ID) cho mọi mục bậc của bảng; họ là bí danh nếu có, không thì ID. Bậc đếm từ 1 theo
    thứ tự `tiers` của bảng (nhẹ → nặng). Mục hỏng bị bỏ qua."""
    order = doc.get("tiers")
    vendors = doc.get("vendors")
    if not isinstance(order, list) or not isinstance(vendors, dict):
        return []
    out = []
    for vendor, table in vendors.items():
        for rank, tier in enumerate(order, 1):
            item = table.get(tier) if isinstance(table, dict) else None
            ident = item.get("id") if isinstance(item, dict) else None
            alias = item.get("alias") if isinstance(item, dict) else None
            if isinstance(ident, str) and ident:
                out.append((str(vendor), str(alias) if isinstance(alias, str) and alias else ident, rank, ident))
    return out


def canonical(doc: dict[str, Any]) -> str:
    """Dạng chuẩn để băm: chỉ phần máy dùng (thứ tự bậc và, mỗi nhà cung cấp, họ/bậc/ID) — chữ ghi chú, giá, nguồn đổi
    không làm lệch băm."""
    order = doc.get("tiers") if isinstance(doc.get("tiers"), list) else []
    return json.dumps({"tiers": order, "entries": _entries(doc)}, sort_keys=True, ensure_ascii=True)


def digest(doc: dict[str, Any]) -> str:
    return hashlib.sha256(canonical(doc).encode("utf-8")).hexdigest()


def table_path(scripts_dir: Path) -> Path:
    return scripts_dir.parent.joinpath(*TABLE_REL)


def incomplete(doc: dict[str, Any], entries: list[tuple[str, str, int, str]]) -> list[str]:
    """Nhà cung cấp không khai đủ mọi bậc của `tiers` (AUD-HAR-728). Bậc đỉnh và `top-1` tính theo từng nhà cung cấp, nên
    nhà cung cấp thiếu bậc (thêm bậc mới chỉ cho một nhà, bỏ `top` của một nhà) làm model sai bậc thành trần reviewer."""
    if not entries:  # có mục thì `tiers` là danh sách và `vendors` là dict (`_entries`)
        return []
    if len({family for _name, family, _rank, _ident in entries}) != len(entries):  # họ trùng: nhà sau đè nhà trước
        return ["họ trùng"]
    have: dict[str, set[int]] = {str(name): set() for name in doc["vendors"]}
    for name, _family, rank, _ident in entries:
        have[name].add(rank)
    return [name for name, ranks in have.items() if len(ranks) != len(doc["tiers"])]


def build(doc: dict[str, Any]) -> Tiers:
    """Dựng bảng bậc từ `doc` (không kiểm băm); không mục hợp lệ nào (AUD-HAR-741), nhà cung cấp thiếu bậc hay họ trùng
    (AUD-HAR-728) → `EMPTY` (fail-closed)."""
    by_alias: dict[str, int] = {}
    by_id: dict[str, int] = {}
    ids: dict[str, str] = {}
    vendor = dict(NAME_VENDORS)
    entries = _entries(doc)
    if not entries or incomplete(doc, entries):
        return EMPTY
    for name, family, rank, ident in entries:
        (by_alias if family != ident else by_id)[family] = rank
        vendor[family] = name
        ids[family] = ident
    return Tiers(by_alias, by_id, vendor, True, ids)


def _read_table(scripts_dir: Path) -> str:
    """Chữ của bảng: tệp cạnh `scripts/`, hoặc mục `framework/templates/harness/model-tiers.json` khi `scripts_dir` là
    chính artefact `.pyz` (ADR-0097; `xt_pack` đóng gói bảng — AUD-HAR-734)."""
    if scripts_dir.is_file():
        with zipfile.ZipFile(scripts_dir) as z:
            return z.read("/".join(TABLE_REL)).decode("utf-8")
    return table_path(scripts_dir).read_text(encoding="utf-8")


def load(scripts_dir: Path, pin: str = PIN) -> Tiers:
    """Bảng bậc của khung cạnh `scripts_dir` (hoặc trong artefact `.pyz`); thiếu, hỏng hay băm khác `pin` → `EMPTY`."""
    try:
        doc = json.loads(_read_table(scripts_dir))
        return build(doc) if isinstance(doc, dict) and digest(doc) == pin else EMPTY
    except (
        OSError,
        ValueError,
        TypeError,
        RecursionError,
        KeyError,
        zipfile.BadZipFile,
        zlib.error,  # dữ liệu nén hỏng, phương thức nén lạ, mục mã hoá: như không có bảng (AUD-HAR-842)
        NotImplementedError,
        RuntimeError,
    ):  # JSON hợp lệ nhưng sai hình (mục `tiers` không băm được…)
        return EMPTY


def main() -> int:
    """In băm của bảng ở cạnh module này để đặt vào `PIN` khi đổi `model-tiers.json`."""
    doc = json.loads(table_path(Path(__file__).resolve().parent).read_text(encoding="utf-8"))
    print(digest(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
