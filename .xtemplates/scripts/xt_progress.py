"""Tín hiệu tiến triển tất định trên dòng sự kiện công cụ (CE-06, T-5506, D-790; SPEC-slice-ledger §2.12).

Bốn tín hiệu, tính lại từ transcript của host (lời gọi tool + kết quả), không cần trạng thái riêng:
`repeat` (cùng tool + đối số chuẩn hoá cho cùng kết quả, không sửa tệp nào giữa các lần), `same_failure` (cùng lệnh kiểm
đỏ cùng chữ ký lỗi qua các lần sửa khác nhau — phương pháp thất bại lặp; chữ ký như `loop record`, LOOP-ORCH-014),
`reread` (đọc lại cùng đoạn của tệp chưa đổi, phân loại của `xt_cost_ingest.read_kind`), `stall` (số lời gọi liên tiếp
từ thay đổi gần nhất: sửa tệp thành công, hay kết quả lệnh kiểm đổi — xanh/đỏ, chữ ký lỗi; đếm từ thay đổi đầu tiên).

Chỉ BÁO, không bao giờ dừng: `XT_PROGRESS_SIGNALS` = `observe` (mặc định: chỉ ghi sự kiện `progress` vào sổ lát) ·
`warn` (opt-in: thêm gợi ý vào ngữ cảnh khi Gate đỏ — đổi cách tiếp cận, tách việc, xin chuyển cấp) · `off` (đường
lùi: không làm gì). Không dừng agent, không khởi động lại, không cắt Gate, không đổi `maxTurns`. Lỗi bất kỳ, thiếu dữ
liệu → không làm gì (fail-open). Không giữ nội dung: đối số và kết quả chỉ còn băm, đường dẫn chỉ trong bộ nhớ; sổ chỉ
có tên tín hiệu, số đếm, vai và mã băm lần chạy. Ngưỡng chọn từ số đo transcript thật (`scan`, SPEC §2.12). Chỉ stdlib."""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import re
import sys
import tempfile
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # `xt`, `xt_cost_ingest` cạnh tệp này

import xt
import xt_cost_ingest as ingest

Doc = dict[str, Any]
ENV = "XT_PROGRESS_SIGNALS"
MODES = ("off", "observe", "warn")
DEFAULT_MODE = "observe"
SOURCE = "xt_progress"
SIGNALS = ("repeat", "same_failure", "reread", "stall")
# Ngưỡng bật (≥), chọn từ `scan` trên 846 lần chạy thật 2026-12-11 (SPEC §2.12): đỉnh ở 657 lần chạy kết thúc xanh là
# repeat 16 (main, một lần chạy; subagent ≤ 4), same_failure 1, reread 0, stall 87 → dương giả 1/657 (chờ ở main).
# `same_failure` = `max_same_failure` mặc định của `loop record` (LOOP-ORCH-014).
THRESHOLDS = {"repeat": 5, "same_failure": xt.MAX_SAME_FAILURE, "reread": 2, "stall": 90}
TAIL_BYTES = 4 * 1024 * 1024  # hook lỗi chỉ đọc đuôi transcript: tín hiệu là chuỗi liên tiếp, cục bộ
STOP_BYTES = 16 * 1024 * 1024  # SubagentStop có trần 10 s chung với AUTO-02: đọc có trần
DROP_ARGS = frozenset(("description", "timeout", "run_in_background"))  # không đổi việc lời gọi làm
# Lời gọi CHỜ (việc nền đang chạy, thời gian trôi): không tính lặp/đứng, và coi như thế giới có thể đã đổi — số đo
# 2026-12-11: mọi chuỗi lặp dài ở lần chạy xanh là chờ Gate nền (`sleep`, `until`, `tail -f/--pid`, đọc tệp output tạm).
WAIT_TOOLS = frozenset(("BashOutput", "TaskOutput", "ReadNotifications", "Monitor"))
WAIT_RE = re.compile(r"\b(?:sleep|wait|until|watch)\b|\btail\b[^|;&]*\s(?:-[fF]|--follow|--pid)\b")
TEMP_DIRS = tuple(dict.fromkeys(("/tmp/", tempfile.gettempdir().rstrip("/") + "/")))
HINTS = {
    "repeat": "cùng lời gọi tool cho cùng kết quả {n} lần liên tiếp, không sửa tệp nào ở giữa",
    "same_failure": "cùng lệnh kiểm đỏ cùng chữ ký lỗi {n} lần qua các lần sửa khác nhau",
    "reread": "đọc lại cùng đoạn của một tệp chưa đổi {n} lần",
    "stall": "{n} lời gọi liên tiếp không đổi tệp, không đổi kết quả lệnh kiểm",
}


