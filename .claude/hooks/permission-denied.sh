#!/usr/bin/env bash
# permission-denied.sh — hook PermissionDenied (T-5261, D-721). Chạy khi bộ phân loại của chế độ Auto từ chối một lời gọi
# tool (kể cả từ chối không có phán quyết); không chạy khi guard chặn, luật `deny` khớp hay người từ chối hộp thoại.
# Chỉ ghi sổ siêu dữ liệu qua `xt.py loop denied` (`.autopilot/denials.jsonl`, không lưu nguyên tool_input).
# KHÔNG BAO GIỜ in gì ra stdout: đầu ra duy nhất của hook này là `retry: true` — khung không thúc agent thử lại điều vừa
# bị từ chối (LOOP-STOP-025). Fail-open: thiếu python3/xt.py hay lỗi → bỏ qua; luôn exit 0.
set -uo pipefail
. "$(dirname "$0")/_lib.sh"

payload="$(cat)"
command -v python3 >/dev/null 2>&1 || exit 0
XT="$(xt_py)" || exit 0
printf '%s' "$payload" | CLAUDE_PROJECT_DIR="$XT_ROOT" py_run "$XT" loop denied >/dev/null 2>&1 || true
exit 0
