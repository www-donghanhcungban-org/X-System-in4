"""Trần reviewer của ADR-0110 (T-5071) theo ADR-0132: effort không quá `xhigh`, không dùng model bậc cao nhất (frontier);
reviewer chuẩn là model bậc ngay dưới frontier của từng nhà cung cấp (Opus, `gpt-6.2-sol`) ở effort `high` hoặc `xhigh`.
Chỉ stdlib; `xt.py` gọi vào đây để không tăng dòng. Dấu review cũ ở effort `max` không bị đọc lại ở đây."""

from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional

EFFORT_ORDER = ("low", "medium", "high", "xhigh", "max")
EFFORT_CEILING = "xhigh"  # ADR-0132 (D-733) nâng từ `high` của ADR-0110
REVIEW_EFFORTS = ("high", "xhigh")  # effort của reviewer ở trần: cả hai đều hợp lệ
ENV_KEY = "CLAUDE_CODE_EFFORT_LEVEL"


def over_ceiling(effort: Optional[str]) -> bool:
    """Effort khai có vượt trần không; giá trị lạ (không thuộc bậc nào) coi như không vượt — nơi khác đã từ chối."""
    return effort in EFFORT_ORDER and EFFORT_ORDER.index(str(effort)) > EFFORT_ORDER.index(EFFORT_CEILING)


def config_error(keys: Mapping[str, str]) -> Optional[str]:
    """`reviewer_effort` ở xt.yaml vượt trần ADR-0110 thì `ci-check` từ chối, khớp `pr reviewed --clean` (AUD-HAR-611)."""
    effort = keys.get("reviewer_effort")
    if over_ceiling(effort):
        return f"xt.yaml: reviewer_effort '{effort}' vượt trần '{EFFORT_CEILING}' (ADR-0110, D-623)"
    return None


def ranks(table: Any) -> tuple[Dict[str, int], Dict[str, int]]:
    """(bậc của họ, bậc đỉnh của nhà cung cấp của họ) từ bảng `xt_tiers.Tiers` (`by_alias`, `by_id`, `vendor`). Đỉnh tính
    theo **từng nhà cung cấp**, không lấy max chung của bảng (AUD-HAR-728): thêm bậc cho một nhà không đẩy model của nhà
    khác lên trần; `xt_tiers.build` còn buộc mọi nhà khai đủ bậc."""
    tiers: Dict[str, int] = {**table.by_alias, **table.by_id}
    best: Dict[str, int] = {}
    for fam, rank in tiers.items():
        best[table.vendor.get(fam, fam)] = max(best.get(table.vendor.get(fam, fam), 0), rank)
    return tiers, {fam: best[table.vendor.get(fam, fam)] for fam in tiers}


def reviewer_ceiling_error(args: Any, table: Any, family: Callable[[str], Optional[str]]) -> Optional[str]:
    """Lỗi khi review **sạch** vượt trần ADR-0110; None = nhận. Gọi sau khi `args` đã điền model/effort từ cấu hình.
    `table` là bảng bậc `xt_tiers.Tiers`. `--blocking`/`--inconclusive` không mở merge nên không bị chặn ở đây."""
    if not getattr(args, "clean", False):
        return None
    if over_ceiling(args.reviewer_effort):
        return (
            f"reviewer effort '{args.reviewer_effort}' vượt trần '{EFFORT_CEILING}' (ADR-0110, D-623) — chạy reviewer ở "
            f"effort {EFFORT_CEILING} hoặc thấp hơn; kết luận không chắc thì `pr reviewed --inconclusive`"
        )
    model = args.reviewer_model or ""
    if not ranks(table)[0]:  # bảng bậc rỗng (ADR-0134): không xác nhận được reviewer có ở bậc cao nhất → từ chối
        return "bảng bậc model rỗng (thiếu, hỏng, lệch băm ghim, thiếu bậc, họ trùng hoặc không mục hợp lệ — ADR-0134): không kiểm được trần reviewer; `pr reviewed --inconclusive` hoặc cài lại khung"
    if model == "tier:top" or is_top_model(model, table, family):
        return f"reviewer '{model}' ở bậc cao nhất — ADR-0110 (D-623) không dùng bậc cao nhất cho reviewer"
    return None


def at_ceiling(model: Optional[str], effort: Optional[str], table: Any, family: Callable[[str], Optional[str]]) -> bool:
    """Reviewer ở trần — model đúng bậc ngay dưới đỉnh **của nhà cung cấp của nó** (`top-1`: Opus, `gpt-6.2-sol`, mọi nhà
    cung cấp trong bảng, AUD-HAR-728), effort `high` hoặc `xhigh`, không phải bậc cao nhất — thì review sạch hợp lệ với mọi
    người viết (ADR-0131, ADR-0132). Bảng rỗng (ADR-0134) không có trần. Khai thấp hơn hay vượt trần không vào đây: luật
    năng lực cũ và `reviewer_ceiling_error` áp. Tên phải khớp danh sách đóng sinh từ bảng (`top1_name`), không chỉ chứa
    chữ của họ (AUD-HAR-714)."""
    name = model or ""
    return effort in REVIEW_EFFORTS and top1_name(name, table) and not is_top_model(name, table, family)