@dataclasses.dataclass(frozen=True)
class Call:
    """Một lời gọi tool đã có kết quả. `key`/`result` là băm; `path` chỉ sống trong bộ nhớ (đọc lặp, sửa tệp)."""

    tool: str
    key: str
    path: str | None
    window: tuple[str, ...]
    gate: bool
    error: bool
    result: str
    sig: str | None
    wait: bool = False


def is_wait(tool: str, cmd: object, path: str | None, gate: bool) -> bool:
    """Lời gọi chờ việc nền: tool chờ, lệnh Bash chờ (không phải lệnh kiểm), đọc tệp trong thư mục tạm (output nền)."""
    if tool in WAIT_TOOLS:
        return True
    if tool == "Bash":
        return not gate and isinstance(cmd, str) and bool(WAIT_RE.search(cmd))
    return tool == "Read" and path is not None and path.startswith(TEMP_DIRS)


def mode(env: Mapping[str, str] = os.environ) -> str:
    """Chế độ từ `XT_PROGRESS_SIGNALS`; vắng → `observe`; giá trị lạ → `off` (không đoán ý người đặt)."""
    value = env.get(ENV, "").strip().lower() or DEFAULT_MODE
    return value if value in MODES else "off"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:16]


def _text(content: object) -> str:
    if isinstance(content, str):
        return content
    items = content if isinstance(content, list) else []
    return "\n".join(b["text"] for b in items if isinstance(b, dict) and isinstance(b.get("text"), str))


def _norm_args(name: str, args: Doc) -> str:
    cmd = args.get("command")
    if name == "Bash" and isinstance(cmd, str):
        return " ".join(cmd.split())
    kept = {k: v for k, v in args.items() if k not in DROP_ARGS}
    return json.dumps(kept, sort_keys=True, ensure_ascii=False, default=str)


def make_call(name: object, inp: object, error: bool, text: str) -> Call:
    """Lời gọi tool + kết quả → `Call` đã băm. Chữ ký lỗi của lệnh kiểm như `loop record` (bỏ dòng `Exit code N` của
    host để transcript và payload hook cho cùng chữ ký)."""
    tool = ingest._tool(name)
    args = inp if isinstance(inp, dict) else {}
    cmd = args.get("command")
    gate = tool == "Bash" and isinstance(cmd, str) and bool(xt.TRIAGE_LOCAL_GATE_RE.search(cmd))
    raw = args.get("file_path", args.get("notebook_path"))
    path = raw if isinstance(raw, str) else None
    body = xt.EXIT_CODE_LINE_RE.sub("", text)
    return Call(
        tool=tool,
        key=_sha(f"{tool}\0{_norm_args(tool, args)}"),
        path=path,
        window=tuple(str(args.get(k)) for k in ingest.WINDOW_KEYS),
        gate=gate,
        error=error,
        result=_sha(text),
        sig=xt.failure_signature("", 1, body) if gate and error else None,
        wait=is_wait(tool, cmd, path, gate),
    )


def tail_lines(path: Path, limit: int | None, cap: int = ingest.LINE_CAP) -> Iterator[bytes]:
    """Dòng của `path` (chỉ `limit` byte cuối, bỏ dòng dở đầu; None = cả tệp); dòng dài hơn `cap` bỏ. Không phải tệp
    thường (FIFO, thư mục) → không đọc."""
    if not path.is_file():
        return
    with path.open("rb") as fh:
        size = fh.seek(0, os.SEEK_END)
        start = 0 if limit is None else max(0, size - limit)
        fh.seek(start)
        if start:
            fh.readline()
        while line := fh.readline(cap + 1):
            if len(line) <= cap:
                yield line
                continue
            while line and not line.endswith(b"\n"):
                line = fh.readline(cap + 1)


