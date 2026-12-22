"""Nhập usage thật từ transcript của host vào sổ lát (SPEC-slice-ledger §2.9, T-5502).

`report` đọc transcript phiên chính và subagent, gộp theo `message.id`, in tổng hợp; `ingest` ghi mỗi lần chạy agent đã
đóng × model × dải giá thành một sự kiện `cost` qua `xt.slice_append` (luỹ đẳng theo `cost_id`). Chỉ đọc trường số
(usage, model, effort, bản host), tên tool, độ dài kết quả tool và `T-NNNN` trích từ mô tả giao việc; không ghi, không in
nội dung hội thoại, đường dẫn hay ID phiên thô. Đọc theo dòng, không nạp cả tệp. Chỉ stdlib.

T-5508 (§2.10): sự kiện mang `run_ts` (thời điểm chạy thật từ `timestamp` của dòng) và `provenance.task`; lần chạy không có
mã task trong mô tả được gán theo nhánh/thư mục làm việc (chỉ trích mã `t<ID>`) rồi theo cửa sổ task của runs.jsonl.

T-5505: `report` thêm `reads` (đọc lặp cùng tệp trong một lần chạy, tách phân trang/sau sửa/sau Bash/lặp thật; chỉ đường
tương đối trong thư mục làm việc, tệp ngoài chỉ đếm) và `tool_output` (cỡ kết quả tool theo bậc); sự kiện sổ không đổi."""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import hashlib
import heapq
import json
import math
import posixpath
import re
import sys
import time
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # `xt`, `xt_slice` cạnh tệp này

import xt
import xt_slice

Doc = dict[str, Any]
LINE_CAP = 8 * 1024 * 1024  # dòng dài hơn bỏ, đếm `oversized_lines`
META_CAP = 1024 * 1024
SOURCE = "xt_cost_ingest"
LAYERS = ("in", "cr", "cw5", "cw1h", "out")
PRICE_KEYS = {
    "in": "usd_per_mtok_in",
    "cw5": "usd_per_mtok_cache_write_5m",
    "cw1h": "usd_per_mtok_cache_write_1h",
    "cr": "usd_per_mtok_cache_read",
    "out": "usd_per_mtok_out",
}
PRICE_ORDER = ("in", "cw5", "cw1h", "cr", "out")  # thứ tự năm số của mỗi dải trong bảng giá
REQUIRED_USAGE = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
TASK_RE = re.compile(r"\bT-[0-9]{3,5}\b")
WORKDIR_TASK_RE = re.compile(r"(?:^|[/_.-])[tT]-?([0-9]{3,5})(?=$|[/_.-])")  # nhánh `…-t<ID>`, worktree `t<ID>` (§2.10)
WORKDIR_CAP = 4096
PROVENANCES = ("direct", "branch", "window")  # gán được task; thêm `ambiguous`, `none` (SPEC-slice-ledger §2.10)
PROV_ALL = (*PROVENANCES, "ambiguous", "none")
PLAN_TASK_RE = re.compile(r"^\s*- \[.\] `(T-[0-9]+)`")
ROLE_RE = re.compile(r"[a-z][a-z0-9-]{0,40}")
MODEL_RE = re.compile(r"[a-z0-9][a-z0-9.-]{0,63}")
TOOL_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,40}")
HOST_RE = re.compile(r"[0-9]{1,4}(\.[0-9]{1,6}){1,3}")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
EFFORTS = frozenset(("low", "medium", "high", "xhigh", "max"))
# T-5505: loại một lần `Read` trong cùng lần chạy — đọc đầu, khác đoạn (phân trang), sau Edit/Write tệp đó, cùng đoạn sau
# một lệnh Bash (có thể đã đổi), cùng đoạn không đổi gì giữa hai lần (đọc lặp thật); tệp ngoài thư mục làm việc chỉ đếm.
READ_KINDS = ("first", "paged", "after_edit", "after_bash", "repeat", "outside")
WINDOW_KEYS = ("offset", "limit", "pages")
EDIT_TOOLS = frozenset(("Edit", "Write", "MultiEdit", "NotebookEdit"))
REL_RE = re.compile(r"[A-Za-z0-9._@+-]+(/[A-Za-z0-9._@+-]+){0,15}")
OUTPUT_BANDS = ((1_000_000, "over_1m"), (10_000, "over_10k"))
TOP_FILES = 10
TABLE = Path(__file__).resolve().parent.parent / "framework" / "templates" / "harness" / "model-tiers.json"


