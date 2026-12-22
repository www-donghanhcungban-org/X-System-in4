#!/usr/bin/env bash
# subagent-stop.sh — hook SubagentStop (AUTO-02, D-068). Subagent `executor`/`executor-deep` dừng mà báo cáo cuối không có
# "lệnh + exit code" (vd `exit 0`, `exit code: 1`, `rc=0`) → `{"decision": "block"}`: subagent làm tiếp và bổ sung bằng
# chứng (P1 — "xanh" phải kèm exit code). Báo cáo lấy theo thứ tự: `tool_input.message` của lời gọi `SubagentHandback`
# (Auto, Claude Code ≥ 2.1.271 — khi đó `last_assistant_message` chỉ là lời kết; `subagent-handback.sh` lưu theo
# session_id + agent_id, hook này đọc rồi xoá — T-5262; bản lưu là của lần chạy trước khi trong `agent_transcript_path`
# assistant còn gọi tool SAU lời gọi `SubagentHandback` mang đúng `tool_use_id` của bản lưu — bản lưu không có id thì
# khi có lời gọi tool mang timestamp sau giờ lưu — → bỏ, không dùng cho lần này — T-5277; transcript thiếu, không phải
# tệp thường, chưa có lời gọi đó thì giữ bản lưu như cũ) → `last_assistant_message` → lượt assistant cuối của
# `agent_transcript_path`. Chặn MỘT lần: lượt do chính hook này kích (`stop_hook_active`) thì cho dừng — phiên chính vẫn
# kiểm bằng `loop record`, không để subagent kẹt vòng. Subagent khác, payload rác, không đọc được báo cáo, thiếu python3
# → không in gì (fail-open). Luôn exit 0.
set -uo pipefail

payload="$(cat)"
command -v python3 >/dev/null 2>&1 || exit 0
printf '%s' "$payload" | python3 -I -S -B -c '
import datetime, hashlib, json, os, re, stat, sys, tempfile

EXIT_RE = re.compile(r"\b(?:exit(?:[ _-]?(?:code|status))?|rc|mã thoát)\b\W{0,3}-?\d+", re.IGNORECASE)
EXECUTORS = {"executor", "executor-deep"}


def transcript_text(path):
    text = ""
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            m = e.get("message") if isinstance(e, dict) and e.get("type") == "assistant" else None
            parts = m.get("content") if isinstance(m, dict) else None
            got = [p.get("text", "") for p in parts if isinstance(p, dict) and p.get("type") == "text"] if isinstance(parts, list) else []
            text = "\n".join(got) or text
    return text


def epoch(ts):
    """Giờ ISO 8601 → giây epoch; không có múi giờ thì coi là UTC (transcript ghi `Z`). Hỏng → None."""
    try:
        t = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        return None
    return (t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)).timestamp()


def handback_stale(rec, path):
    """Bản lưu là của lần chạy trước cùng `agent_id` (T-5277): sau lời gọi `SubagentHandback` mang `tool_use_id` của
    bản lưu, assistant còn gọi tool (lần chạy sau đã làm tiếp); bản lưu không có id thì một lời gọi tool mang timestamp
    sau `saved_at`. Dựa vào lời gọi tool chứ không vào lượt `user`: việc giao tiếp và thông báo nền đều là lượt `isMeta`.
    Không có bằng chứng (transcript thiếu, không phải tệp thường, lời gọi chưa ghi kịp) → còn mới, như T-5262."""
    tid, saved = rec.get("tool_use_id"), rec.get("saved_at")
    tid = tid if isinstance(tid, str) and tid else None
    if tid is None and (isinstance(saved, bool) or not isinstance(saved, (int, float))):
        return False
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    except (OSError, ValueError):
        return False
    if not stat.S_ISREG(os.fstat(fd).st_mode):  # FIFO/thiết bị/thư mục: không đọc (FIFO không bên ghi làm treo)
        os.close(fd)
        return False
    with os.fdopen(fd, encoding="utf-8", errors="replace") as fh:
        seen = False
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if not isinstance(e, dict) or e.get("type") != "assistant":
                continue
            m = e.get("message")
            parts = m.get("content") if isinstance(m, dict) else None
            calls = [p for p in parts if isinstance(p, dict) and p.get("type") == "tool_use"] if isinstance(parts, list) else []
            if not calls:
                continue
            if tid is None:
                ts = epoch(e.get("timestamp"))
                if ts is not None and ts > saved:
                    return True
            elif seen:
                return True
            else:
                seen = any(p.get("id") == tid for p in calls)
    return False


def handback_text(d):
    """Báo cáo `SubagentHandback` do `subagent-handback.sh` lưu (T-5262); đọc xong xoá. Không có/không an toàn → chuỗi rỗng."""
    agent = d.get("agent_id")
    if not isinstance(agent, str) or not agent:
        return ""
    base = os.path.join(tempfile.gettempdir(), f"xt-handback-{os.getuid()}")
    try:
        st = os.lstat(base)
    except OSError:
        return ""
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        return ""
    key = hashlib.sha256((str(d.get("session_id") or "") + "\0" + agent).encode()).hexdigest()
    path = os.path.join(base, key + ".json")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError:
        return ""
    try:
        with os.fdopen(fd, encoding="utf-8") as fh:
            got = json.load(fh)
    except ValueError:
        got = None
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
    msg = got.get("message") if isinstance(got, dict) else None
    if not isinstance(msg, str) or handback_stale(got, str(d.get("agent_transcript_path") or "")):
        return ""
    return msg


d = json.load(sys.stdin)
if not isinstance(d, dict) or str(d.get("agent_type") or "").split(":")[-1] not in EXECUTORS:
    sys.exit(0)
msg = handback_text(d)  # đọc cả khi `stop_hook_active` để xoá tệp đã lưu
if d.get("stop_hook_active"):
    sys.exit(0)
if not msg.strip():
    msg = d.get("last_assistant_message")
if not isinstance(msg, str) or not msg.strip():
    msg = transcript_text(str(d.get("agent_transcript_path") or ""))
if msg.strip() and not EXIT_RE.search(msg):
    print(json.dumps({"decision": "block", "reason": (
        "Báo cáo executor thiếu lệnh + exit code (AUTO-02, P1): ghi từng lệnh đã chạy kèm exit code thật "
        "(vd `python3 -m unittest … → exit 0`); chưa chạy được thì ghi rõ lý do và exit code của lần thử.")},
        ensure_ascii=False))
' 2>/dev/null
# T-5506 (CE-06): tóm tắt tín hiệu tiến triển của lần chạy (mọi loại agent) vào sổ lát — chỉ quan sát, không in, không
# đổi quyết định trên; `XT_PROGRESS_SIGNALS=off`, thiếu xt.py/xt_progress.py, lỗi → bỏ qua.
. "$(dirname "$0")/_lib.sh"
if [ "${XT_PROGRESS_SIGNALS:-observe}" != off ] && XT="$(xt_py)" && [ -f "$(dirname "$XT")/xt_progress.py" ]; then
  printf '%s' "$payload" | py_run "$(dirname "$XT")/xt_progress.py" hook stop --project "$XT_ROOT" >/dev/null 2>&1
fi
exit 0