# Hậu tố người khai trung thực hay ghi sau ID: ngày (`-20261101`, `@20261101`, `-2026-11-01`), phiên bản (`-v1`, `-v1:0`),
# cửa sổ ngữ cảnh của Claude Code (`[1m]`). Không có trong danh sách thì tên không ở trần (AUD-HAR-714, D-611).
_SUFFIX_RE = re.compile(r"(?:[-_@ .](?:\d{8}|\d{4}-\d{2}-\d{2}))?(?:[-_ ]v\d+(?::\d+)?)?(?:\[\d+[km]\])?\Z")


def _forms(fam: str, ident: str) -> set[str]:
    """Dạng chuẩn (`_squash`) của các tên hợp lệ cho họ `fam` có ID `ident`: bí danh (`opus`), ID (`claude-opus-5-5`),
    bí danh kèm đoạn trước (`claude-opus`) hoặc đoạn sau (`Opus 5.5`) của ID. Họ khai bằng ID chỉ nhận ID."""
    pre, hit, post = ident.partition(fam)
    return {_squash(n) for n in (fam, ident, *((pre + fam, fam + post) if hit else ()))}


def top1_name(model: str, table: Any) -> bool:
    """Tên khớp đúng một model `top-1` của bảng (danh sách đóng, D-611): NFKC, hoa/thường, dấu phân cách, tiền tố đúng nhà
    cung cấp (`anthropic/…`, như AUD-HAR-727) và hậu tố ở `_SUFFIX_RE`. `magnum-opus-72b`, `claude-opus-4-1` không khớp."""
    tiers, tops = ranks(table)
    ids: Mapping[str, str] = getattr(table, "ids", {})
    head, _, tail = unicodedata.normalize("NFKC", model).strip().lower().rpartition("/")
    top1 = [fam for fam, rank in tiers.items() if rank == tops[fam] - 1]
    return any(
        marker in ("", table.vendor.get(f, f))
        and _squash(_SUFFIX_RE.sub("", rest, count=1)) in _forms(f, ids.get(f, f))
        for marker, rest in _readings(head, tail)
        for f in top1
    )  # `_SUFFIX_RE`: hậu tố dài nhất ở cuối (khớp sớm nhất của mẫu neo `\Z`)


# ID định tuyến Bedrock: vùng tuỳ chọn theo DANH SÁCH ĐÓNG rồi nhà cung cấp, nối bằng dấu chấm
# (`us.anthropic.claude-opus-5-5-v1:0`, `anthropic.claude-…`). Từ khác ở vị trí vùng (tên họ `haiku.`, `sonnet.`)
# không phải vùng: đoạn đầu khi đó là nhà cung cấp và phải đúng nhà cung cấp của họ (`openai.gpt-…` hợp lệ).
# Danh sách vùng chưa đối chiếu với tài liệu AWS hiện hành (chưa xác minh, rà độc lập 3.43.0 F2): thiếu tiền tố thật thì
# chỉ từ chối oan (khai tên chuẩn `claude-…` vẫn qua), không bao giờ nới tên.
_BEDROCK_RE = re.compile(r"(?:(?:us-gov|us|eu|apac|jp|au|ca|global)\.)?([a-z][a-z0-9-]*)\.")


def _readings(head: str, tail: str) -> list[tuple[str, str]]:
    """Các cách đọc (dấu nhà cung cấp, tên) của một ID (AUD-HAR-842): có `/` thì đoạn đường cuối trước tên là nhà cung
    cấp (`anthropic/…`, `openrouter/anthropic/…`) — đoạn rỗng (`openai//…`) không có cách đọc nào; không có `/` thì tên
    trần, và thêm cách đọc tiền tố Bedrock (vùng đóng + nhà cung cấp). Cách đọc thêm nhận cả tên khai qua bộ định tuyến
    vốn bị từ chối, nhưng tên sau tiền tố vẫn phải khớp danh sách đóng và nhà cung cấp phải đúng của họ."""
    if head:
        vendor = head.rpartition("/")[2]
        return [(vendor, tail)] if vendor else []
    bedrock = _BEDROCK_RE.match(tail)
    return [("", tail)] + ([(bedrock[1], tail[bedrock.end() :])] if bedrock else [])


def is_top_model(model: str, table: Any, family: Callable[[str], Optional[str]]) -> bool:
    """Model ở bậc đỉnh của nhà cung cấp của nó: họ nhận diện được ở bậc đó, hoặc tên chứa nguyên ID của một model ở đỉnh
    của nhà cung cấp nào đó (biến thể do người khai tự ghi như `gpt-6.2-astra-preview`, tiền tố nhà cung cấp, hậu tố ngày;
    AUD-HAR-604). Thiên về từ chối: tên lạ chứa ID bậc đỉnh cũng bị coi là bậc cao nhất — chỉ chặn thêm reviewer."""
    tiers, tops = ranks(table)
    tail = _squash(model.rsplit("/", 1)[-1])
    fam = family(model) or ""
    return (fam in tiers and tiers[fam] == tops[fam]) or any(m in tail for m in _top_marks(table))