@dataclasses.dataclass
class Run:
    """Một lần chạy agent (tệp phiên chính hoặc tệp subagent). `key` là định danh thô chỉ dùng trong bộ nhớ."""

    key: str
    role: str
    scope: str
    tasks: frozenset[str]
    closed: bool
    tools: Counter[str] = dataclasses.field(default_factory=Counter)
    tool_ids: set[str] = dataclasses.field(default_factory=set)
    result_ids: set[str] = dataclasses.field(default_factory=set)
    tool_chars: int = 0
    bash_n: int = 0  # số lệnh Bash đã gặp: đọc lặp sau một lệnh Bash có thể là đọc tệp đã đổi (T-5505)
    read_state: dict[str, dict[tuple[str, ...], int]] = dataclasses.field(default_factory=dict)
    read_seen: set[str] = dataclasses.field(default_factory=set)

    @property
    def code(self) -> str:
        return hashlib.sha256(self.key.encode()).hexdigest()[:12]


@dataclasses.dataclass
class Msg:
    """Một `message.id`: lần chạy sở hữu (gặp trước), usage lớn nhất đã chuẩn hoá (None = thiếu), thời điểm sớm nhất và
    muộn nhất của các dòng, mã task trích từ nhánh/thư mục làm việc (chỉ mã, §2.10)."""

    run: Run
    model: str
    effort: str
    host: str | None
    tokens: dict[str, int] | None
    standard: bool
    first: datetime.datetime | None = None
    last: datetime.datetime | None = None
    hints: frozenset[str] = frozenset()

    def seen(self, at: datetime.datetime | None, hints: frozenset[str]) -> None:
        self.hints |= hints
        if at is not None:
            self.first = at if self.first is None else min(self.first, at)
            self.last = at if self.last is None else max(self.last, at)


@dataclasses.dataclass
class Scan:
    runs: list[Run] = dataclasses.field(default_factory=list)
    msgs: dict[str, Msg] = dataclasses.field(default_factory=dict)
    bad_lines: int = 0
    oversized_lines: int = 0
    unreadable_files: int = 0
    reads: dict[str, Counter[str]] = dataclasses.field(default_factory=dict)  # vai → loại đọc (READ_KINDS)
    read_files: dict[str, Counter[str]] = dataclasses.field(default_factory=dict)  # đường tương đối → loại đọc
    outputs: Counter[str] = dataclasses.field(default_factory=Counter)  # cỡ kết quả tool theo bậc (OUTPUT_BANDS)


@dataclasses.dataclass
class Prices:
    source: str = ""
    as_of: str = ""
    models: dict[str, dict[str, Any]] = dataclasses.field(default_factory=dict)