def _record(raw: bytes) -> list[Any]:
    if b'"tool_use"' not in raw and b'"tool_result"' not in raw:
        return []
    try:
        rec = json.loads(raw)
    except (ValueError, RecursionError):
        return []
    msg = rec.get("message") if isinstance(rec, dict) else None
    content = msg.get("content") if isinstance(msg, dict) else None
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def parse(lines: Iterable[bytes]) -> tuple[list[Call], set[str]]:
    """(lời gọi đã có kết quả theo thứ tự gọi, id đã có kết quả). Dòng hỏng/khác loại bỏ qua."""
    uses: dict[str, tuple[object, object]] = {}
    results: dict[str, tuple[bool, str]] = {}
    for raw in lines:
        for block in _record(raw):
            bid, rid = block.get("id"), block.get("tool_use_id")
            if block.get("type") == "tool_use" and isinstance(bid, str):
                uses.setdefault(bid, (block.get("name"), block.get("input")))
            elif block.get("type") == "tool_result" and isinstance(rid, str):
                results.setdefault(rid, (block.get("is_error") is True, _text(block.get("content"))))
    calls = [make_call(*use, *results[bid]) for bid, use in uses.items() if bid in results]
    return calls, set(results).intersection(uses)


@dataclasses.dataclass
class Tracker:
    """Máy trạng thái bốn tín hiệu; `now` là giá trị sau lời gọi cuối, `peak` là lớn nhất đã gặp."""

    calls: int = 0
    epoch: int = 0  # số lần sửa tệp thành công
    world: int = 0  # sửa tệp + lời gọi chờ: thế giới có thể đã đổi (so lặp)
    since_change: int = 0
    changed: bool = False
    last: dict[str, tuple[str, int, int]] = dataclasses.field(default_factory=dict)  # key → (kết quả, epoch, chuỗi)
    fails: dict[str, tuple[str | None, int, int]] = dataclasses.field(default_factory=dict)  # key → (chữ ký, epoch, n)
    outcome: dict[str, str | None] = dataclasses.field(default_factory=dict)  # lệnh kiểm → None (xanh) | chữ ký
    reads: ingest.Run = dataclasses.field(default_factory=lambda: ingest.Run("", "", "", frozenset(), False))
    rereads: Counter[str] = dataclasses.field(default_factory=Counter)
    now: dict[str, int] = dataclasses.field(default_factory=lambda: dict.fromkeys(SIGNALS, 0))
    peak: dict[str, int] = dataclasses.field(default_factory=lambda: dict.fromkeys(SIGNALS, 0))

    def feed(self, call: Call) -> None:
        self.calls += 1
        if call.wait:  # chờ việc nền: không lặp, không đứng; lần gọi sau có thể thấy kết quả khác
            self.world += 1
            self.reads.bash_n += 1 if call.tool == "Bash" else 0
            self.now["repeat"] = 0
        else:
            prev = self.last.get(call.key)
            streak = prev[2] + 1 if prev and prev[:2] == (call.result, self.world) else 1
            self.last[call.key] = (call.result, self.world, streak)
            self.now["repeat"] = streak
            if call.gate:
                self._gate(call)
            self._read(call)
            self._stall(call)
        if call.tool in ingest.EDIT_TOOLS and not call.error:
            self.epoch += 1
            self.world += 1
        for name in SIGNALS:
            self.peak[name] = max(self.peak[name], self.now[name])

    def _gate(self, call: Call) -> None:
        if call.error:
            prev = self.fails.get(call.key)
            same = prev is not None and prev[0] == call.sig
            count = (prev[2] + (prev[1] != self.epoch)) if prev and same else 1
            self.fails[call.key] = (call.sig, self.epoch, count)
        else:
            self.fails.pop(call.key, None)
        self.now["same_failure"] = max((n for _, _, n in self.fails.values()), default=0)

    def _read(self, call: Call) -> None:
        if call.tool == "Bash":
            self.reads.bash_n += 1
        elif call.path is None:
            return
        elif call.tool in ingest.EDIT_TOOLS and not call.error:
            self.reads.read_state.pop(call.path, None)
            self.rereads.pop(call.path, None)
        elif call.tool == "Read" and ingest.read_kind(self.reads, call.path, call.window) == "repeat":
            self.rereads[call.path] += 1
        self.now["reread"] = max(self.rereads.values(), default=0)

    def _stall(self, call: Call) -> None:
        edited = call.tool in ingest.EDIT_TOOLS and not call.error
        moved = call.gate and (call.key not in self.outcome or self.outcome[call.key] != call.sig)
        if call.gate:
            self.outcome[call.key] = call.sig
        if edited or moved:
            self.changed, self.since_change = True, 0
        elif self.changed:
            self.since_change += 1
        self.now["stall"] = self.since_change


