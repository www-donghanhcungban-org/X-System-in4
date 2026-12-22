"""Nguồn ghi sổ lát (SPEC-slice-ledger §2.3): `requirement` (`loop init`), `task_green` (`loop record`), `pr`/`merged`
(`pr next`), `artefact`/`deployed` (receipt `deploy`), `incident` (`incident check`). Lệnh có sẵn gọi vào đây; số đo không
chặn luồng — không có lát thì bỏ qua (như `pr reviewed`), lỗi ghi → cảnh báo stderr; mã thoát của lệnh giữ nguyên. Ghi qua `slice_append` của `xt`
(chỉ nối thêm, `redact()` từng giá trị, không ghi xuyên liên kết)."""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

Doc = dict[str, Any]
COST_ID_RE = re.compile(r"[A-Za-z0-9._-]{1,64}")
COST_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
LAYERS = ("cr", "cw5", "cw1h", "rs")  # lớp loại trừ nhau ngoài `in`/`out` (SPEC-slice-ledger §2.6)
COST_KEYS = ("id", "usd", "in", "out", *LAYERS, "provider", "plan") + (
    "price_in",
    "price_out",
    "price_cr",
    "price_cw5",
    "price_cw1h",
    "price_rs",
    "source",
    "as_of",
    "partial",
)
COST_PRICE_KEYS = {
    "price_in": "usd_per_mtok_in",
    "price_out": "usd_per_mtok_out",
    "price_cr": "usd_per_mtok_cache_read",
    "price_cw5": "usd_per_mtok_cache_write_5m",
    "price_cw1h": "usd_per_mtok_cache_write_1h",
    "price_rs": "usd_per_mtok_reasoning",
    "source": "source",
    "as_of": "as_of",
}
TEXT_KEYS = ("provider", "plan")
SEVERITY_RE = re.compile(r"^\|\s*Mức\s*\|\s*SEV\s*([1-4])\s*\|", re.I | re.M)  # hàng `Mức` của mẫu POST-MORTEM


def append(core: ModuleType, base: Path, sid: str | None, kind: str, source: str, ref: str, data: Doc) -> None:
    """Một sự kiện vào sổ của lát `sid`. Không có lát (ngoài vòng autopilot) → bỏ qua im như `pr reviewed`: lệnh chạy
    ngoài vòng không phải lỗi; lỗi ghi → cảnh báo stderr, không ném."""
    if sid and not core.slice_append(base, sid, kind, source, ref, data):
        print(f"⚠ không ghi được sự kiện `{kind}` {ref} vào sổ lát {sid} (lỗi ghi)", file=sys.stderr)


def write_cost(core: ModuleType, base: Path, sid: str | None, source: str, cost: tuple[str, Doc]) -> None:
    """Sự kiện `cost` vào sổ lát; không có lát hay lỗi ghi → cảnh báo stderr (số đo không chặn luồng, nhưng không im lặng)."""
    if not sid or not core.slice_append(base, sid, "cost", source, cost[0], cost[1]):
        print(f"⚠ không ghi được chi phí {cost[0]} vào sổ lát (không có lát của task, hoặc lỗi ghi)", file=sys.stderr)


def evidence_stamp(core: ModuleType, base: Path, task: str) -> tuple[int, int] | None:
    """(inode, mtime ns) của bằng chứng task, chụp trước `loop record`: `write_atomic` thay tệp bằng tệp mới nên stamp đổi
    ⇔ Gate đã chạy và ghi bằng chứng ở lượt này (so mtime với đồng hồ thì sai: đồng hồ tệp của kernel là đồng hồ thô)."""
    try:
        st = (core.state_dir(base) / "evidence" / f"{task}.json").stat()
    except (OSError, ValueError):
        return None
    return st.st_ino, st.st_mtime_ns


def record_cost(
    core: ModuleType, base: Path, task: str, cost: tuple[str, Doc], code: int | None, before: tuple[int, int] | None
) -> None:
    """`loop record --cost` (SPEC-slice-ledger §2.3, T-5011): sự kiện `cost` vào lát của task kèm kết cục của lượt —
    `outcome` `green`/`red` (Gate đã chạy), `refused` (từ chối trước Gate, không có bằng chứng mới), `cancelled` (lượt bị
    ngắt, không có mã thoát) — và `exit_code` (null khi bị ngắt)."""
    plan = (core.read_state(base) or {}).get("plan")
    sid = core.slice_of(base / plan, task) if isinstance(plan, str) and plan else None
    ran = evidence_stamp(core, base, task) != before
    outcome = "cancelled" if code is None else "refused" if not ran else "green" if code == 0 else "red"
    write_cost(core, base, sid, "loop record", (cost[0], {**cost[1], "outcome": outcome, "exit_code": code}))