def project_slug(project: Path) -> str:
    """Tên thư mục dữ liệu host của dự án: mọi ký tự không phải chữ-số của đường dẫn tuyệt đối thay bằng `-`."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(project.resolve()))


def default_transcripts(project: Path) -> Path:
    return Path.home() / ".claude" / "projects" / project_slug(project)


def _label(value: object, rx: re.Pattern[str]) -> str:
    if value is None:
        return "unknown"
    return value if isinstance(value, str) and rx.fullmatch(value) else "other"


def _tool(value: object) -> str:
    if isinstance(value, str) and value.startswith("mcp__"):
        return "mcp"
    return _label(value, TOOL_RE)


def _effort(value: object) -> str:
    if value is None:
        return "unknown"
    return value if isinstance(value, str) and value in EFFORTS else "other"


def _host(value: object) -> str | None:
    return value if isinstance(value, str) and HOST_RE.fullmatch(value) else None


def _version(host: str) -> tuple[int, ...]:
    return tuple(int(p) for p in host.split("."))


def iter_lines(path: Path, cap: int = LINE_CAP) -> Iterator[bytes | None]:
    """Từng dòng (bytes) theo luồng; dòng dài hơn `cap` byte trả None và bị bỏ qua từng khúc, không nạp vào bộ nhớ."""
    with path.open("rb") as fh:
        while line := fh.readline(cap + 1):
            if len(line) <= cap:
                yield line
                continue
            while line and not line.endswith(b"\n"):
                line = fh.readline(cap + 1)
            yield None


def read_meta(path: Path) -> Doc:
    try:
        if path.stat().st_size > META_CAP:
            return {}
        doc = json.loads(path.read_bytes())
    except (OSError, ValueError, RecursionError):
        return {}
    return doc if isinstance(doc, dict) else {}


def task_ids(description: object) -> frozenset[str]:
    """Chỉ ID `T-NNNN` của mô tả giao việc; phần chữ còn lại không giữ."""
    return frozenset(TASK_RE.findall(description)) if isinstance(description, str) else frozenset()


def workdir_tasks(rec: Doc) -> frozenset[str]:
    """`T-<số>` trích từ `gitBranch` và `cwd` của dòng; tên nhánh và đường dẫn thô không giữ (§2.10)."""
    found: set[str] = set()
    for key in ("gitBranch", "cwd"):
        value = rec.get(key)
        if isinstance(value, str):
            found.update(f"T-{n}" for n in WORKDIR_TASK_RE.findall(value[:WORKDIR_CAP]))
    return frozenset(found)


def utc(value: object) -> datetime.datetime | None:
    """Thời điểm ISO 8601 có múi giờ UTC; khác → None (không đoán)."""
    return xt._deploy_utc(value)


def _closed(meta: Doc, path: Path, settle_s: float, now: float) -> bool:
    if meta.get("finished") is True or meta.get("stoppedByUser") is True:
        return True
    try:
        return now - path.stat().st_mtime >= settle_s
    except OSError:
        return False


def discover(root: Path, settle_s: float, now: float) -> list[tuple[Path, Run]]:
    """Tệp phiên chính và subagent theo thứ tự đường dẫn (thứ tự quyết định lần chạy sở hữu `message.id` lặp)."""
    files = [*root.glob("*.jsonl"), *root.glob("*/subagents/**/agent-*.jsonl")]  # gồm agent trong workflow
    out = []
    for path in sorted(files, key=lambda p: p.relative_to(root).as_posix()):
        rel = path.relative_to(root).as_posix()
        if path.parent == root:
            out.append((path, Run(rel, "main", "main", frozenset(), _closed({}, path, settle_s, now))))
            continue
        meta = read_meta(path.with_name(path.name[: -len(".jsonl")] + ".meta.json"))
        role, closed = _label(meta.get("agentType"), ROLE_RE), _closed(meta, path, settle_s, now)
        out.append((path, Run(rel, role, "subagent", task_ids(meta.get("description")), closed)))
    return out


def normalize(usage: object) -> dict[str, int] | None:
    """Usage Anthropic → năm lớp; thiếu trường bắt buộc, kiểu sai hay ghi cache không tách TTL → None (thiếu, không 0)."""
    if not isinstance(usage, dict):
        return None
    if not all(isinstance(usage.get(k), int) and not isinstance(usage.get(k), bool) for k in REQUIRED_USAGE):
        return None
    norm = xt_slice.normalize_usage("anthropic", usage)
    return None if norm is None else {k: int(norm[k]) for k in LAYERS}


def _total(tokens: dict[str, int] | None) -> int:
    return -1 if tokens is None else sum(tokens.values())


def _on_tools(content: object, run: Run, scan: Scan, cwd: object) -> None:
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            bid = str(block.get("id"))
            if bid not in run.tool_ids:
                run.tool_ids.add(bid)
                run.tools[_tool(block.get("name"))] += 1
                _on_input(block.get("name"), block.get("input"), run, scan, cwd)


def _on_input(name: object, inp: object, run: Run, scan: Scan, cwd: object) -> None:
    """Theo dõi đọc tệp trong lần chạy (T-5505). Đường dẫn chỉ giữ trong bộ nhớ; báo cáo chỉ có đường tương đối trong thư
    mục làm việc (`rel_path`)."""
    args = inp if isinstance(inp, dict) else {}
    path = args.get("file_path", args.get("notebook_path"))
    if name == "Bash":
        run.bash_n += 1
    elif name in EDIT_TOOLS and isinstance(path, str):
        run.read_state.pop(path, None)
    elif name == "Read":
        rel = rel_path(path, cwd)
        kind = "outside" if rel is None else read_kind(run, str(path), tuple(str(args.get(k)) for k in WINDOW_KEYS))
        scan.reads.setdefault(run.role, Counter())[kind] += 1
        if rel is not None:
            scan.read_files.setdefault(rel, Counter())[kind] += 1


def rel_path(path: object, cwd: object) -> str | None:
    """Đường tương đối của tệp trong thư mục làm việc của dòng (tên có ký tự ngoài `REL_RE` → `other`); ngoài thư mục hay
    thiếu đường tuyệt đối → None."""
    if not isinstance(path, str) or not isinstance(cwd, str) or not cwd.startswith("/"):
        return None
    prefix = cwd.rstrip("/") + "/"
    if not path.startswith(prefix):
        return None
    rel = posixpath.normpath(path[len(prefix) :])
    if rel.split("/")[0] == "..":
        return None
    return rel if len(rel) <= WORKDIR_CAP and REL_RE.fullmatch(rel) else "other"  # tên lạ: vẫn đếm, không in tên


def read_kind(run: Run, path: str, window: tuple[str, ...]) -> str:
    """Loại lần đọc theo READ_KINDS; ghi lại đoạn đã đọc kèm số lệnh Bash lúc đọc."""
    state = run.read_state.get(path)
    if state is None:
        kind = "after_edit" if path in run.read_seen else "first"
        state = run.read_state[path] = {}
    elif window in state:
        kind = "repeat" if state[window] == run.bash_n else "after_bash"
    else:
        kind = "paged"
    state[window] = run.bash_n
    run.read_seen.add(path)
    return kind


def _on_assistant(rec: Doc, run: Run, scan: Scan) -> None:
    msg = rec.get("message")
    mid = msg.get("id") if isinstance(msg, dict) else None
    if not isinstance(msg, dict) or not isinstance(mid, str):
        scan.bad_lines += 1
        return
    _on_tools(msg.get("content"), run, scan, rec.get("cwd"))
    usage = msg.get("usage")
    standard = isinstance(usage, dict) and usage.get("speed") == "standard" and usage.get("inference_geo") == "global"
    tokens = normalize(usage)
    prev = scan.msgs.get(mid)
    if prev is None:
        model = _label(msg.get("model"), MODEL_RE)
        prev = Msg(run, model, _effort(rec.get("effort")), _host(rec.get("version")), tokens, standard)
        scan.msgs[mid] = prev
    elif _total(tokens) > _total(prev.tokens):
        prev.tokens, prev.standard = tokens, standard
    if prev.run is run:  # dòng lặp ở lần chạy khác không đổi thời điểm hay nhánh của lần chạy sở hữu
        prev.seen(utc(rec.get("timestamp")), workdir_tasks(rec))


def _text_len(content: object) -> int:
    if isinstance(content, str):
        return len(content)
    items = content if isinstance(content, list) else []
    return sum(len(b["text"]) for b in items if isinstance(b, dict) and isinstance(b.get("text"), str))


def _on_user(rec: Doc, run: Run, scan: Scan) -> None:
    msg = rec.get("message")
    content = msg.get("content") if isinstance(msg, dict) else None
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_result":
            tid = str(block.get("tool_use_id"))
            if tid not in run.result_ids:
                run.result_ids.add(tid)
                size = _text_len(block.get("content"))
                run.tool_chars += size
                band = next((name for floor, name in OUTPUT_BANDS if size > floor), "small")
                scan.outputs.update({"results": 1, "chars": size, f"{band}.results": 1, f"{band}.chars": size})


def scan_file(path: Path, run: Run, scan: Scan, cap: int = LINE_CAP) -> None:
    try:
        for raw in iter_lines(path, cap):
            if raw is None:
                scan.oversized_lines += 1
            elif b'"assistant"' in raw or b'"tool_result"' in raw:
                _on_record(raw, run, scan)
    except OSError:
        scan.unreadable_files += 1


def _on_record(raw: bytes, run: Run, scan: Scan) -> None:
    try:
        rec = json.loads(raw)
    except (ValueError, RecursionError):
        scan.bad_lines += 1
        return
    if not isinstance(rec, dict):
        scan.bad_lines += 1
        return
    kind = rec.get("type")
    if kind == "assistant":
        _on_assistant(rec, run, scan)
    elif kind == "user":
        _on_user(rec, run, scan)


def scan_root(root: Path, settle_s: float, now: float, cap: int = LINE_CAP) -> Scan:
    scan = Scan()
    for path, run in discover(root, settle_s, now):
        scan.runs.append(run)
        scan_file(path, run, scan, cap)
    return scan


def _price_row(row: object) -> dict[str, float] | None:
    ok = isinstance(row, list) and len(row) == len(PRICE_ORDER)
    nums = row if ok and isinstance(row, list) else []
    if not ok or not all(isinstance(n, (int, float)) and not isinstance(n, bool) for n in nums):
        return None
    if not all(math.isfinite(n) and n >= 0 for n in nums):
        return None
    return {k: float(n) for k, n in zip(PRICE_ORDER, nums, strict=True)}


def _price_model(item: object) -> dict[str, Any] | None:
    if not isinstance(item, dict) or (std := _price_row(item.get("std"))) is None:
        return None
    out: dict[str, Any] = {"std": std}
    over, long = item.get("long_over"), _price_row(item.get("long"))
    if long is not None and isinstance(over, int) and not isinstance(over, bool) and over > 0:
        out.update(long=long, long_over=over)
    return out


def load_prices(path: Path = TABLE) -> Prices:
    """Khối `prices` của bảng bậc model. Thiếu `source`/`as_of` hay hỏng → bảng rỗng (mọi model `unknown`)."""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return Prices()
    block = doc.get("prices") if isinstance(doc, dict) else None
    block = block if isinstance(block, dict) else {}
    source, as_of, models = block.get("source"), block.get("as_of"), block.get("models")
    if block.get("order") != list(PRICE_ORDER) or not (isinstance(source, str) and source):
        return Prices()  # thứ tự cột lạ: không đoán lớp nào là giá nào
    if not (isinstance(as_of, str) and DATE_RE.fullmatch(as_of)):
        return Prices()
    parsed = {k: _price_model(v) for k, v in models.items()} if isinstance(models, dict) else {}
    return Prices(source, as_of, {k: v for k, v in parsed.items() if v is not None})


def band_of(msg: Msg, prices: Prices) -> str:
    """`std`, `long` (dải giá theo độ dài prompt của lượt) hoặc `unknown` (fast mode, định tuyến khác `global`)."""
    tokens = msg.tokens or {}
    if sum(tokens.values()) and not msg.standard:
        return "unknown"
    over = prices.models.get(msg.model, {}).get("long_over")
    prompt = sum(tokens.get(k, 0) for k in ("in", "cr", "cw5", "cw1h"))
    return "long" if isinstance(over, int) and prompt > over else "std"


@dataclasses.dataclass(frozen=True)
class Window:
    """Cửa sổ của task trong runs.jsonl: `started` sớm nhất → `finished` của lần xanh đầu (chưa xanh: muộn nhất)."""

    start: datetime.datetime
    end: datetime.datetime
    task: str


def task_windows(rows: Iterable[Doc]) -> list[Window]:
    """Cửa sổ mỗi task từ các dòng `xt.read_runs` (§2.10); dòng thiếu `finished` hợp lệ hay task sai dạng bị bỏ."""
    acc: dict[str, tuple[datetime.datetime, datetime.datetime, datetime.datetime | None]] = {}
    for r in rows:
        task, fin = r.get("task"), utc(r.get("finished"))
        if fin is None or not isinstance(task, str) or not TASK_RE.fullmatch(task):
            continue
        start = min(utc(r.get("started")) or fin, fin)
        first, last, green = acc.get(task, (start, fin, None))
        if r.get("exit_code") == 0 and (green is None or fin < green):
            green = fin
        acc[task] = (min(first, start), max(last, fin), green)
    return [Window(first, green or last, task) for task, (first, last, green) in sorted(acc.items())]


def covering(times: Iterable[datetime.datetime], windows: Iterable[Window]) -> dict[datetime.datetime, frozenset[str]]:
    """Task có cửa sổ chứa từng thời điểm (biên tính cả hai đầu); quét một lượt theo thời gian, không so từng cặp."""
    starts = sorted(windows, key=lambda w: (w.start, w.task))
    ends: list[tuple[datetime.datetime, str]] = []
    active: set[str] = set()
    out: dict[datetime.datetime, frozenset[str]] = {}
    i = 0
    for t in sorted(set(times)):
        while i < len(starts) and starts[i].start <= t:
            heapq.heappush(ends, (starts[i].end, starts[i].task))
            active.add(starts[i].task)
            i += 1
        while ends and ends[0][0] < t:
            active.discard(heapq.heappop(ends)[1])
        out[t] = frozenset(active)
    return out


def attribute(msg: Msg, cover: dict[datetime.datetime, frozenset[str]]) -> tuple[str, str]:
    """(provenance, task) của một `message.id` (§2.10): mã trong mô tả áp cả lần chạy, rồi nhánh, rồi cửa sổ; mơ hồ không
    đoán, không chia."""
    run = msg.run
    if run.tasks:
        return ("direct", next(iter(run.tasks))) if len(run.tasks) == 1 else ("ambiguous", "")
    win = cover.get(msg.first, frozenset()) if msg.first is not None else frozenset()
    if len(msg.hints) > 1 or (len(msg.hints) == 1 and len(win) == 1 and win != msg.hints):
        return "ambiguous", ""
    if msg.hints:
        return "branch", next(iter(msg.hints))
    if len(win) == 1:
        return "window", next(iter(win))
    return ("ambiguous", "") if win else ("none", "")


@dataclasses.dataclass
class Group:
    run: Run
    model: str
    band: str
    tokens: dict[str, int] = dataclasses.field(default_factory=lambda: dict.fromkeys(LAYERS, 0))
    messages: int = 0
    usage_missing: int = 0
    effort: Counter[str] = dataclasses.field(default_factory=Counter)
    host: str | None = None
    prov: str = "none"
    task: str = ""
    first: datetime.datetime | None = None
    last: datetime.datetime | None = None

    @property
    def cost_id(self) -> str:
        """§2.9; phần tách của lần chạy không mã (`branch`, `window`, `ambiguous`) nối thêm `<provenance>:<task>` (§2.10)."""
        parts = [self.run.key, self.model, self.band]
        if not self.run.tasks and self.prov != "none":
            parts.append(f"{self.prov}:{self.task}")
        return "tx-" + hashlib.sha256("\n".join(parts).encode()).hexdigest()[:20]

    def add(self, msg: Msg) -> None:
        self.messages += 1
        self.effort[msg.effort] += 1
        if msg.tokens is None:
            self.usage_missing += 1
        for k, n in (msg.tokens or {}).items():
            self.tokens[k] += n
        if msg.host and (self.host is None or _version(msg.host) > _version(self.host)):
            self.host = msg.host
        if msg.first is not None and msg.last is not None:
            self.first = msg.first if self.first is None else min(self.first, msg.first)
            self.last = msg.last if self.last is None else max(self.last, msg.last)


def groups(scan: Scan, prices: Prices, windows: Iterable[Window] = ()) -> list[Group]:
    cover = covering((m.first for m in scan.msgs.values() if m.first is not None and not m.run.tasks), windows)
    out: dict[tuple[int, str, str, str, str], Group] = {}
    for msg in scan.msgs.values():
        band = band_of(msg, prices)
        prov, task = attribute(msg, cover)
        key = (id(msg.run), msg.model, band, prov, task)
        out.setdefault(key, Group(msg.run, msg.model, band, prov=prov, task=task)).add(msg)
    return list(out.values())


def priced(group: Group, prices: Prices) -> dict[str, float] | None:
    model = prices.models.get(group.model)
    row = model.get(group.band) if model and group.band in ("std", "long") else None
    return row if isinstance(row, dict) else None


def event_data(group: Group, prices: Prices, declared: str | None, plan: str | None) -> Doc:
    """`data` của sự kiện `cost` (§2.9). Không có giá → không có `price` (xt_flow báo `unpriced`), không ghi 0."""
    row = None if plan else priced(group, prices)
    run = group.run
    data: Doc = {
        "tokens": dict(group.tokens),
        "provider": "anthropic",
        "scope": run.scope,
        "run": run.code,
        "role": run.role,
        "model": group.model,
        "band": group.band,
        "messages": group.messages,
        "usage_missing": group.usage_missing,
        "effort": dict(sorted(group.effort.items())),
        "effort_declared_at_ingest": declared,
        "host": group.host,
        "tools": dict(sorted(run.tools.items())),
        "tool_result_chars": run.tool_chars,
        "provenance": {
            "tokens": "unknown" if group.usage_missing else "measured",
            "usd": "estimated" if row else "unknown",
            "task": group.prov,
        },
    }
    if group.prov in PROVENANCES:
        data["task"] = group.task
    if group.first is not None and group.last is not None:
        data["run_ts"] = {"first": group.first.isoformat(), "last": group.last.isoformat()}
    if row:
        data["price"] = {PRICE_KEYS[k]: v for k, v in row.items()} | {"source": prices.source, "as_of": prices.as_of}
    if plan:
        data["plan"] = plan
    if group.usage_missing:
        data["partial"] = True
    return data


def plan_index(base: Path) -> dict[str, Path]:
    """Task → PLAN chứa nó: PLAN của vòng đang chạy trước, rồi `docs/autopilot/PLAN-*.md`."""
    state = xt.read_state(base) or {}
    first = [base / state["plan"]] if isinstance(state.get("plan"), str) and state["plan"] else []
    index: dict[str, Path] = {}
    for plan in [*first, *sorted((base / "docs" / "autopilot").glob("PLAN-*.md"))]:
        try:
            lines = plan.read_text(encoding="utf-8").splitlines()
        except (OSError, ValueError):
            continue
        for m in filter(None, map(PLAN_TASK_RE.match, lines)):
            index.setdefault(m[1], plan)
    return index


def declared_effort(base: Path, role: str, cache: dict[str, str | None]) -> str | None:
    """Trường `effort` trong frontmatter `.claude/agents/<vai>.md` lúc nhập; không có → None."""
    if role not in cache:
        cache[role] = None
        path = base / ".claude" / "agents" / f"{role}.md"
        try:
            head = path.read_text(encoding="utf-8").split("---", 2)[1]  # vai đã lọc qua ROLE_RE: không thoát thư mục
        except (OSError, ValueError, IndexError):
            head = ""
        m = re.search(r"^effort:\s*([a-z]+)\s*$", head, re.M)
        cache[role] = _effort(m[1]) if m else None
    return cache[role]


@dataclasses.dataclass
class Plan:
    """Kế hoạch ghi: sự kiện gán được lát và đếm lần chạy theo trạng thái gán."""

    events: list[tuple[str, str, Doc]] = dataclasses.field(default_factory=list)
    runs: Counter[str] = dataclasses.field(default_factory=Counter)
    by_prov: Counter[str] = dataclasses.field(default_factory=Counter)


def _run_status(run: Run, index: dict[str, Path]) -> str:
    if not run.closed:
        return "pending"
    if run.scope == "main" or not run.tasks:
        return "unattributed"
    if len(run.tasks) > 1:
        return "ambiguous"
    return "attributed" if next(iter(run.tasks)) in index else "unattributed"


def plan_writes(base: Path, scan: Scan, grouped: list[Group], prices: Prices, plan: str | None) -> Plan:
    index, cache, out = plan_index(base), dict[str, str | None](), Plan()
    status = {id(run): _run_status(run, index) for run in scan.runs}
    out.runs.update(status.values())
    out.runs["total"] = len(scan.runs)
    out.runs["closed"] = sum(run.closed for run in scan.runs)
    for group in sorted(grouped, key=lambda g: g.cost_id):
        if group.run.closed and group.prov in PROVENANCES and group.task in index:
            data = event_data(group, prices, declared_effort(base, group.run.role, cache), plan)
            out.events.append((xt.slice_of(index[group.task], group.task), group.cost_id, data))
            out.by_prov[group.prov] += 1
    return out


def _rate(tokens: dict[str, int]) -> float | str:
    den = sum(tokens[k] for k in ("in", "cr", "cw5", "cw1h"))
    return round(tokens["cr"] / den, 6) if den else "chưa đo"


def _usd(grouped: list[Group], prices: Prices, plan: str | None) -> Doc:
    total, unknown = 0.0, 0
    for group in grouped:
        row = None if plan else priced(group, prices)
        if row is None:
            unknown += sum(group.tokens.values()) > 0
            continue
        total += sum(group.tokens[k] * row[k] for k in LAYERS) / 1_000_000
    if total and unknown:
        return {"value": round(total, 2), "provenance": "partial"}
    return {"value": round(total, 2), "provenance": "estimated"} if total else {"value": None, "provenance": "unknown"}


def _bucket(acc: dict[str, Doc], key: str, msg: Msg) -> None:
    row = acc.setdefault(key, {"messages": 0, "tokens": dict.fromkeys(LAYERS, 0)})
    row["messages"] += 1
    for k, n in (msg.tokens or {}).items():
        row["tokens"][k] += n


def report(scan: Scan, grouped: list[Group], prices: Prices, plan: Plan, subscription: str | None) -> Doc:
    """Tổng hợp chỉ có số và nhãn đã lọc (§2.9); mẫu số tỉ lệ trúng 0 → `chưa đo`."""
    totals: dict[str, int] = dict.fromkeys(LAYERS, 0)
    by_role: dict[str, Doc] = {}
    by_model: dict[str, Doc] = {}
    effort: dict[str, Counter[str]] = {}
    hosts: Counter[str] = Counter()
    for msg in scan.msgs.values():
        for k, n in (msg.tokens or {}).items():
            totals[k] += n
        _bucket(by_role, msg.run.role, msg)
        _bucket(by_model, msg.model, msg)
        effort.setdefault(msg.run.role, Counter())[msg.effort] += 1
        hosts[msg.host or "unknown"] += 1
    for row in (*by_role.values(), *by_model.values()):
        row["cache_hit_rate"] = _rate(row["tokens"])
    return {
        "schema": 1,
        "messages": len(scan.msgs),
        "tokens": totals | {"total": sum(totals.values())},
        "cache_hit_rate": _rate(totals),
        "cache_hit_denominator": "sum(in + cr + cw5 + cw1h)",
        "by_role": dict(sorted(by_role.items())),
        "by_model": dict(sorted(by_model.items())),
        "effort_by_role": {k: dict(sorted(v.items())) for k, v in sorted(effort.items())},
        "host": dict(sorted(hosts.items())),
        "runs": {
            k: plan.runs.get(k, 0) for k in ("total", "closed", "pending", "attributed", "unattributed", "ambiguous")
        },
        "usd_estimated": _usd(grouped, prices, subscription),
        "prices": {"source": prices.source or None, "as_of": prices.as_of or None},
        "usage_missing": sum(msg.tokens is None for msg in scan.msgs.values()),
        "bad_lines": scan.bad_lines,
        "oversized_lines": scan.oversized_lines,
        "unreadable_files": scan.unreadable_files,
        "events_planned": len(plan.events),
        "events_planned_by_provenance": {k: plan.by_prov.get(k, 0) for k in PROVENANCES},
        "by_provenance": by_provenance(grouped, prices, subscription),
        "run_ts_missing": sum(g.first is None for g in grouped),
        "reads": read_report(scan),
        "tool_output": output_report(scan.outputs),
    }


def _share(part: int, whole: int) -> float | str:
    return round(part / whole, 6) if whole else "chưa đo"


def _read_row(kinds: Counter[str]) -> Doc:
    inside = sum(kinds[k] for k in READ_KINDS if k != "outside")
    reread = inside - kinds["first"]
    row: Doc = {k: kinds[k] for k in READ_KINDS}
    row.update(in_repo=inside, reread=reread, reread_share=_share(reread, inside))
    row["repeat_share"] = _share(kinds["repeat"], inside)
    return row


def read_report(scan: Scan) -> Doc:
    """Đọc lặp trong cùng lần chạy (T-5505): `reread` = lần đọc trong thư mục làm việc trừ lần đọc đầu mỗi (lần chạy,
    tệp) — cùng định nghĩa CE-01; tách `paged`, `after_edit`, `after_bash`, `repeat` (đọc lặp không đổi gì)."""
    total: Counter[str] = Counter()
    for kinds in scan.reads.values():
        total.update(kinds)
    top = sorted(scan.read_files.items(), key=lambda kv: (-(kv[1].total() - kv[1]["first"]), kv[0]))[:TOP_FILES]
    return _read_row(total) | {
        "by_role": {role: _read_row(kinds) for role, kinds in sorted(scan.reads.items())},
        "top_files": [{"path": rel, **_read_row(kinds)} for rel, kinds in top],
    }


def output_report(outputs: Counter[str]) -> Doc:
    """Cỡ `tool_result` ghi trong transcript theo bậc ký tự; phần thật sự vào context chưa xác minh (CE-01 §2.4)."""
    out: Doc = {"results": outputs["results"], "chars": outputs["chars"]}
    for _, band in OUTPUT_BANDS:
        n, chars = outputs[f"{band}.results"], outputs[f"{band}.chars"]
        out[band] = {"results": n, "chars": chars, "chars_share": _share(chars, outputs["chars"])}
    return out


def by_provenance(grouped: list[Group], prices: Prices, subscription: str | None) -> Doc:
    """Mỗi cách gán (§2.10): số nhóm, lần chạy, token và USD ước tính — phần của tổng, để thấy độ phủ dự kiến."""
    out: Doc = {}
    for prov in PROV_ALL:
        part = [g for g in grouped if g.prov == prov]
        out[prov] = {
            "groups": len(part),
            "runs": len({id(g.run) for g in part}),
            "tokens": sum(sum(g.tokens.values()) for g in part),
            "usd_estimated": _usd(part, prices, subscription),
        }
    return out


def ledger_costs(base: Path) -> dict[str, bool]:
    """`cost_id` đã có trong sổ → sự kiện có `run_ts` hay không (sự kiện nhập trước T-5508 thì không, §2.10)."""
    out: dict[str, bool] = {}
    for ev in xt_slice.events(xt, base):
        if ev["kind"] == "cost":
            out[ev["ref"]] = out.get(ev["ref"], False) or isinstance(ev["data"].get("run_ts"), dict)
    return out


def write(base: Path, plan: Plan, existing: set[str]) -> tuple[int, int, int]:
    """Ghi qua `xt.slice_append`; `cost_id` đã có trong sổ thì bỏ (luỹ đẳng). → (đã ghi, đã có, lỗi ghi)."""
    written = skipped = failed = 0
    for sid, cost_id, data in plan.events:
        if cost_id in existing:
            skipped += 1
        elif xt.slice_append(base, sid, "cost", SOURCE, cost_id, data):
            existing.add(cost_id)
            written += 1
        else:
            failed += 1
    return written, skipped, failed


def run(args: argparse.Namespace, now: float | None = None) -> int:
    base = Path(args.project).resolve()
    root = Path(args.transcripts) if args.transcripts else default_transcripts(base)
    if not base.is_dir() or not root.is_dir():
        print(
            "✗ không thấy thư mục dự án hay thư mục transcript của host (khai --project/--transcripts)", file=sys.stderr
        )
        return 2
    prices = load_prices(Path(args.prices)) if args.prices else load_prices()
    scan = scan_root(root, args.settle_minutes * 60, time.time() if now is None else now)
    grouped = groups(scan, prices, task_windows(xt.read_runs(base)))
    plan = plan_writes(base, scan, grouped, prices, args.plan)
    out = report(scan, grouped, prices, plan, args.plan)
    failed = 0
    if args.command == "ingest":
        existing = ledger_costs(base)
        stale = {cid for cid, has_ts in existing.items() if not has_ts}
        out["existing_without_run_ts"] = sum(cid in stale and "run_ts" in d for _, cid, d in plan.events)
        if not args.dry_run:
            out["written"], out["skipped_existing"], failed = write(base, plan, set(existing))
            out["write_failed"] = failed
    print(json.dumps(out, ensure_ascii=False, sort_keys=True, indent=None if args.json else 1))
    return 1 if failed else 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="xt_cost_ingest.py", description=__doc__.splitlines()[0])
    p.add_argument("command", choices=("report", "ingest"))
    p.add_argument("--project", default=".", help="gốc dự án (mặc định thư mục hiện tại)")
    p.add_argument("--transcripts", help="thư mục transcript của host (mặc định suy từ --project)")
    p.add_argument("--prices", help="bảng giá JSON có khối `prices` (mặc định model-tiers.json của khung)")
    p.add_argument("--plan", help="gói thuê bao: chỉ báo usage, `usd` null (SPEC-slice-ledger §2.6)")
    p.add_argument("--settle-minutes", type=float, default=30.0, help="tệp không đổi chừng ấy phút coi là đã đóng")
    p.add_argument("--dry-run", action="store_true", help="ingest: chỉ đếm, không ghi sổ")
    p.add_argument("--json", action="store_true", help="JSON một dòng")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if not math.isfinite(args.settle_minutes) or args.settle_minutes < 0:
        print("✗ --settle-minutes phải là số hữu hạn ≥ 0", file=sys.stderr)
        return 2
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