def track(calls: Iterable[Call]) -> Tracker:
    t = Tracker()
    for call in calls:
        t.feed(call)
    return t


def fired(values: dict[str, int], thresholds: dict[str, int] = THRESHOLDS) -> list[str]:
    return [name for name in SIGNALS if values.get(name, 0) >= thresholds[name]]


def advice(values: dict[str, int], names: list[str]) -> str:
    """Gợi ý cho `additionalContext` — chỉ thông tin, không lệnh dừng."""
    lines = [f"  - {HINTS[n].format(n=values[n])}" for n in names]
    return "\n".join(
        [
            "Tín hiệu tiến triển (CE-06, chỉ gợi ý — không dừng, không cắt Gate, maxTurns giữ nguyên):",
            *lines,
            "  gợi ý: đổi cách tiếp cận (nêu giả thuyết mới và cách kiểm trước khi sửa), tách việc nhỏ hơn, hoặc xin "
            "chuyển cấp (executor → executor-deep, hay câu hỏi mở cho phiên chính). Đang tiến triển thật thì cứ làm tiếp.",
        ]
    )


# --------------------------------------------------------------------------- hook


def transcript_of(d: Doc) -> Path | None:
    """Transcript của đúng agent sinh sự kiện: `agent_transcript_path`; có `agent_id` thì tệp subagent cạnh transcript
    phiên (`<phiên>/subagents/agent-<id>.jsonl`); còn lại transcript phiên."""
    own, main, agent = d.get("agent_transcript_path"), d.get("transcript_path"), d.get("agent_id")
    if isinstance(own, str) and own:
        return Path(own)
    if not isinstance(main, str) or not main:
        return None
    if isinstance(agent, str) and agent and "/" not in agent:
        return Path(main).with_suffix("") / "subagents" / f"agent-{agent}.jsonl"
    return Path(main)


def _payload_call(d: Doc) -> Call:
    text = "\n".join(s for v in (d.get("tool_response"), d.get("error")) for s in xt._hook_strings(v))
    return make_call(d.get("tool_name"), d.get("tool_input"), True, text)


def _task(base: Path, d: Doc, path: Path) -> str | None:
    """Lát của lần chạy: mã task trong mô tả giao việc (meta của subagent) rồi trong thư mục làm việc; đúng một task có
    trong PLAN → `<PLAN>/<task đầu lát>`; không rõ → None (không ghi sổ)."""
    meta = ingest.read_meta(path.with_name(path.name.removesuffix(".jsonl") + ".meta.json"))
    tasks = ingest.task_ids(meta.get("description")) or ingest.workdir_tasks({"cwd": d.get("cwd")})
    index = ingest.plan_index(base) if len(tasks) == 1 else {}
    task = next(iter(tasks)) if len(tasks) == 1 else ""
    return xt.slice_of(index[task], task) if task in index else None


def run_code(d: Doc) -> str:
    return _sha(f"{d.get('session_id') or ''}\0{d.get('agent_id') or ''}")[:12]


def event(hook: str, current: str, d: Doc, t: Tracker, values: dict[str, int]) -> Doc:
    role = d.get("agent_type")
    return {
        "hook": hook,
        "mode": current,
        "role": ingest._label(str(role).split(":")[-1], ingest.ROLE_RE) if role else "main",
        "calls": t.calls,
        "values": dict(values),
        "fired": fired(values),
        "thresholds": dict(THRESHOLDS),
    }


def on_hook(hook: str, d: Doc, base: Path, current: str, prior: str = "") -> str:
    """`failure` (PostToolUseFailure của lệnh kiểm): giá trị hiện tại kể cả lời gọi vừa đỏ; bật → ghi sổ, `warn` thì trả
    JSON ngữ cảnh (gộp với `prior` của triage-local). `stop` (SubagentStop): ghi tóm tắt đỉnh của lần chạy, không in."""
    path = transcript_of(d)
    if current == "off" or path is None:
        return ""
    calls, seen = parse(tail_lines(path, TAIL_BYTES if hook == "failure" else STOP_BYTES))
    if hook == "failure" and d.get("tool_use_id") not in seen:
        calls.append(_payload_call(d))
    t = track(calls)
    values = t.now if hook == "failure" else t.peak
    names = fired(values)
    sid = _task(base, d, path) if t.calls and (names or hook == "stop") else None
    if sid:
        ref = run_code(d) + (f":{t.calls}" if hook == "failure" else "")
        xt.slice_append(base, sid, "progress", SOURCE, ref, event(hook, current, d, t, values))
    return merge(prior, advice(values, names)) if hook == "failure" and current == "warn" and names else ""


