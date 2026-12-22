#!/usr/bin/env bash
# session-start.sh — SessionStart hook (startup|resume|clear|compact).
# Nạp NGẮN GỌN trạng thái để phiên tiếp tục đúng chỗ: 4 mục của PROGRESS.md, verdict autopilot (từ bằng chứng trên
# đĩa), git branch/dirty/3 commit, và nhắc đọc AGENTS.md.
# Tổng additionalContext ≤ 9 800 ký tự: vượt 10 000 thì Claude Code thay cả chuỗi bằng đường dẫn tệp + 2 000 ký tự đầu
# (AUD-HAR-461), nên khối Autopilot (≤ 2 400)/Git (tên nhánh, repo ≤ 200; log ≤ 1 200)/luật dựng trước, PROGRESS lấy
# phần ngân sách còn lại theo thứ tự ưu tiên mục (ADR-0125); khối Luật lõi (≤ 1 200), khối Phiên (session-check,
# ≤ 1 800) rồi khối Quyền (perm-check, ≤ 900) chỉ lấy chỗ còn sau cùng.
# Cần python3 (như `utf8_head`, `context_output`); thiếu thì hook không in gì. Chỉ đọc, không đổi gì. Fail-open.
set -uo pipefail
. "$(dirname "$0")/_lib.sh"

# Hai trần của `xt.py progress-check`, đo bằng ký tự (test ghim bằng PROGRESS_MAX_CHARS/PROGRESS_PRIORITY_MAX_CHARS; phép
# tính ở ADR-0125): PROGRESS_LIMIT_CHARS=8800, PROGRESS_PRIORITY_CHARS=5000. Hook không cắt theo hai trần này mà theo
# ngân sách còn lại, nên hai số chỉ ghi ở chú thích để test đọc (gán biến không dùng thì shellcheck SC2034 đỏ).
# Chỉ lấy các mục "Đang làm / Tiếp theo / Quyết định / Bàn giao" (và tiêu đề); không chặn trước theo byte: bước ghép cuối
# phải thấy cả tệp để nhường mục Quyết định trước khi cắt (chặn byte từng làm mất mục Bàn giao lặng lẽ khi Quyết định
# phình — review #1007). Nội dung đi qua stdin, không qua đối số, nên không vướng trần độ dài đối số.
# Chuẩn hoá NFC trước awk: PROGRESS.md dạng NFD (soạn trên macOS) không khớp tên mục → mất cả 4 mục.
progress_block() {
  [ -f "$XT_ROOT/PROGRESS.md" ] || return 0
  local prog
  prog="$(python3 -I -S -c 'import sys, unicodedata; sys.stdout.write(unicodedata.normalize("NFC", sys.stdin.read()))' \
    < "$XT_ROOT/PROGRESS.md" 2>/dev/null | awk '
    /^## /{keep = ($0 ~ /Đang làm|Tiếp theo|Quyết định|Bàn giao/)}
    NR==1 || keep {print}
  ')"
  [ -n "$prog" ] || prog="$(cat "$XT_ROOT/PROGRESS.md" 2>/dev/null)"
  printf '%s' "$prog"
}

payload="$(cat 2>/dev/null)" || payload=""
rest=""
XT="$(xt_py)" || true
if [ -n "${XT:-}" ] && [ -f "$XT_ROOT/.autopilot/state.json" ]; then
  status="$(py_run "$XT" loop status 2>/dev/null)" || status='không đọc được trạng thái'
  # Quá 2 400 ký tự: giữ dòng verdict đầu (chặn ở 1 200 ký tự kèm "…"), bỏ các dòng giữa, giữ nguyên các dòng cuối còn
  # vừa (dòng checkpoint); dòng cuối dài hơn phần còn lại thì giữ phần đầu của nó kèm "…"; chỉ một dòng thì cắt cụt kèm "…".
  status="$(printf '%s' "$status" | python3 -I -S -c '
