---
name: service-observability
description: Thiết kế telemetry logs metrics traces, OpenTelemetry, SLI/SLO, error budget, burn-rate alert, cardinality và correlation để quan sát dịch vụ.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# service-observability

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Chọn hành vi người dùng quan trọng, SLI numerator/denominator, cửa sổ, target và nguồn dữ liệu; nêu ngoại lệ rõ ràng, tránh vanity metric.
2. Gắn correlation/trace context qua boundary, logs cấu trúc, metrics latency/error/traffic/saturation theo nhu cầu; kiểm cardinality, sampling và redaction, không ghi payload nhạy cảm.
3. Thiết kế cảnh báo actionable theo symptom/burn rate và owner/runbook; phân biệt không có dữ liệu, thiếu sample và thật sự tốt. Không biến mọi metric thành page.
4. Tạo traffic/lỗi synthetic có kiểm soát, xác minh signal đến nơi và query/alert phản ứng đúng; kiểm không rò PII và chi phí. Ghi dashboard/query bằng chứng; sự cố thật dùng /incident.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `15-operations/observability.md`
- `15-operations/slo-and-alerting.md`
- `13-ai-engineering/observability-and-cost.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://opentelemetry.io/docs/concepts/signals/>, <https://sre.google/workbook/alerting-on-slos/>.
