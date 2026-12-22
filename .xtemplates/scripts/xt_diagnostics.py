"""Khối chẩn đoán máy đọc cho `--json` của static-check, merge-check, loop status/next (T-5420).

Mở rộng JSON đã có, không đổi trường cũ, chữ in thường hay mã thoát: tài liệu JSON thêm khoá `diagnostics` =
`{schema, ok, errors, truncated, omitted}`. Mỗi lỗi có đủ bảy trường cố định: `code` (danh sách đóng `CODES`), `kind`,
`path`, `expected`, `actual`, `next`, `retryable`, cộng `rule` (mã luật của loại kiểm, rỗng khi không có).

- `expected`/`actual`/`path`/`next` đi qua bộ che của `xt.py` (`redact_feedback`: token, mật khẩu, thông tin đăng nhập
  trong URL, tên người dùng trong đường dẫn home) trên CẢ chuỗi rồi mới cắt, bỏ ký tự điều khiển và surrogate lẻ.
- Giới hạn: tối đa `MAX_ERRORS` lỗi, mỗi trường `MAX_FIELD` ký tự, cả khối `MAX_BYTES` byte UTF-8; vượt → `truncated`
  true và `omitted` = số lỗi bị bỏ.
- Backend mất kết nối (gh hết giờ, lỗi mạng, HTTP 5xx/429) có mã riêng `XT-BACKEND-UNAVAILABLE`, `retryable` true.
  Thử lại được không bao giờ biến thành cho phép: lỗi đọc PR vẫn thoát 2, verdict không phải `merge`.

Đường lỗi của `merge-check --json` (thoát 2) in đúng dạng guard tự dựng khi không đọc được kết quả (`verdict` "lỗi",
`reasons` cố định) cộng khối chẩn đoán, nên quyết định và lời báo của guard không đổi. Mô-đun tuỳ chọn: bộ cài thiếu thì
JSON giữ như trước T-5420.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

SCHEMA = "xt.diagnostics/1"
MAX_ERRORS = 50
MAX_FIELD = 300
MAX_BYTES = 16384
# Dạng guard tự dựng khi `merge-check --json` không ra JSON (`.claude/hooks/guard.py` `merge_check`): giữ nguyên chữ.
GUARD_FAIL = {"verdict": "lỗi", "reasons": ["merge-check không chạy được"]}

Clean = Callable[[str], str]


@dataclass(frozen=True)
class Code:
    kind: str
    retryable: bool
    next: str


CODES: Mapping[str, Code] = MappingProxyType(
    {
        "XT-BACKEND-UNAVAILABLE": Code("backend", True, "kiểm mạng/đăng nhập gh rồi chạy lại, hoặc dùng --pr-json"),
        "XT-BACKEND-MISSING": Code("backend", False, "cài và đăng nhập gh, hoặc dùng --pr-json"),
        "XT-BACKEND-REJECTED": Code("backend", False, "kiểm số PR/nhánh và quyền của gh rồi chạy lại"),
        "XT-INPUT-INVALID": Code("input", False, "sửa dữ liệu vào rồi chạy lại"),
        "XT-CHECK-FINDING": Code("check", False, "sửa chỗ vi phạm rồi chạy lại static-check"),
        "XT-CHECK-USAGE": Code("usage", False, "sửa loại/đường dẫn/--opt rồi chạy lại"),
        "XT-CHECK-INTERNAL": Code("internal", False, "báo lỗi cho khung kèm tệp tái hiện"),
        "XT-CHECK-UNAVAILABLE": Code("install", False, "cài lại khung (gói xt_checks, ADR-0099)"),
        "XT-POLICY-WAIT": Code("policy", True, "chờ rồi chạy lại merge-check"),
        "XT-POLICY-DENIED": Code("policy", False, "làm theo `next` của merge-check"),
        "XT-LOOP-VERIFY": Code("loop", True, "chạy lại Gate qua loop record"),
        "XT-LOOP-BUDGET": Code("loop", False, "bàn giao hoặc nới ngân sách vòng có lý do"),
        "XT-LOOP-BLOCKED": Code("loop", False, "đọc reason, gỡ chặn (loop unblock) hoặc báo người"),
        "XT-PLAN-INVALID": Code("plan", False, "sửa PLAN rồi chạy lại"),
    }
)
LOOP_OK = frozenset({"continue", "done", "inactive"})
LOOP_CODES = {"verify": "XT-LOOP-VERIFY", "budget": "XT-LOOP-BUDGET"}  # verdict khác (cả lạ) → XT-LOOP-BLOCKED
# Chữ ký lỗi mạng trong stderr của gh: không tới được máy chủ hoặc máy chủ quá tải — không phải "không có/không cho".
# Có ranh giới từ tính cả gạch nối ("runtime out", "HTTP 5000", "fix-timeout-xyz" không khớp) và chỉ áp lên phần stderr
# (`GH_STDERR_RE`), không áp lên lời của xt.py.
NETWORK_RE = re.compile(
    r"(?i)(?<![\w-])(?:error connecting|could not resolve|connection (?:refused|reset|timed out)|network is unreachable|"
    r"timed? ?out|tls handshake|temporary failure|no such host|HTTP (?:5\d\d|429)|rate limit|unexpected EOF)(?![\w-])"
)
# PrInputError của xt.py ghép `gh <lệnh> lỗi: <stderr>`; tách ở "lỗi:" đầu tiên sau lệnh.
GH_STDERR_RE = re.compile(r"^gh .+? lỗi: (?P<stderr>.*)$", re.DOTALL)


def _visible(ch: str) -> str:
    return ch if ch.isprintable() else "?"  # surrogate lẻ, ký tự điều khiển, xuống dòng: không in được nguyên dạng


def scrub(value: Any, clean: Clean) -> str:
    """Chuỗi đã che bí mật, chỉ ký tự in được, dài ≤ `MAX_FIELD`. Che trên cả chuỗi trước khi cắt: bí mật vắt qua chỗ cắt
    không lộ nửa đầu. Không phải chuỗi → JSON gọn (khoá sắp xếp); None → ''."""
    if value is None:
        return ""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    text = "".join(_visible(ch) for ch in clean(text))
    return text if len(text) <= MAX_FIELD else text[: MAX_FIELD - 1] + "…"


def diag(code: str, path: str, expected: Any, actual: Any, next_step: str = "", rule: str = "") -> dict[str, Any]:
    """Một lỗi chưa che (che ở `envelope`). Mã ngoài `CODES` là lỗi lập trình → ValueError, không tự đặt mã mới."""
    if code not in CODES:
        raise ValueError(f"mã chẩn đoán lạ: {code}")
    spec = CODES[code]
    return {
        "code": code,
        "kind": spec.kind,
        "rule": rule,
        "path": path,
        "expected": expected,
        "actual": actual,
        "next": next_step or spec.next,
        "retryable": spec.retryable,
    }


def _clean_item(item: Mapping[str, Any], clean: Clean) -> dict[str, Any]:
    text = ("rule", "path", "expected", "actual", "next")
    return {**item, **{key: scrub(item[key], clean) for key in text}}


def envelope(items: Iterable[Mapping[str, Any]], clean: Clean) -> dict[str, Any]:
    """Khối `diagnostics`: lỗi đã che, theo thứ tự đến; dừng ở `MAX_ERRORS` lỗi hoặc khi khối vượt `MAX_BYTES`."""
    every = list(items)
    kept: list[dict[str, Any]] = []
    size = (
        len(json.dumps(head(every, [], 0), ensure_ascii=False).encode("utf-8")) + 16
    )  # `truncated`/`omitted` đổi độ dài
    for item in every[:MAX_ERRORS]:
        cleaned = _clean_item(item, clean)
        cost = len(json.dumps(cleaned, ensure_ascii=False).encode("utf-8")) + 2  # dấu phẩy và khoảng trắng
        if size + cost > MAX_BYTES:
            break
        kept.append(cleaned)
        size += cost
    return head(every, kept, len(every) - len(kept))


def head(every: list[Any], kept: list[dict[str, Any]], omitted: int) -> dict[str, Any]:
    return {"schema": SCHEMA, "ok": not every, "errors": kept, "truncated": omitted > 0, "omitted": omitted}


def failure(code: str, path: str, expected: Any, actual: Any, clean: Clean) -> dict[str, Any]:
    """Tài liệu JSON của đường lỗi (thoát 2) cho lệnh không có trường riêng khi hỏng: chỉ khối `diagnostics`."""
    return {"diagnostics": envelope([diag(code, path, expected, actual)], clean)}


def findings(found: Iterable[Mapping[str, Any]], clean: Clean) -> dict[str, Any]:
    """`static-check`: mỗi phát hiện (`Finding.as_dict`) một lỗi `XT-CHECK-FINDING`, `rule` = mã của loại kiểm."""
    return envelope(
        (
            diag(
                "XT-CHECK-FINDING",
                f"{f['path']}:{f['line']}",
                f"không vi phạm {f['code']}",
                f["message"],
                rule=f["code"],
            )
            for f in found
        ),
        clean,
    )


def backend_code(exc: BaseException, via_backend: bool) -> str:
    """Mã của lỗi đọc PR: dữ liệu tự cấp (`--pr-json`) → input; gh hết giờ/lỗi mạng → thử lại được; gh không chạy được →
    thiếu công cụ; gh trả lời mà từ chối (404, quyền, không có PR) → không thử lại."""
    if not via_backend:
        return "XT-INPUT-INVALID"
    cause = exc.__cause__
    gh = GH_STDERR_RE.match(str(exc))
    if isinstance(cause, (subprocess.TimeoutExpired, TimeoutError, ConnectionError)) or (
        gh is not None and NETWORK_RE.search(gh["stderr"])
    ):
        return "XT-BACKEND-UNAVAILABLE"
    return "XT-BACKEND-MISSING" if isinstance(cause, OSError) else "XT-BACKEND-REJECTED"


def merge_failure(exc: BaseException, pr: str, via_backend: bool, clean: Clean) -> dict[str, Any]:
    """`merge-check --json` không đọc được PR: dạng lỗi của guard + chẩn đoán. Verdict không bao giờ là `merge`."""
    item = diag(backend_code(exc, via_backend), f"pr:{pr or 'nhánh hiện tại'}", "JSON của PR đọc được", str(exc))
    return {**GUARD_FAIL, "diagnostics": envelope([item], clean)}


def merge(d: Mapping[str, Any], clean: Clean) -> dict[str, Any]:
    """`merge-check`: verdict `merge` → không lỗi; `wait` → chờ được; verdict khác (cả lạ) → từ chối, theo `next`."""
    verdict = str(d.get("verdict"))
    if verdict == "merge":
        return envelope([], clean)
    code = "XT-POLICY-WAIT" if verdict == "wait" else "XT-POLICY-DENIED"
    why = "; ".join(str(r) for r in d.get("reasons") or [])
    item = diag(code, f"pr:{d.get('pr', '')}", "verdict merge", f"verdict {verdict}: {why}", str(d.get("next") or ""))
    return envelope([item], clean)


def plan_problems(out: Mapping[str, Any], plan: str) -> list[dict[str, Any]]:
    """Chu trình `sau:`, `sau:` trỏ ID lạ, ghi chú không đọc được của PLAN (`loop status/next --json`)."""
    items = [
        diag("XT-PLAN-INVALID", f"{plan}#{t}", "không có chu trình sau:", "nằm trên chu trình") for t in out["cycles"]
    ]
    items += [
        diag("XT-PLAN-INVALID", f"{plan}#{t}", "sau: trỏ task có trong PLAN", ids)
        for t, ids in out["unknown_after"].items()
    ]
    items += [
        diag("XT-PLAN-INVALID", f"{plan}#{t}", "ghi chú sau:/files:/topo:/exec: đọc được", bad)
        for t, bad in out["bad_links"].items()
    ]
    return items


def loop_status(v: Mapping[str, Any], out: Mapping[str, Any], plan: str, clean: Clean) -> dict[str, Any]:
    """`loop status --json`: verdict không phải tiến/xong/tắt → một lỗi; cộng lỗi cấu trúc PLAN."""
    verdict = str(v.get("verdict"))
    items = [] if verdict in LOOP_OK else [loop_item(verdict, v, plan)]
    return envelope(items + plan_problems(out, plan), clean)


def loop_item(verdict: str, v: Mapping[str, Any], plan: str) -> dict[str, Any]:
    path = f"{plan}#{v['task']}" if v.get("task") else plan
    code = LOOP_CODES.get(verdict, "XT-LOOP-BLOCKED")
    return diag(code, path, "verdict continue|done", f"verdict {verdict}: {v.get('reason', '')}")


def loop_next(out: Mapping[str, Any], plan: str, clean: Clean) -> dict[str, Any]:
    """`loop next --json`: lỗi cấu trúc PLAN (task bị giữ vì thiết kế không phải lỗi — đã có ở `design_hold`)."""
    return envelope(plan_problems(out, plan), clean)