def _event(line: str) -> Doc | None:
    try:
        ev = json.loads(line)
    except (ValueError, RecursionError):  # JSON lồng quá sâu ném RecursionError, không phải ValueError
        return None
    ok = isinstance(ev, dict) and all(isinstance(ev.get(k), str) for k in ("slice", "kind", "ref"))
    return ev if ok and isinstance(ev.get("data"), dict) else None


def events(core: ModuleType, base: Path) -> list[Doc]:
    """Sự kiện đọc được của mọi sổ lát (dòng hay tệp hỏng bỏ qua) — để không ghi trùng và tìm lát của PR/bản dựng."""
    folder = core.state_dir(base) / core.SLICES_SUBDIR
    out: list[Doc] = []
    for path in sorted(folder.glob("*.jsonl")) if folder.is_dir() else []:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, ValueError):
            continue
        out += [ev for ev in map(_event, lines) if ev is not None]
    return out


def task_green(core: ModuleType, base: Path, st: Doc, ev: Doc) -> None:
    """`loop record` xanh đúng Gate của task trong PLAN → sự kiện `task_green` cho lát của task."""
    plan = st.get("plan")
    if isinstance(plan, str) and plan:
        sid = core.slice_of(base / plan, str(ev["task"]))
        data = {"head": ev["head"], "cmd_sha256": ev["cmd_sha256"]}
        core.slice_append(base, sid, "task_green", "loop record", str(ev["task"]), data)


def on_init(core: ModuleType, base: Path, plan: str) -> None:
    """`loop init`: mỗi lát còn task mở một sự kiện `requirement` (lát đã có thì thôi). `text` = tiêu đề `### ` của lát;
    task đứng trước mọi tiêu đề là một lát, `text` = tiêu đề task (bỏ phần Gate)."""
    path = base / plan
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        lines = []
    heading, todo = "", dict[str, str]()
    for line in lines:
        if line.startswith("### "):
            heading = line[4:].strip()
        elif (m := core.TASK_RE.match(line)) and m["state"] == " ":
            gate = core.GATE_RE.search(m["rest"])
            title = (m["rest"][: gate.start()] if gate else m["rest"]).strip(" —-")
            todo.setdefault(core.slice_of(path, m["id"]), heading or title)
    known = {ev["slice"] for ev in events(core, base) if ev["kind"] == "requirement"}
    for sid, text in todo.items():
        if sid not in known:
            append(core, base, sid, "requirement", "loop init", sid, {"text": text})


def pr_slice(core: ModuleType, base: Path, n: str) -> str | None:
    """Lát của PR `n`: lát của sự kiện `pr` đầu tiên (theo `ref`), không thì của sự kiện đầu của PR, không thì lát của task
    có bằng chứng mới nhất. Không lấy sự kiện cuối: làm tiếp lát kế khi PR chờ (LOOP-DESIGN-029) sẽ kéo PR sang lát mới."""
    mine = [ev for ev in events(core, base) if ev["ref"] == n and ev["kind"] in ("pr", "review", "merged")]
    first = next((ev for ev in mine if ev["kind"] == "pr"), mine[0] if mine else None)
    if first:
        return str(first["slice"])
    current: str | None = core.current_slice(base)
    return current


def on_pr(core: ModuleType, base: Path, pr: Doc, d: Doc) -> None:
    """`pr next`: sự kiện `pr` lần đầu thấy PR rồi mỗi lần verdict hay `mergeable` đổi (`mergeable` nuôi
    `ever_conflicted_pr_rate`); `merged` một lần khi PR đã merge. Lát = `pr_slice` (lát của sự kiện `pr` đầu của PR)."""
    n = str(d.get("pr") or pr.get("number") or "")
    if not n:
        return
    mine = [ev for ev in events(core, base) if ev["ref"] == n and ev["kind"] in ("pr", "review", "merged")]
    sid = pr_slice(core, base, n)
    data = {"verdict": d.get("verdict"), "head": str(d.get("head") or ""), "mergeable": pr.get("mergeable")}
    last = next((ev["data"] for ev in reversed(mine) if ev["kind"] == "pr"), None)
    if last is None or (last.get("verdict"), last.get("mergeable")) != (data["verdict"], data["mergeable"]):
        append(core, base, sid, "pr", "pr next", n, data)
    if pr.get("state") == "MERGED" and not any(ev["kind"] == "merged" for ev in mine):
        commit = pr.get("mergeCommit")
        sha = commit.get("oid") if isinstance(commit, dict) else None
        append(core, base, sid, "merged", "pr next", n, {"merge_sha": sha if isinstance(sha, str) else None})


