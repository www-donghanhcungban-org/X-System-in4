---
name: architecture-design
description: Thiết kế ranh giới module/service, bounded context, dependency direction, kiến trúc modular monolith, coupling, phân tích trade-off và failure domain; giảm phức tạp cấu trúc.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# architecture-design

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Đọc cấu trúc thực tế, dependency, dữ liệu, tải/SLO, cách triển khai và kỹ năng nhóm. Vẽ map trách nhiệm và luồng nóng; đánh dấu coupling, sở hữu trạng thái và điểm lỗi.
2. So sánh ít nhất phương án giữ nguyên/lát sửa nhỏ với phương án cấu trúc khác theo chi phí vận hành, isolation, consistency, khả năng đảo ngược. Không mặc định microservice, event bus hay framework mới.
3. Chốt interface, ownership dữ liệu, hướng phụ thuộc, đồng bộ/bất đồng bộ, timeout, failure mode; định nghĩa điều kiện nâng cấp theo số đo thay vì dự đoán.
4. Lập lát chuyển đổi tương thích, test ranh giới và kịch bản lỗi; ghi quyết định đáng kể qua /adr, không thay quy trình ADR. Kiểm bằng dependency/test thực; sơ đồ không tự là bằng chứng.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `05-architecture/architecture-styles.md`
- `05-architecture/boundaries-and-modularity.md`
- `05-architecture/resilience-and-scalability.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://github.com/mattpocock/skills>.
