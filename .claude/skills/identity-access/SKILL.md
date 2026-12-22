---
name: identity-access
description: Xác thực danh tính OAuth/OIDC, session, RBAC/ABAC/ReBAC, tenant isolation, ma trận quyền đối tượng và kiểm truy cập ngang/dọc.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# identity-access

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Liệt kê chủ thể, tài nguyên, hành động, tenant, ranh giới tin cậy; phân biệt xác thực và phân quyền. Chọn cơ chế theo hệ thống hiện hữu; không tự xây giao thức mã hóa hoặc token.
2. Đặt authorization phía server cho từng hành động/đối tượng, mặc định từ chối khi thiếu ngữ cảnh; tenant từ danh tính đã xác minh, không tin ID client. Kiểm cả job, export, search và cache.
3. Nếu dùng OIDC/OAuth, xác minh issuer/audience/redirect URI, state/nonce/PKCE theo flow thực tế, expiry và revoke; giới hạn scope, không ghi token vào log.
4. Lập ma trận allow/deny và test chéo tenant, role thấp/cao, đối tượng không tồn tại, session hết hạn, thay quyền giữa phiên. Không tuyên bố cách ly nếu chỉ thử UI.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `08-backend/authn-authz.md`
- `12-security/appsec-web.md`
- `09-database/sensitive-data-and-access.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://www.rfc-editor.org/rfc/rfc9700>.