def merge(prior: str, text: str) -> str:
    """Gộp gợi ý vào JSON `additionalContext` của triage-local (một đối tượng JSON trên stdout của hook)."""
    try:
        doc = json.loads(prior) if prior.strip() else {}
    except ValueError:
        doc = {}
    out = doc.get("hookSpecificOutput") if isinstance(doc, dict) else None
    ctx = out.get("additionalContext") if isinstance(out, dict) else None
    ctx = f"{ctx}\n{text}" if isinstance(ctx, str) and ctx else text
    return json.dumps(
        {"hookSpecificOutput": {"hookEventName": "PostToolUseFailure", "additionalContext": ctx}}, ensure_ascii=False
    )


def hook_main(hook: str, base: Path, stdin: str, env: Mapping[str, str] = os.environ) -> str:
    """Fail-open: payload rác, lỗi đọc/ghi → chuỗi rỗng (hook giữ output cũ)."""
    try:
        d = json.loads(stdin or "{}")
        if not isinstance(d, dict):
            return ""
        return on_hook(hook, d, base, mode(env), env.get("XT_PROGRESS_PRIOR", ""))
    except Exception:  # fail-open: hook không được làm phiên kẹt hay ồn
        return ""


# --------------------------------------------------------------------------- scan (số đo chọn ngưỡng)


def _cls(calls: list[Call]) -> str:
    """`green`: lệnh kiểm cuối của lần chạy xanh (lần chạy tiến triển tới kết quả); `red`: đỏ; `nogate`: không có."""
    last = next((c for c in reversed(calls) if c.gate), None)
    return "nogate" if last is None else ("red" if last.error else "green")


def _pct(values: list[int], q: float) -> int:
    return sorted(values)[min(len(values) - 1, int(q * len(values)))] if values else 0


def scan(root: Path) -> Doc:
    """Đỉnh mỗi tín hiệu của từng lần chạy, gộp theo (phạm vi, lớp kết quả): số lần chạy, p50/p90/p99/max, số lần chạy
    bật ở ngưỡng hiện hành. Chỉ số đếm, không nội dung, không đường dẫn."""
    peaks: dict[str, list[dict[str, int]]] = {}
    for path, run in ingest.discover(root, 0, 0):
        calls, _ = parse(tail_lines(path, None))
        if calls:
            peaks.setdefault(f"{run.scope}.{_cls(calls)}", []).append(track(calls).peak)
    out: Doc = {"thresholds": dict(THRESHOLDS)}
    for group, rows in sorted(peaks.items()):
        out[group] = {"runs": len(rows), "fired_runs": sum(bool(fired(r)) for r in rows)}
        for name in SIGNALS:
            col = [r[name] for r in rows]
            out[group][name] = {
                "p50": _pct(col, 0.5),
                "p90": _pct(col, 0.9),
                "p99": _pct(col, 0.99),
                "max": max(col),
                "fired": sum(v >= THRESHOLDS[name] for v in col),
            }
    return out


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="xt_progress.py", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="command", required=True)
    h = sub.add_parser("hook", help="đọc payload hook ở stdin (PostToolUseFailure: failure, SubagentStop: stop)")
    h.add_argument("event", choices=("failure", "stop"))
    h.add_argument("--project", default=".", help="gốc dự án (sổ lát, PLAN)")
    s = sub.add_parser("scan", help="số đo chọn ngưỡng trên thư mục transcript của host")
    s.add_argument("--project", default=".", help="gốc dự án (suy thư mục transcript)")
    s.add_argument("--transcripts", help="thư mục transcript (mặc định suy từ --project)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    base = Path(args.project).resolve()
    if args.command == "hook":
        out = hook_main(args.event, base, sys.stdin.read() if not sys.stdin.isatty() else "")
        if out:
            print(out)
        return 0
    root = Path(args.transcripts) if args.transcripts else ingest.default_transcripts(base)
    if not root.is_dir():
        print("✗ không thấy thư mục transcript của host (khai --transcripts)", file=sys.stderr)
        return 2
    print(json.dumps(scan(root), ensure_ascii=False, sort_keys=True, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
