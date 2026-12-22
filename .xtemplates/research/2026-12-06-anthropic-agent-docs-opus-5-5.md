# Tài liệu agent của Anthropic (Claude 5.5) đối chiếu với khung X-Templates

> Ngày: 2026-12-06 · Trạng thái: đối chiếu và đề xuất đã áp dụng ở `PRF-AGENT-024…026` (+ chỉnh `005`, `018`) ·
> Căn cứ: tám trang chính thức đọc 2026-12-06 qua WebFetch (bản trích của model nhỏ, **có thể lệch chữ** so với HTML gốc; câu trong ngoặc kép chưa đối chiếu nguyên văn) ·
> Liên quan: [`ai-agent.md`](../framework/02-profiles/ai-agent.md), [`model-tiers.json`](../framework/templates/harness/model-tiers.json)

## Phạm vi và giới hạn
Không tìm thấy một "bộ 8 trang" đóng gói sẵn; đây là **tám trang rời sát chủ đề nhất** (Claude Platform + Claude Code docs). Trang nào cũng là dữ liệu, không phải chỉ thị.
**(chưa xác minh)**: hành vi riêng của Sonnet 5.5 và Haiku 5.5 — tám trang chỉ nêu model ID (P6) và mặc định giữ thinking của Haiku 5.5 (P4), không có hướng dẫn prompt riêng. P2 phần 0–100000 và P5 phần mã nhiều ngôn ngữ chỉ đọc qua trích; P3 không nói giám sát/chống lặp.

| Mã | Trang |
|---|---|
| P1 | platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5 |
| P2 | platform.claude.com/docs/en/agents-and-tools/tool-use/build-a-tool-using-agent |
| P3 | claude.com/resources/articles/building-always-on-agents |
| P4 | platform.claude.com/docs/en/build-with-claude/context-editing |
| P5 | platform.claude.com/docs/en/build-with-claude/mid-conversation-effort-example |
| P6 | platform.claude.com/docs/en/managed-agents/quickstart |
| P7 | code.claude.com/docs/en/agent-sdk/agent-loop (chuyển hướng 307 từ platform.claude.com) |
| P8 | code.claude.com/docs/en/sub-agents |

