#!/usr/bin/env bash
# subagent-start.sh — hook SubagentStart (T-5294, AUD-HAR-751(a), AUD-HAR-750). Mỗi lần một subagent bắt đầu chạy, xoá bản
# hand-back `subagent-handback.sh` đã lưu cho đúng cặp (session_id, agent_id): bản đó là của lần chạy trước cùng
# `agent_id` (SubagentStop không chạy để dọn, rồi resume). Không xoá thì lần sau kết thúc mà không gọi tool nào vẫn bị
# `subagent-stop.sh` dùng nhầm báo cáo cũ (transcript chỉ thêm lượt `isMeta` rồi lời kết — không có bằng chứng "cũ" để
# luật T-5277 bắt). Cùng thư mục, cùng khoá với `subagent-handback.sh`: `<tempdir>/xt-handback-<uid>/` (thư mục 700 của
# chính người dùng; symlink/chủ khác/quyền rộng → không đụng), tệp sha256(session_id, agent_id).json; không tạo thư mục.
# Mọi loại agent (khoá đã riêng theo agent). Không in gì, luôn exit 0; payload rác, thiếu `agent_id`, lỗi xoá, thiếu
# python3 → bỏ qua (fail-open, ADR-0002: lỗi thì subagent vẫn chạy, `subagent-stop.sh` còn luật T-5277).
set -uo pipefail

payload="$(cat)"
command -v python3 >/dev/null 2>&1 || exit 0
printf '%s' "$payload" | python3 -I -S -B -c '
import hashlib, json, os, stat, sys, tempfile

d = json.load(sys.stdin)
agent = d.get("agent_id") if isinstance(d, dict) else None
if not isinstance(agent, str) or not agent:
    sys.exit(0)
base = os.path.join(tempfile.gettempdir(), f"xt-handback-{os.getuid()}")
st = os.lstat(base)
if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
    sys.exit(0)
key = hashlib.sha256((str(d.get("session_id") or "") + "\0" + agent).encode()).hexdigest()
os.unlink(os.path.join(base, key + ".json"))
' >/dev/null 2>&1
exit 0
