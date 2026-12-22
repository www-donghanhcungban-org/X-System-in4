---
title: Git hook sàn chung
kind: index
updated: 2026-12-15
---

# Git hook sàn chung (ADR-0064 lát C)

> Sàn không phụ thuộc hook của công cụ agent: chạy với Claude Code, Codex, Gemini CLI, Cursor, Copilot CLI, Grok, OpenCode
> và người. `scripts/install.py` cài vào thư mục hook của repo (`git rev-parse --git-path hooks`, theo `core.hooksPath`)
> khi dự án chưa có hook riêng — hook không mang dòng `# xtemplates-git-hook` là của dự án, giữ nguyên, gộp tay.
> `git commit --no-verify` và `git push --no-verify` bỏ qua hook git. Ở Claude Code, hook Bash của khung tự chạy cổng commit
> nên cờ đó không tắt được cổng; adapter của host khác chặn (`deny`) `git commit --no-verify` vì host đó chỉ có git hook, và
> chặn cả `git push --no-verify`/`core.hooksPath`; người dùng gõ tay thì tự chịu (hook git không có cách tự bảo vệ).

| File | Chạy khi | Làm gì |
|---|---|---|
| [`pre-commit`](pre-commit) | `git commit` | `dev-task.sh gate-fast` (hay `gate` khi `commit_gate: full`); bỏ qua trong phiên Claude Code đã có hook Bash của khung (D-309) |
| [`commit-msg`](commit-msg) | `git commit` | `guard.py commit-msg`: subject ≤ 100 ký tự (`LOOP-HARNESS-029`), không ghi công AI khi `ai_attribution: forbid` (`LOOP-HARNESS-027`) |
| [`pre-push`](pre-push) | `git push` | không đẩy thẳng `main`/`master` (hay `XT_MAIN_BRANCH`), không đẩy đè, không xoá nhánh từ xa |

Ca biên của `pre-push` (hook chạy cho mọi remote, kể cả fork, và không phân biệt tên ref):

- Xoá **tag** bằng push (`git push origin :refs/tags/v1`) cũng bị chặn, và thông báo vẫn ghi "không xoá nhánh từ xa refs/tags/v1" vì hook
  chỉ thấy ref đích bị xoá (sha cục bộ toàn số 0), không phân biệt nhánh với tag; muốn xoá tag thì làm ở nơi có quyền, không qua hook này.
- Áp cho **mọi** remote đẩy tới (origin, fork, remote phụ): quy tắc theo tên nhánh đích, không theo remote.
