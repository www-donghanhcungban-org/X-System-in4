---
name: ui-a11y
description: Sửa rào cản accessibility trong component và luồng tương tác — semantic HTML, bàn phím, focus, screen reader, accessible name, ARIA, form error và tương phản. Dùng khi cần sửa dialog kẹt focus, combobox không dùng được bằng bàn phím, lỗi trình đọc màn hình, khắc phục WCAG theo phạm vi hoặc /ui-a11y. Kiểm thủ công và tự động theo môi trường thật, truy nguyên tới primitive dùng chung.
argument-hint: "<component hoặc rào cản tiếp cận> [phạm vi và môi trường]"
---

# /ui-a11y — khắc phục rào cản tiếp cận có bằng chứng

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/accessibility-remediation-workflow.md` để chẩn đoán và kiểm hồi quy.
Chuẩn và mức áp dụng ở `<FW>/06-design-ux/accessibility.md`; kiểm tổng thể bản chạy dùng `/ui-verify`.
Ảnh, mã và accessibility tree hỗ trợ chẩn đoán nhưng không thay buổi thử bằng assistive technology.

## 1. Phạm vi và điều kiện tái hiện

1. Ghi tác vụ bị cản, component/callsite, trạng thái, phiên bản app và cách nhập liệu.
   Đọc target conformance và môi trường browser/OS/AT của dự án; native dùng hướng dẫn nền tảng tương ứng.
   Không biến audit mẫu vài màn thành tuyên bố toàn sản phẩm đạt chuẩn hoặc tuân thủ pháp lý.
2. Đọc primitive/design system đang dùng trước khi thêm ARIA hoặc widget mới.
   Tái hiện theo hành vi báo lỗi; giữ log/test/ảnh có nguồn, ghi phần không có runtime để thử.
3. Chạy công cụ đã cấu hình trong đúng trạng thái áp dụng: form lỗi, dialog mở, menu và dữ liệu cập nhật.
   Xem cả A và AA phù hợp target; không dùng một subset tag rồi báo hoàn tất toàn bộ WCAG.

## 2. Sửa semantic và hợp đồng thao tác

4. Ưu tiên control native hoặc primitive đã có hợp đồng tốt; ARIA không tự cung cấp bàn phím.
   Kiểm name/role/state/value, tên nhìn thấy với tên truy cập, quan hệ label/description/error.
   Không gắn role chỉ để làm linter im hoặc thêm aria-label che mất nội dung cần đọc.
5. Với widget phức hợp, tra đúng pattern APG và phiên bản; phân biệt Tab giữa widget với phím điều hướng bên trong.
   Giữ thứ tự focus dự đoán được, selection khác focus, key theo pattern và không tạo keyboard trap.
   Chỉ dùng modal khi nghiệp vụ cần modal; không áp focus trap cho mọi popover hoặc drawer.
6. Với dialog/async/navigation: kiểm focus lúc mở, lúc đóng/đích mất, lỗi submit, loading và hoàn tất.
   Quyết định announcement theo thông tin mới cần biết; tránh live region đọc lại cả trang hoặc lặp toast.
   Input/IME, paste/password manager và đường thay gesture cần giữ hoạt động theo yêu cầu áp dụng.

## 3. Kiểm nội dung và hiển thị

7. Kiểm màu resolved trên nền thật theo state/theme; tách yêu cầu chuẩn khỏi mục tiêu thiết kế cao hơn.
   Kiểm zoom, reflow, text spacing, vùng chạm và focus bị che theo trường hợp/exceptions của chuẩn.
   Không áp một ngưỡng CSS px cho mọi native platform hoặc gắn tiêu chí AAA thành AA.
8. Kiểm alternative cho hình/media, thông tin chỉ mã hóa bằng màu và trạng thái chưa có dữ liệu.
   Nội dung động giữ cấu trúc đọc; bảng thật có quan hệ header/data, không thay bằng role tùy ý.
   Motion theo preference và hợp đồng tương tác; `/ui-motion` xử lý sâu vòng đời nếu đó là nguyên nhân.

## 4. Hồi quy và bàn giao

9. Sửa gần nguồn chung khi an toàn; kiểm callsite bị ảnh hưởng để tránh sửa một màn làm hỏng màn khác.
   Thêm kiểm hành vi cho lỗi quan trọng bằng harness hiện có; không thêm dependency chỉ để có báo cáo.
10. Kiểm lại bàn phím và browser/AT thực tế trong phạm vi được hỗ trợ; nêu tổ hợp đã thử.
    Nếu không có screen reader/browser, ghi **Not tested** cho phần đó; axe xanh không thay chứng cứ AT.
11. Mỗi finding gồm bước tái hiện, tác động, tiêu chí/pattern có căn cứ, file sửa và kết quả sau sửa.
    Ghi **Pass / Fail / Not tested / N/A**, mức tin cậy riêng và vùng chưa phủ.
    Không bịa phần trăm lỗi tự động bắt được, chứng nhận hoặc lượt thử người khuyết tật.
