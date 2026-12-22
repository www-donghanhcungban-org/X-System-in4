---
name: data-integrity
description: Ràng buộc dữ liệu, transaction isolation, race condition, optimistic locking, unique constraint, invariant nhất quán, đồng thời cập nhật tiền/số lượng.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# data-integrity

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Xác định invariant ở cấp nghiệp vụ và DB; mô hình write/read, concurrency, dữ liệu rỗng/âm, precision, timezone, đơn vị và danh tính. Tìm constraint nào đã cưỡng chế.
2. Chọn transaction/lock/unique/check/FK/optimistic version phù hợp isolation thực tế; thiết kế retry cho serialization/deadlock và đảm bảo side effect idempotent. Không dựa vào precheck ngoài transaction.
3. Viết test bằng nhiều session/worker với barrier, xung đột, rollback, lỗi giữa chừng và retry; kiểm dữ liệu sau commit, không chỉ status thành công. Dùng /migrate-db nếu đổi schema.
4. Đo chi phí contention và kế hoạch query khi cần. Báo invariant, bằng chứng, dữ liệu tồn chưa hợp lệ và kế hoạch chuyển tiếp; không áp migration sản xuất ngoài quy trình.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `09-database/transactions-and-consistency.md`
- `09-database/data-modeling.md`
- `18-cross-cutting/units-time-and-money.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://www.postgresql.org/docs/current/transaction-iso.html>.
