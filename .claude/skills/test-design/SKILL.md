---
name: test-design
description: Thiết kế bộ ca kiểm thử theo invariant, property-based testing, boundary values, equivalence partition, stateful/model-based, mutation và fixture đối kháng.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# test-design

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Đọc đặc tả và rủi ro; xác định oracle độc lập với implementation, invariant, lớp tương đương, biên và chuyển trạng thái. Chọn unit/integration/contract/E2E theo lỗi cần bắt.
2. Ưu tiên fixture nhỏ, deterministic; với property-based test nêu generator, precondition, invariant và counterexample, tái hiện seed/trace; không tái tạo thuật toán production trong assertion.
3. Thử lỗi cố ý/negative fixture để xác nhận test thực sự bắt lỗi; mutation chọn phạm vi có giá trị, phân biệt equivalent mutant và test yếu. Không tối ưu coverage bằng assertion vô nghĩa.
4. Chạy đỏ khi lỗi hiện hữu, xanh sau sửa theo /tdd; kiểm flaky/timeouts và isolation. Báo câu lệnh, kết quả, phạm vi chưa chạy. Không tự cài công cụ hoặc thêm gate bắt buộc.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `14-testing-quality/test-strategy.md`
- `14-testing-quality/unit-and-logic-edge-cases.md`
- `14-testing-quality/coverage-and-mutation.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://hypothesis.readthedocs.io/>.