import sys
t = sys.stdin.buffer.read().decode("utf-8", "replace")
n = int(sys.argv[1])
if len(t) > n:
    mark = "\n[… đã cắt giữa …]\n"
    lines = t.split("\n")
    if len(lines) == 1:
        t = t[: n - 1] + "…"
    else:
        first = lines[0]
        if len(first) > n // 2:  # dòng verdict có thể rất dài (lý do dán nguyên văn, nhiều việc chờ người): chặn nửa trần
            first = first[: n // 2 - 1] + "…"
        keep = n - len(first) - len(mark)
        tail, size = [], 0
        for line in reversed(lines[1:]):
            need = len(line) + (1 if tail else 0)  # chỉ các dòng nối sau dòng cuối mới tốn thêm một ký tự xuống dòng
            if size + need > keep:
                break
            tail.insert(0, line)
            size += need
        if not tail:
            tail = [lines[-1][: keep - 1] + "…"]
        t = first + mark + "\n".join(tail)
sys.stdout.buffer.write(t.encode("utf-8", "replace"))
' 2400 2>/dev/null)" || status='không đọc được trạng thái'
  rest+="===== Autopilot =====
$status

"
fi

if git -C "$XT_ROOT" rev-parse --git-dir >/dev/null 2>&1; then
  branch="$(git -C "$XT_ROOT" branch --show-current 2>/dev/null)"
  # Tên repo: đuôi URL remote origin (bỏ .git), không có remote thì tên thư mục gốc (LOOP-HARNESS-028).
  repo="$(git -C "$XT_ROOT" remote get-url origin 2>/dev/null | sed -e 's#/*$##' -e 's#\.git$##' -e 's#.*[/:]##')"
  [ -n "$repo" ] || repo="$(basename "$XT_ROOT")"
  # Tên nhánh/repo dài bất thường không được ăn ngân sách PROGRESS: cắt 200 byte và thêm "…"; nhánh đã cắt thì không gợi ý
  # tên phiên (tên cắt sẽ sai).
  branch_cut=""
  short="$(printf '%s' "$branch" | utf8_head 200)"
  if [ "$short" != "$branch" ]; then branch="${short}…"; branch_cut=1; fi
  short="$(printf '%s' "$repo" | utf8_head 200)"
  if [ "$short" != "$repo" ]; then repo="${short}…"; branch_cut=1; fi
  if [ -n "$branch_cut" ]; then
    name_hint="Tên phiên: \"<Tên repo> — <tên nhánh>\" (tên repo hoặc nhánh quá dài nên đã cắt khi hiển thị; lấy tên thật bằng git)."
  elif [ -n "$branch" ] && [ "$branch" != "main" ] && [ "$branch" != "master" ]; then
    name_hint="Tên phiên: \"$repo — $branch\" — đặt ngay nếu phiên chưa mang tên này (Claude Code: /rename; phiên cloud: tool set_session_title)."
  else
    name_hint="Tên phiên: \"$repo — <nhánh>\" — tạo nhánh làm việc (<type>/<mô-tả-ngắn>) rồi đặt tên phiên (Claude Code: /rename; phiên cloud: tool set_session_title)."
  fi
  rest+="===== Git =====
Branch: $branch
$name_hint
Chưa commit: $(git -C "$XT_ROOT" status --short 2>/dev/null | wc -l | tr -d ' ') file
$(git -C "$XT_ROOT" log --oneline -3 2>/dev/null | utf8_head 1200)

"
fi

# Quyền (SPEC-perm-check §3.1): chỉ kiểm cục bộ, chỉ dòng WARN/FAIL/UNK, ≤ 900 ký tự (xt_perm cắt; 2 700 byte ở đây là
# lưới đỡ cho xt.py lạ). Lỗi, xt.py cũ chưa có lệnh hay thiếu python → không in gì. Khối này xếp SAU PROGRESS: chỉ lấy
# chỗ còn trong 9 800 (cuối tệp), không lấn ngân sách mục ưu tiên của ADR-0125. Đường lùi: xoá khối này và khối nối cuối.
perm=""
if [ -n "${XT:-}" ]; then
  perm="$(printf '%s' "$payload" | py_run "$XT" perm-check --hook 2>/dev/null | utf8_head 2700)" || perm=""
fi
# Phiên (SPEC-session-check §2.1, T-5757): chỉ dòng lệch, ≤ 1 800 ký tự (xt_session cắt). Lưới đỡ byte tính cho CẢ hai
# khối đi chung lệnh (1 200 + 1 800 ký tự, ≤ 4 byte UTF-8 mỗi ký tự, + dòng trống ≈ 12 002 byte): lưới cũ 5 400 cắt giữa
# dòng khi khối nhiều chữ có dấu (D-898). Lưới chỉ đỡ xt.py lạ; chỗ thật vẫn do vòng nối theo dòng nguyên bên dưới. Lệch SPEC
# có chủ ý: SPEC đặt khối lên đầu, ở đây xếp sau PROGRESS như khối Quyền để giữ ngân sách mục ưu tiên của ADR-0125.
# Khối Luật lõi (SPEC §2.3, T-5758) đi cùng lệnh, trước dòng trống đầu tiên: mọi nguồn (kể cả `compact`), dòng lấy từ
# `core_rules` của hồ sơ, ≤ 1 200 ký tự (xt_session cắt). Tách ra để khối Luật lõi lấy chỗ trước, mỗi khối cắt riêng.
sess=""
core=""
if [ -n "${XT:-}" ]; then
  sess="$(printf '%s' "$payload" | py_run "$XT" session-check --hook 2>/dev/null | utf8_head 12100)" || sess=""
fi
case "$sess" in
  *$'\n\n'*) core="${sess%%$'\n\n'*}"; sess="${sess#*$'\n\n'}" ;;
