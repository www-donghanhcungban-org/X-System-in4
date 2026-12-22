---
name: platform-delivery
description: Thiết kế đường giao hàng môi trường, IaC plan, container image digest, rollout canary/blue-green, smoke check, rollback và promotion artifact.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# platform-delivery

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Đọc hạ tầng/pipeline hiện có, môi trường, quyền, dữ liệu, SLO và chiến lược deploy. Xác định artifact bất biến, config/secret ngoài artifact, dependency schema và nguồn plan/diff.
2. Chọn chiến lược theo downtime và blast radius; chuẩn bị smoke, health/readiness, chỉ số quyết định, rollback/roll-forward và tương thích dữ liệu. Không tự tăng quyền, tạo dịch vụ trả phí hoặc deploy prod.
3. Kiểm IaC diff, drift, policy và target; dùng cùng digest qua môi trường nếu tương thích, kiểm provenance; không coi plan là apply. Dùng cơ chế gate/deploy hiện có, không tự đổi policy.
4. Thử trong môi trường cho phép: smoke từ hành vi người dùng, lỗi phụ thuộc, rollback hoặc drill. Ghi digest, môi trường, lệnh, kết quả và bước phục hồi; phân biệt dry-run, staging và production.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `15-operations/infrastructure-as-code.md`
- `15-operations/deployment-strategies.md`
- `10-workflow/release-and-versioning.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://slsa.dev/spec/v1.2/>.
