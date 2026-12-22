---
name: product-spec
description: Đặc tả nghiệp vụ, phạm vi MVP, quy tắc domain, glossary, acceptance criteria, phân rã use case và ưu tiên yêu cầu mâu thuẫn; tạo spec kiểm chứng được.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# product-spec

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Đọc brief, hồ sơ loại sản phẩm, luật nghiệp vụ và hiện trạng; ghi vấn đề, người hưởng lợi, kết quả đo được, ngoài phạm vi. Tách sự kiện quan sát, giả định và quyết định.
2. Dùng ví dụ thực tế để định nghĩa thuật ngữ, tác nhân, invariant, vòng đời và quan hệ; ghi trường hợp mâu thuẫn, thiếu dữ liệu, quyền quyết định. Chỉ hỏi chủ về quyết định chặn đường; tự giải quyết lựa chọn đảo ngược theo repo.
3. Tách lát nhỏ mang giá trị sử dụng; mỗi lát có hành vi đúng, sai, biên và tiêu chí nghiệm thu quan sát được. Nối yêu cầu với test hoặc chứng cứ; không tạo giao diện/API giả làm tính năng hoàn chỉnh.
4. Ghi giả định, rủi ro, quyết định chưa chốt và cách xác thực; chuyển cho luồng hiện có /factory hoặc /autopilot nếu cần triển khai. Không tự bổ sung cổng phê duyệt.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `17-product-project/specification.md`
- `17-product-project/discovery-and-requirements.md`
- `17-product-project/risk-and-assumptions.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://github.com/github/spec-kit>.