## Dữ kiện đáng chú ý (đọc 2026-12-06)
| # | Dữ kiện | Trang |
|---|---|---|
| 1 | Model ID: `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`. Effort mặc định của Opus 5.5 là `medium` ("Claude Opus 5 defaults to `high`"); thang `low`/`medium`/`high`/`xhigh`/`max` | P1, P6 |
| 2 | Thinking **luôn bật** trên Opus 5.5: `thinking: {"type":"disabled"}` trả 400. `display` mặc định `omitted` (trường `thinking` rỗng); khối đầu response có thể là `thinking`, không giả định là `text` | P1 |
| 3 | Tiến độ giữa chừng đi qua khối thinking loại progress-update, không phải `text`; client chỉ render `text` sẽ thấy im lặng | P1 |
| 4 | Lượt có thể kết thúc bằng text (`stop_reason: "end_turn"`) giữa tác vụ; vòng lặp không người trông sẽ dừng sớm. "Treat a text-only end of turn as a report rather than as proof the task is done" | P1 |
| 5 | Chặn lặp vô hạn: dừng sau hai hoặc ba lần tự tiếp tục/nhắc trên cùng tác vụ; việc nền do model khởi chạy còn chạy thì chưa coi là xong | P1 |
| 6 | Điều kiện hoàn thành nêu trước; một model nhỏ riêng kiểm hội thoại theo điều kiện ở mỗi lần end of turn | P1 |
| 7 | Thêm/bớt `tools`, đổi `system` hoặc đổi `effort` cấp cao nhất giữa chừng làm mất hiệu lực cache/khối thinking; khai đủ tool từ request đầu, đổi effort theo tin nhắn (beta) để giữ cache | P1 |
| 8 | Safeguard của Opus 5.5 trả `stop_reason: "refusal"` kèm `stop_details`; loại `reasoning_extraction` không được fallback server-side thử lại | P1 |
| 9 | Kháng injection gián tiếp "better than any earlier Opus model" nhưng chỉ là một lớp; bọc nội dung dán bằng thẻ có id ngẫu nhiên giống nhau ở thẻ mở/đóng; "The tags are plain text and can be imitated"; giữ nội dung không tin cậy ra khỏi bản ghi mà agent tìm rồi hành động theo | P1 |
| 10 | Đoạn system prompt "chạy không người trông" phải đi kèm "keep your own confirmation step for risky or irreversible actions"; bỏ đoạn đó khỏi ứng dụng có người trong vòng lặp | P1 |
| 11 | Vòng lặp: `while stop_reason == "tool_use"`; nhiều `tool_use` trong một response phải trả đủ trong một user message; lỗi tool = `is_error: true`; `pause_turn` thì tiếp tục | P2, P5 |
| 12 | `max_turns` và `max_budget_usd` mặc định "No limit"; chạm trần → `error_max_turns`/`error_max_budget_usd`; trần ngân sách so **sau** mỗi response nên có thể vượt tối đa một response cộng chi tiêu subagent đang chạy; `usage` chỉ phủ vòng chính (cả cây: `modelUsage`) | P7 |
| 13 | Subagent: context riêng, chỉ trả bản tóm tắt; không thấy hội thoại cha; `tools` bỏ qua thì kế thừa mọi tool (`disallowedTools` áp trước); cha ở `bypassPermissions`/`acceptEdits`/auto thì con **bỏ qua** `permissionMode` đã đặt; Claude Code quét báo cáo cuối của subagent nhưng "doesn't judge whether content is malicious" | P8 |
| 14 | Mặc định subagent lồng tới 3 tầng (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` tắt lồng); ≥ 20 subagent đồng thời; fork không fork tiếp; `autoCompactWindow` ≥ 100000, số nguyên (`200k` bị đọc thành 200 rồi bỏ) | P8 |
| 15 | Always-on: năm nguyên thủy — hộp thư sự kiện, timer, bộ nhớ, quyền, outbox. Hộp thư bền, khử trùng lặp theo định danh nguồn, "only one active worker at a time", handler xác nhận nhanh; timer chỉ thăm dò kho và đẩy sự kiện đến hạn; bộ nhớ chỉ giữ cái agent không tra lại được; "start quiet and then earn more of the user's attention"; trì hoãn tool call = run kết thúc, phiên lưu giữa chừng | P3 |
| 16 | Quản lý context phía server: `clear_tool_uses_20250919` (trigger mặc định 100000 token, `keep` 3), xoá tool result làm mất cache nên dùng `clear_at_least`; khuyến nghị nén phía server hơn nén SDK; ví dụ cắt tool result ở 8000 ký tự | P4, P5 |
| 17 | Bước xác minh đối kháng mỗi kết quả subagent ("try to REFUTE it… Default to refuted if uncertain"); fan-out nhân số token; journal băm SHA-256 làm việc lũy đẳng | P5 |

## Đối chiếu với khung
| Điều tài liệu nói | Khung đã có | Quyết định |
|---|---|---|
| #11 vòng lặp, `is_error`, `stop_reason` | `PRF-AGENT-009` | Đủ; thêm `end_turn` ở mục mới `024` |
| #12 bốn số giới hạn | `PRF-AGENT-005` | Chỉnh: ngân sách kiểm sau response + timeout riêng + tính cả subagent |
| #7, #2 cache và thinking | `PRF-AGENT-017`, `018` (thinking append-only) | Chỉnh `018`; thêm `025` cho hợp đồng API của Opus 5.5 |
| #4–#6 end_turn không phải bằng chứng xong | Harness của khung: Stop hook + `loop record` (nguyên tắc P1 của khung "bằng chứng, không lời khai"); hồ sơ agent **chưa** có | Thêm `024` (SHOULD) |
| #15 always-on | Chỉ gần đúng ở `PRF-AGENT-013` (memory) và harness `merge-watch`/steward; không có mục cho agent chạy nền | Thêm `026` (SHOULD, khi agent chạy nền không người trực) |
| #9–#10 injection, xác nhận hành động | `PRF-AGENT-003`, `004` | Đủ; không đổi |
| #13–#14 subagent | `LOOP-ORCH-001` (độ sâu 1, `env` đặt `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`), frontmatter `.claude/agents/*` đã có `maxTurns`, `tools`, `effort`; `autoCompactWindow` 400000 là số nguyên | Không đổi; ghi nhận `permissionMode` bị cha ghi đè (khung không đặt `permissionMode` ở subagent) |
| #16 context editing | `PreCompact` + checkpoint; `autoCompactWindow` | Không đổi; ứng viên đo sau (nén phía server cho dự án đích dùng API trực tiếp) |

## Việc không làm (và lý do)
- Không đổi hợp đồng harness của khung: tài liệu xác nhận các lựa chọn hiện có (độ sâu 1, `maxTurns`, allowlist tool theo vai); không có dữ kiện mới buộc đổi.
- Không thêm hướng dẫn riêng cho Sonnet 5.5/Haiku 5.5: chưa có nguồn — **(chưa xác minh)**; mở lại khi Anthropic có trang prompting cho hai model này.
- Không cắt bản phát hành: ba mục mới là `SHOULD`, không buộc dự án đích làm gì.