def _serving(core: ModuleType, base: Path, receipt: Doc) -> bool:
    """Biên nhận là bản `current` của môi trường trong sổ: lần cài vào canary (bản cũ vẫn là `current`) chưa phải phát
    hành, lần thăng cấp mới là (SPEC-l4-canary §2.3 bước 4, AUD-HAR-769)."""
    current = core.read_deploy_ledger(base)["envs"].get(receipt.get("env"), {}).get("current") or {}
    return bool(current.get("finished") == receipt.get("finished") and current.get("subject") == receipt.get("subject"))


def on_deploy(core: ModuleType, base: Path, receipt: Doc) -> None:
    """Receipt `deploy`: `artefact` khi lệnh triển khai đã chạy (quay lui chủ động không phải bản mới; cùng digest cùng
    lát không ghi lại), `deployed` khi bản phục vụ khớp. Lát = lát có `merged` trùng HEAD của bản dựng, không thì lát của
    task có bằng chứng mới nhất."""
    subject = receipt.get("subject") or {}
    digest = str(subject.get("digest") or "")
    if receipt.get("deploy") is None or not digest:
        return
    evs = events(core, base)
    merged = [
        ev["slice"] for ev in evs if ev["kind"] == "merged" and ev["data"].get("merge_sha") == subject.get("head")
    ]
    sid = merged[-1] if merged else core.current_slice(base)
    if not any(ev["kind"] == "artefact" and ev["ref"] == digest and ev["slice"] == sid for ev in evs):
        name = ", ".join(str(a.get("path")) for a in receipt.get("artifacts") or [])
        append(core, base, sid, "artefact", "deploy", digest, {"name": name})
    if receipt.get("result") == "deployed" and _serving(core, base, receipt):
        where = f"{core.DEPLOY_LEDGER}@{receipt.get('finished')}"
        append(core, base, sid, "deployed", "deploy", str(receipt.get("env")), {"digest": digest, "receipt": where})


def on_incident(core: ModuleType, base: Path, ref: str, text: str, introduced_by: int | None = None) -> None:
    """`incident check`: một sự kiện `incident` mỗi post-mortem; `severity` từ hàng `Mức` của mẫu. `introduced_by` = số PR
    gây lỗi khai bằng `--introduced-by` (chuỗi, cùng dạng `ref` của `merged`); không khai → null. Không suy từ văn bản
    post-mortem: mẫu chỉ có SHA tự do ở dòng thời gian, không đủ tin cậy để gán PR. Sổ chỉ nối thêm và mỗi post-mortem
    một sự kiện: đã ghi rồi thì không ghi lại, khai PR muộn chỉ được cảnh báo."""
    m = SEVERITY_RE.search(text)
    if not m:
        print(f"⚠ {ref}: thiếu mức SEV1…SEV4 ở hàng `Mức` — không ghi sự cố vào sổ lát", file=sys.stderr)
        return
    pr = None if introduced_by is None else str(introduced_by)
    old = [
        ev["data"].get("introduced_by") for ev in events(core, base) if ev["kind"] == "incident" and ev["ref"] == ref
    ]
    if old:
        if pr is not None and pr not in old:
            print(f"⚠ {ref}: sự cố đã ghi sổ lát trước đó — không ghi lại PR gây lỗi #{pr}", file=sys.stderr)
        return
    data = {"severity": f"sev{m[1]}", "introduced_by": pr}
    append(core, base, core.current_slice(base), "incident", "incident check", ref, data)


def _cost_pairs(spec: str) -> dict[str, str]:
    pairs: dict[str, str] = {}
    for part in spec.split(","):
        key, sep, val = part.partition("=")
        key, val = key.strip(), val.strip()
        if not sep or key not in COST_KEYS or key in pairs or not val:
            raise ValueError(f"khoá không hợp lệ hay lặp: {part.strip()!r} (khoá: {', '.join(COST_KEYS)})")
        pairs[key] = val
    return pairs


def _cost_amount(pairs: dict[str, str], key: str) -> float:
    try:
        n = float(pairs[key])
    except ValueError:
        n = math.nan
    if not math.isfinite(n) or n < 0:
        raise ValueError(f"`{key}` phải là số hữu hạn ≥ 0 ({pairs[key]!r})")
    return int(n) if n.is_integer() else n


