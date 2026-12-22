#!/usr/bin/env bash
# stop-guard.sh — Stop hook. Khi autopilot đang bật, quyết định cho dừng hay bắt làm tiếp
# CHỈ từ bằng chứng trên đĩa (.autopilot/state.json + evidence/ + PLAN.md), không tin lời model.
# Toàn bộ logic ở `xt.py loop hook-stop` (có test). Hook này chỉ chuyển stdin và fail-open.
# Claude Code tự ngắt sau 8 lần chặn liên tiếp không có tool call (CLAUDE_CODE_STOP_HOOK_BLOCK_CAP).
# Nhánh chống dừng sớm (SPEC-session-check §2.5, T-5759, `xt_session.stop_nudge`): vòng KHÔNG bật mà PLAN còn task tự làm
# được → chặn một lần mỗi chuỗi Stop (`stop_hook_active` true → cho dừng, không đếm), ≤ 3 lượt liên tiếp không có
# `loop record`, sau đó báo một lần rồi ngừng nhắc; không bao giờ defer (D-898). `loop defer`/`loop block`/chờ người/
# hết ngân sách → cho dừng; `loop stop` chỉ có tác dụng khi vòng còn bật (vòng đã `done` giữ `done`). Vòng bật: luật cũ.
set -uo pipefail
. "$(dirname "$0")/_lib.sh"

payload="$(cat)"
# Chưa `loop init` (không có state.json): `loop hook-stop` chỉ trả rỗng → không khởi động python (~250 ms mỗi lần Stop
# ngoài autopilot; PLAN-3.12 T-1711). Đang trong lượt do chính Stop hook kích (stop_hook_active=true) vẫn phải kiểm lại
# bằng chứng — xt.py tự đếm vòng và có trần, nên không thoát sớm vì cờ đó.
[ -f "$XT_ROOT/.autopilot/state.json" ] || exit 0
XT="$(xt_py)" || exit 0
printf '%s' "$payload" | py_run "$XT" loop hook-stop 2>/dev/null || exit 0
exit 0
