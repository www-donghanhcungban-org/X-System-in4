---
name: threat-model
description: Lập threat model theo tài sản, data flow, trust boundary, STRIDE, abuse case, risk mitigation và kiểm chứng phòng vệ của tính năng.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# threat-model

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Xác định phạm vi/tài sản/chủ thể, dữ liệu nhạy cảm, entrypoint, privilege, trust boundary và dependency; mô hình theo luồng thật, ghi phần chưa biết.
2. Liệt kê abuse case theo khả năng truy cập và hậu quả, bao gồm vượt quyền, dữ liệu độc hại, replay, lộ bí mật, DoS. Xếp theo khả năng/tác động có lý do; không biến checklist thành điểm an toàn tuyệt đối.
3. Chọn control cụ thể, owner, residual risk; ưu tiên loại bỏ bề mặt và mặc định an toàn. Dẫn requirement X-Templates hiện có; dùng /identity-access hoặc /supply-chain khi có việc chuyên sâu.
4. Kiểm negative/abuse fixtures trong phạm vi được phép, ghi phương thức, kết quả, giới hạn và rủi ro còn mở. Không tự mở quyền, quét mục tiêu ngoài scope hoặc thêm reviewer mặc định.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `12-security/threat-modeling.md`
- `12-security/appsec-web.md`
- `16-compliance-privacy/privacy-by-design.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://owasp.org/www-project-application-security-verification-standard/>.