def _cost_price(pairs: dict[str, str]) -> Doc:
    price: Doc = {}
    for key, name in COST_PRICE_KEYS.items():
        if key in pairs:
            price[name] = _cost_amount(pairs, key) if key.startswith("price_") else pairs[key]
    if "as_of" in pairs and not COST_DATE_RE.fullmatch(pairs["as_of"]):
        raise ValueError(f"`as_of` phải dạng YYYY-MM-DD ({pairs['as_of']!r})")
    return price


def parse_cost(spec: str) -> tuple[str, Doc]:
    """`--cost` (SPEC-slice-ledger §2.3, §2.6) → (cost_id, data). `id=…,usd=<số>` hoặc `id=…,in=…,out=…` kèm tuỳ chọn lớp
    `cr`/`cw5`/`cw1h`/`rs` (số đã chuẩn hoá), giá theo lớp, `provider`, `plan`. Thiếu một phần giá vẫn ghi (số đo báo
    `unpriced`, không đoán giá). Sai → ValueError."""
    pairs = _cost_pairs(spec)
    cost_id, partial = pairs.get("id", ""), pairs.pop("partial", "0")  # partial=1: số chỉ là một phần của lượt (T-5011)
    if not COST_ID_RE.fullmatch(cost_id) or partial not in ("0", "1"):
        raise ValueError("cần id=<định danh duy nhất, chữ-số . _ ->; partial chỉ nhận 0 hoặc 1")
    flag: Doc = {"partial": True} if partial == "1" else {}
    if "usd" in pairs:
        if len(pairs) > 2:
            raise ValueError("`usd` không đi cùng token hay giá")
        return cost_id, {"usd": _cost_amount(pairs, "usd"), **flag}
    if "in" not in pairs or "out" not in pairs:
        raise ValueError("cần usd=… hoặc cả in=… và out=…")
    tokens = {k: _cost_amount(pairs, k) for k in ("in", "out", *LAYERS) if k in pairs}
    data: Doc = {"tokens": tokens, **{k: pairs[k] for k in TEXT_KEYS if k in pairs}, **flag}
    if price := _cost_price(pairs):
        data["price"] = price
    return cost_id, data


def _count(raw: Any, key: str) -> int:
    value = raw.get(key) if isinstance(raw, dict) else None
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0


def _anthropic_usage(raw: Doc) -> Doc | None:
    """Token vào của Anthropic không gồm cache; `rs` để trống (thinking chưa xác minh, §2.6)."""
    created = raw.get("cache_creation")
    if _count(raw, "cache_creation_input_tokens") and not isinstance(created, dict):
        return None  # có ghi cache mà không rõ TTL: không đoán
    return {
        "in": _count(raw, "input_tokens"),
        "out": _count(raw, "output_tokens"),
        "cr": _count(raw, "cache_read_input_tokens"),
        "cw5": _count(created, "ephemeral_5m_input_tokens"),
        "cw1h": _count(created, "ephemeral_1h_input_tokens"),
    }


def _openai_usage(raw: Doc) -> Doc | None:
    """`input_tokens` gồm đọc và ghi cache, `output_tokens` gồm reasoning. Ghi cache theo TTL 30 phút/12 giờ không khớp
    5 phút/1 giờ → `unknown` cả sự kiện, không đoán (§2.6)."""
    details, out_details = raw.get("input_tokens_details"), raw.get("output_tokens_details")
    writes = details.get("cache_write_tokens_details") if isinstance(details, dict) else None
    if _count(writes, "ttl_30m_tokens") or _count(writes, "ttl_12h_tokens"):
        return None
    cached, reasoning = _count(details, "cached_tokens"), _count(out_details, "reasoning_tokens")
    plain, out = _count(raw, "input_tokens") - cached, _count(raw, "output_tokens") - reasoning
    if plain < 0 or out < 0:
        return None  # trường con lớn hơn tổng chứa nó: số thô không nhất quán
    return {"in": plain, "out": out, "cr": cached, "rs": reasoning}


def normalize_usage(provider: str, raw: Doc) -> Doc | None:
    """Usage thô của nhà cung cấp → lớp loại trừ nhau (bảng §2.6); nhà chưa xác minh hay số không nhất quán → None
    (`unknown`)."""
    convert = {"anthropic": _anthropic_usage, "openai": _openai_usage}.get(provider.lower())
    return convert(raw) if convert else None
