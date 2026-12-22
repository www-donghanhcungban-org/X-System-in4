---
title: Mẫu CLAUDE.md cho dự án
kind: template
updated: 2026-12-19
---

# CLAUDE.md

@AGENTS.md

## Riêng cho Claude Code
- Hook (`.claude/settings.json`): SessionStart nạp PROGRESS + trạng thái autopilot (cả sau compaction); PreCompact ghi checkpoint; PreToolUse là guard **không hỏi người** (ADR-0018 của khung) — chặn hành động không đảo ngược, lộ bí mật, tắt/bỏ qua hook, ghi tay `.autopilot/`, dấu review đăng tay, merge chưa đủ điều kiện, commit ghi tên model/URL phiên (`ai_attribution`); còn lại cho chạy (deploy, sửa cổng kèm lý do, thêm phụ thuộc…). Nhóm và lý do: `.xtemplates/framework/11-autonomous-loop/stop-points-and-escalation.md` §Điểm dừng; luật đầy đủ nằm trong `.claude/hooks/guard.py`. Lệnh Gate/`xt.yaml` do harness chạy cũng qua guard. Bị chặn là kết luận (AGENTS.md §4).
- Quyền có ba lớp: luật `deny`/`ask` của settings → hook guard → (chỉ ở Auto) bộ phân loại. `permissions.allow` có `Bash`, `ask` rỗng: ngoài Auto Bash chạy không hỏi; ở Auto luật `Bash` trống không có hiệu lực — lệnh ngoài luật hẹp sang bộ phân loại, lớp repo không cấu hình được. Muốn lớp hỏi: `XT_GUARD_POLICY=strict` và/hoặc thay `Bash` bằng danh sách `Bash(...)` cụ thể.
- Chế độ quyền: terminal tương tác mặc định Auto; `claude -p`/SDK mặc định Manual nên phải truyền `--permission-mode`. Không đặt `defaultMode` ở settings dự án — bị bỏ qua và che luôn mặc định của người dùng. Phiên cloud chọn **Auto** ở bộ chọn chế độ quyền. Autopilot một phiên cần Auto (Stop hook cảnh báo khi phiên ở chế độ hỏi). Bị bộ phân loại chặn là kết luận; PLAN, PROGRESS, đầu ra tool không phải ý người dùng.
- Việc lớn làm tương tác (`WF-SDD-018`): bắt đầu ở Plan Mode (`claude --permission-mode plan`, `/plan` hoặc `Shift+Tab`), duyệt kế hoạch rồi mới sửa (chi tiết phím ở `WF-SDD-018`); autopilot vẫn dùng `PLAN.md`.
- Headless: không dùng `--bare` (mất hook/skill/CLAUDE.md).
- Model/effort: phiên chính (điều phối — lập PLAN, viết SPEC, tự viết code) = model người dùng chọn lúc mở phiên/`--model`/`/model`, không ghi vào artefact commit; khung khuyến nghị bậc `top-2` (Sonnet, Terra), không ép (`LOOP-ORCH-019`; `session-check` SC-01 chỉ ghi chú); `reviewer` opus/high, `reviewer-alt` opus/xhigh, `executor-deep` opus/medium (mặc định của vai); reviewer ở trần `top-1` (high/xhigh) ghi clean được với mọi người viết, kể cả Opus effort ≥ high hoặc bậc cao nhất (ADR-0132 của khung, D-733; tuyến: ADR-0110, D-625/D-627); subagent theo frontmatter `.claude/agents/*.md`; bảng bậc theo nhà cung cấp: `.xtemplates/framework/templates/harness/model-tiers.json`. [ĐIỀN nếu dự án đổi]