esac

fw="framework"; [ -d "$XT_ROOT/.xtemplates/framework" ] && fw=".xtemplates/framework"
rest+="Luật vận hành: AGENTS.md ở gốc dự án (Claude Code đã nạp qua CLAUDE.md; agent khác tự đọc); chạy autopilot thì đọc thêm $fw/11-autonomous-loop/README.md. Khi người dùng nhắn \"tiếp tục\": nối tiếp mục Đang làm/Bàn giao ở trên, không hỏi lại điều đã có trong file."

ctx="$rest"
prog="$(progress_block)"
if [ -n "$prog" ]; then
  # Ngân sách PROGRESS = 9 800 trừ phần còn lại, đo bằng ký tự trong Python (đọc UTF-8 tường minh, không phụ thuộc
  # LANG: `${#rest}` đếm byte khi locale trống). Thiếu chỗ thì (ADR-0125): (1) thay thân mục Quyết định bằng một dòng trỏ
  # tệp; (2) cắt đuôi mục Tiếp theo, giữ nguyên dòng 1, Đang làm và Bàn giao; (3) vẫn vượt (không có mục Tiếp theo, hoặc
  # Đang làm/Bàn giao tự quá dài) thì cắt từ cuối như cũ. Cắt thì nối một dấu để phiên sau biết còn phần chưa đọc.
  ctx="$(printf '%s' "$prog" | python3 -I -S -c '
import sys
prog = sys.stdin.buffer.read().decode("utf-8", "replace")
prog, rest = "\n".join(prog.splitlines()), sys.argv[1]  # CRLF → LF: đếm như `progress-check` (splitlines)
head = "===== PROGRESS.md (trạng thái phiên trước) =====\n"
note = "\n[đã cắt phần cuối PROGRESS.md — đọc cả tệp]"
skip = "[mục Quyết định không nạp vì thiếu chỗ — đọc PROGRESS.md]"
budget = 9800 - len(rest) - len(head) - 2
blocks = []
for line in prog.split("\n"):
    if line.startswith("## ") or not blocks:
        blocks.append([])
    blocks[-1].append(line)
blocks = ["\n".join(b) for b in blocks]
if len(prog) > budget:
    blocks = [b.split("\n", 1)[0] + "\n" + skip if b.startswith("## ") and "Quyết định" in b.split("\n", 1)[0] else b
              for b in blocks]
    prog = "\n".join(blocks)
nxt = [i for i, b in enumerate(blocks) if b.startswith("## ") and "Tiếp theo" in b.split("\n", 1)[0]]
if len(prog) > budget and nxt:
    keep = budget - (len(prog) - len(blocks[nxt[0]])) - len(note)
    if keep >= 0:
        blocks[nxt[0]] = blocks[nxt[0]][:keep] + note
        prog = "\n".join(blocks)
if len(prog) > budget:
    prog = prog[: max(budget - len(note), 0)] + note
sys.stdout.buffer.write((head + prog + "\n\n" + rest).encode("utf-8", "replace"))
' "$rest" 2>/dev/null)" || ctx="$rest"
fi

for blk in "$core" "$sess" "$perm"; do
  [ -n "$blk" ] || continue
  # Nối khối luật lõi, khối phiên rồi khối quyền theo dòng nguyên vẹn vào chỗ còn lại của 9 800 ký tự; không vừa cả tiêu đề và một dòng
  # thì bỏ cả khối.
  joined="$(python3 -I -S -c '
import sys
ctx, perm = sys.argv[1], sys.argv[2]
room, keep = 9800 - len(ctx) - 2, []
for line in perm.split("\n"):
    if len("\n".join(keep + [line])) > room:
        break
    keep.append(line)
sys.stdout.buffer.write((ctx + ("\n\n" + "\n".join(keep) if len(keep) > 1 else "")).encode("utf-8", "replace"))
' "$ctx" "$blk" 2>/dev/null)" && ctx="$joined"
done

context_output SessionStart "$ctx"
exit 0
