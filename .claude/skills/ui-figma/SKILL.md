---
name: ui-figma
description: Triển khai màn hình từ Figma, tạo hoặc sửa component trong Figma theo code, map Figma variables và component properties, viết Code Connect, hoặc xử lý lệch thư viện trên canvas. Dùng khi có Figma URL/node, yêu cầu design-to-code, code-to-Figma, handoff Figma hay /ui-figma.
argument-hint: "<Figma URL/node hoặc vùng code> [implement|handoff|connect|repair|sync]"
---

# /ui-figma — nối thiết kế Figma với implementation

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/figma-design-code-workflow.md` theo tác vụ được giao.
Giữ ngưỡng tại module gốc và blueprint; công cụ thiết kế không thay bằng chứng bản chạy.

## 1. Xác định đầu vào và khả năng thực tế

1. Đọc brief/SPEC, file/node đích, code liên quan, thư viện component và nguồn token hiện có.
   Xác định hướng Figma→code, code→Figma, Code Connect hay sửa finding; giữ phạm vi đã giao.
2. Kiểm khả năng đọc/ghi Figma đang có và phiên bản integration trước khi chọn thao tác.
   Không giả định tài khoản, quyền file hoặc MCP đã kết nối; không tự cài integration để đủ quy trình.
   Thiếu truy cập thì làm phần độc lập bằng export/ảnh/source đã có và ghi giới hạn bằng chứng.
3. Ghi file key/node ID hoặc nguồn export, mốc phiên bản, mode/theme và đầu ra cần đạt vào hồ sơ hiện có.
   Giữ quyền và mốc duyệt của yêu cầu hiện hành; không thêm vòng hỏi mặc định từ skill bên ngoài.

## 2. Đọc thiết kế và contract

4. Đọc cấu trúc và ảnh của đúng node; phản hồi thiếu cây con thì mở rộng node cần thiết.
   Đối chiếu instance/main component, library key, text, auto-layout, constraints và variable bindings.
   Screenshot chỉ chứng minh phần đã nhìn thấy; không suy ra keyboard, focus hoặc runtime semantics.
5. Map TEXT/BOOLEAN/VARIANT/INSTANCE_SWAP và slot được hỗ trợ sang props/slots/defaults của code.
   Phân biệt phần cấu thành component, component con được tham chiếu và lớp trang trí.
   Không chép API của component con thành props của cha hoặc sinh đủ mọi tổ hợp không tồn tại.
6. Với token, đối chiếu type, alias, mode, scope và code syntax theo vai trò; không chỉ so tên/màu.
   Dùng `/ui-system` cho mapping, migration và so baseline/code/design; không dựng nguồn token thứ hai.

## 3. Thực hiện theo hướng đã chọn

7. Figma→code: dùng component/assets/token của dự án; biến hình mẫu thành layout thích ứng và hành vi thật.
   Giữ tỉ lệ/kích thước nội tại của asset; chuyển asset cần ship sang cơ chế lưu bền của dự án.
   Code được sinh từ canvas là đầu vào triển khai, chưa phải bằng chứng UI hoạt động đúng.
8. Code→Figma hoặc sửa canvas: thử một component/cụm đại diện, giữ text/icon/override và layout contract.
   Chọn hug/fill/fixed theo quan hệ kích thước thực; dùng spacing hiện có để thể hiện nhóm và phân cấp.
   Sửa nguồn/binding trong scope, đọc lại ID và trạng thái sau lỗi trước khi thử lại thao tác ghi.
9. Code Connect: đọc cấu hình, phiên bản CLI và mapping đang có; chọn định dạng được hỗ trợ.
   Map main component và property values sang API thực; kiểm snippet ở các variant/slot liên quan.
   Không tự chuyển toàn repo sang định dạng mới hoặc publish mapping ngoài yêu cầu đã được cho phép.

## 4. Kiểm chứng và bàn giao

10. Kiểm riêng cấu trúc/binding, hình render và hành vi code; dùng `/ui-verify` cho phần bản chạy.
    So đúng theme, nội dung, viewport và variant; kiểm đổi mode, text dài, slot rỗng khi bị tác động.
    Chọn test theo diff; đọc `<FW>/06-design-ux/accessibility.md` cho chuẩn/ngưỡng tiếp cận hiện hành.
11. Finding sửa xong phải có bằng chứng đúng node và consumer liên quan; không suy rộng thành cả thư viện.
    Không nới baseline để khớp ảnh; lỗi contract/binding cần sửa tại nguồn thay vì vá ảnh hoặc literal cục bộ.
12. Bàn giao node/file đã đổi, mapping, quyết định thích ứng, nguồn asset và phần còn thiếu.
    Ghi công cụ/lệnh, exit code khi có, cùng **Pass / Fail / Not tested / N/A** theo lớp bằng chứng.
    Chưa đọc/ghi Figma thật thì phần đó **Not tested**; chưa chạy code thì tương tác **Not tested**.
