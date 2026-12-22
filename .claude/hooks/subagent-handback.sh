#!/usr/bin/env bash
# subagent-handback.sh — hook PostToolUse matcher `SubagentHandback` (T-5262, AUTO-02). Ở chế độ Auto (Claude Code
# ≥ 2.1.271) subagent nộp báo cáo qua tool `SubagentHandback`: báo cáo là `tool_input.message`, còn
# `last_assistant_message` của SubagentStop chỉ là lời kết (tài liệu hooks, đọc 2026-12-04). Hook này lưu báo cáo của
# `executor`/`executor-deep` để `subagent-stop.sh` kiểm đúng chỗ. Lưu ở `<tempdir>/xt-handback-<uid>/` (thư mục 700 của
# chính người dùng, symlink/chủ khác/quyền rộng → bỏ qua), tệp 600 tên = sha256(session_id, agent_id), ghi nguyên tử;
# `subagent-stop.sh` đọc rồi xoá. Bản ghi kèm `tool_use_id` và giờ lưu `saved_at` để `subagent-stop.sh` nhận ra báo cáo
# cũ của lần chạy trước cùng `agent_id` (SubagentStop không chạy để dọn, rồi resume — T-5277). Không in gì, luôn exit 0;
# payload rác, thiếu `agent_id`, lỗi ghi, thiếu python3 → bỏ qua (fail-open: SubagentStop rơi về `last_assistant_message`).
set -uo pipefail

payload="$(cat)"
command -v python3 >/dev/null 2>&1 || exit 0
printf '%s' "$payload" | python3 -I -S -B -c '
import hashlib, json, os, stat, sys, tempfile, time

EXECUTORS = {"executor", "executor-deep"}

d = json.load(sys.stdin)
if not isinstance(d, dict) or d.get("tool_name") != "SubagentHandback":
    sys.exit(0)
if str(d.get("agent_type") or "").split(":")[-1] not in EXECUTORS:
    sys.exit(0)
agent, session = d.get("agent_id"), d.get("session_id")
ti = d.get("tool_input")
msg = ti.get("message") if isinstance(ti, dict) else None
if not isinstance(agent, str) or not agent or not isinstance(msg, str) or not msg.strip():
    sys.exit(0)
base = os.path.join(tempfile.gettempdir(), f"xt-handback-{os.getuid()}")
try:
    os.mkdir(base, 0o700)
except FileExistsError:
    pass
st = os.lstat(base)
if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
    sys.exit(0)
key = hashlib.sha256((str(session or "") + "\0" + agent).encode()).hexdigest()
fd, tmp = tempfile.mkstemp(dir=base, prefix=".tmp-")
try:
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        rec = {"message": msg, "saved_at": time.time()}
        if isinstance(d.get("tool_use_id"), str) and d["tool_use_id"]:
            rec["tool_use_id"] = d["tool_use_id"]
        json.dump(rec, fh, ensure_ascii=False)
    os.replace(tmp, os.path.join(base, key + ".json"))
except BaseException:
    os.unlink(tmp)
    raise
' >/dev/null 2>&1
exit 0
