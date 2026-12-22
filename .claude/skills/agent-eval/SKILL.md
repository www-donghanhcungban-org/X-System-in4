---
name: agent-eval
description: Đánh giá LLM/agent bằng bộ eval holdout, task success, tool-call trajectory, seed/repetition, prompt injection test, judge calibration, latency và token cost.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# agent-eval

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Chốt task, baseline, phiên bản model/prompt/tool, dataset train/dev/holdout, rubric có ví dụ đúng/sai. Không đưa đáp án vào context agent hoặc chấm bằng chính prompt đang tối ưu.
2. Ưu tiên kiểm tất định (schema, tool args, final state, policy violation); tách judge subjective, calibrate với mẫu human nếu có, ghi disagreement. Không tự biến điểm judge thành gate.
3. Chạy cùng điều kiện, seed/repetition nếu phù hợp; đo task success, lỗi nguy hiểm, chi phí/token/latency, độ biến thiên và failure taxonomy; xem cả trace hành động không chỉ lời cuối.
4. Kiểm prompt injection/permission, dữ liệu thiếu, tool fail/retry và refusal đúng; lưu bằng chứng đã redacted, không tự dùng dữ liệu thật trái quyền. Báo sample size/giới hạn, không suy diễn benchmark tổng quát.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `13-ai-engineering/evaluation.md`
- `00-method/eval-report-contract.md`
- `13-ai-engineering/observability-and-cost.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://github.com/UKGovernmentBEIS/inspect_ai>, <https://github.com/obra/superpowers>.
