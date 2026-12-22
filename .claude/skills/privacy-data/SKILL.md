---
name: privacy-data
description: Quyền riêng tư dữ liệu, data inventory, purpose limitation, consent, retention/deletion, subject access, PII redaction và kiểm vòng đời dữ liệu cá nhân.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# privacy-data

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Lập bản đồ dữ liệu: field, mục đích, nguồn, nơi lưu/chuyển, role truy cập, vendor, log/cache/backup, thời hạn và chủ thể. Tách dữ liệu bắt buộc khỏi tùy chọn.
2. Xác định yêu cầu pháp lý theo khu vực và loại dữ liệu từ nguồn chính thức khi cần; không kết luận compliance chỉ từ checklist. Giảm thu thập, truy cập và retention; thiết kế consent/withdrawal theo căn cứ áp dụng.
3. Thiết kế export/correction/deletion có xác minh danh tính, audit tối thiểu, retry và propagation; xác định giới hạn backup/retention theo chính sách, không hứa xóa tức thì nếu không kiểm.
4. Test quyền truy cập, export scope, deletion cascade/derived index, log redaction và dữ liệu bị tái xuất hiện sau restore. Dùng dữ liệu giả/đã che; ghi rủi ro còn mở và đường phê duyệt hiện hữu.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `16-compliance-privacy/privacy-by-design.md`
- `16-compliance-privacy/consent-and-user-rights.md`
- `16-compliance-privacy/vietnam-data-law.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://www.nist.gov/privacy-framework>.