def _top_marks(table: Any) -> set[str]:
    """Dấu đỉnh: dạng chuẩn của họ đỉnh và đoạn chữ riêng của nó (`_signature`), so với tên/ID bậc dưới **cùng nhà cung
    cấp** để phần chung (`acme` của `acme-xl`) không thành dấu (AUD-HAR-730). Bỏ dấu rỗng (AUD-HAR-740)."""
    tiers, tops = ranks(table)
    ids: Mapping[str, str] = getattr(table, "ids", {})
    vendor = table.vendor
    low = [(vendor.get(k, k), n) for k, v in tiers.items() if v != tops[k] for n in (k, ids.get(k, k))]
    marks = set()
    for k, v in tiers.items():
        if v == tops[k]:
            marks |= {_squash(k), _signature(k, [n for w, n in low if w == vendor.get(k, k)])}
    return marks - {""}


def _squash(name: str) -> str:
    """Chuẩn hoá NFKC rồi bỏ mọi ký tự không phải chữ/số: `GPT 6.2 Astra`, `gpt-6-2-astra`, `gpt_6.2_astra` và số toàn
    khổ `gpt-6.２-astra` cùng một dạng (AUD-HAR-604, AUD-HAR-610)."""
    return "".join(c for c in unicodedata.normalize("NFKC", name).lower() if c.isalnum())


def _signature(model_id: str, others: List[str]) -> str:
    """Đoạn chữ cuối (≥ 4 chữ cái) của ID model không có trong tên/ID nào ở `others` (bậc dưới cùng nhà cung cấp) —
    `astra` của `gpt-6.2-astra` — để tên viết tắt (`GPT Astra`, `astra-gpt-6.2`) vẫn bị nhận; ID một từ như `fable` thì
    chính nó. Rỗng nếu không có đoạn chữ riêng đủ dài (`acme-xl` cạnh `acme-l`, AUD-HAR-730; `zz-9`, AUD-HAR-740)."""
    low = [_squash(o) for o in others]
    runs = [r for r in re.findall(r"[a-z]+", unicodedata.normalize("NFKC", model_id).lower()) if len(r) >= 4]
    runs = [r for r in runs if not any(r in o for o in low)]
    return runs[-1] if runs else ""


def claude_families(table: Any) -> List[str]:
    """Bí danh họ Claude thật của bảng (nhà cung cấp `anthropic`), thứ tự bậc; bảng rỗng → [] (AUD-HAR-731)."""
    return [a for a in table.by_alias if table.vendor.get(a) == "anthropic"]


SETTINGS_FILES = ("settings.json", "settings.local.json")


def _settings_env(base: Path, name: str) -> Dict[str, Any]:
    try:
        env = json.loads((base / ".claude" / name).read_text(encoding="utf-8")).get("env")
    except (OSError, ValueError, AttributeError):
        return {}
    return env if isinstance(env, dict) else {}


def doctor_findings(
    finding: Callable[..., Any], base: Path, environ: Optional[Mapping[str, str]] = None, tiers_ok: bool = True
) -> List[Any]:
    """Cảnh báo khi `CLAUDE_CODE_EFFORT_LEVEL` (môi trường hoặc `env` của settings dự án) vượt trần: biến này đè
    frontmatter `effort: high` của hai vai reviewer; và khi bảng bậc `xt.py` nạp rỗng (`tiers_ok` False, ADR-0134).
    Fail-open: không đọc được thì bỏ qua."""
    environ = os.environ if environ is None else environ
    out = []
    if not tiers_ok:  # ADR-0134: bảng rỗng thì không reviewer nào vào được trần
        msg = (
            "model-tiers.json thiếu, hỏng, lệch băm ghim, có nhà thiếu bậc, họ trùng giữa các nhà hoặc không có mục hợp lệ"
            " — bảng bậc model rỗng, reviewer không vào được trần"
        )
        out.append(finding("orchestration", "warn", msg + " (ADR-0134, ADR-0114): cập nhật khung rồi `install.py`"))
    for where, value in (
        ("môi trường", environ.get(ENV_KEY)),
        *((f".claude/{n} env", _settings_env(base, n).get(ENV_KEY)) for n in SETTINGS_FILES),
    ):
        if isinstance(value, str) and over_ceiling(value.strip().lower()):
            msg = f"{ENV_KEY}={value} ({where}) vượt trần reviewer '{EFFORT_CEILING}' — biến này đè frontmatter hai vai reviewer"
            out.append(finding("orchestration", "warn", msg + " (ADR-0110, T-5071)"))
    return out
