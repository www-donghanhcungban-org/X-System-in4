---
name: durable-workflow
description: Xử lý durable execution, background job, queue, webhook, outbox, idempotency key, retry/backoff, replay và compensation khi tiến trình chết hoặc nhận sự kiện trùng.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# durable-workflow

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Vẽ trạng thái bền vững, thứ tự sự kiện, side effect, checkpoint và boundary giao dịch. Ghi delivery semantics thực tế; không suy ra exactly-once từ broker.
2. Định nghĩa idempotency theo nghiệp vụ và scope/expiry, chống race bằng constraint hoặc transaction; phân biệt lỗi retryable, permanent, timeout; đặt backoff/jitter, giới hạn retry, DLQ và xử lý thủ công.
3. Giữ side effect ngoài đường replay không an toàn; phối hợp commit trạng thái và phát event bằng cơ chế phù hợp (vd transactional outbox); compensation phải có precondition và quan sát được.
4. Thử duplicate, reorder, timeout, crash ngay trước/sau commit/ack, poison message, resume từ checkpoint. Ghi trạng thái cuối, invariant, metrics và thao tác phục hồi. Không thêm engine nếu cơ chế sẵn có đủ.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `08-backend/background-jobs-and-queues.md`
- `08-backend/integrations-and-webhooks.md`
- `09-database/transactions-and-consistency.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://docs.temporal.io/workflows>.
