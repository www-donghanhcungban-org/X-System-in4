---
title: Chẩn đoán và khắc phục rào cản tiếp cận
kind: method
updated: 2026-12-08
---

# Chẩn đoán và khắc phục rào cản tiếp cận

Phương pháp của `/ui-a11y` cho một component, thay đổi hoặc luồng có rào cản cụ thể.
[accessibility.md](accessibility.md) giữ target, ngưỡng và checklist của khung; tài liệu này giữ cách làm.
Kết quả có phạm vi. Không suy chứng nhận, tuân thủ pháp lý hay toàn bộ sản phẩm từ một lượt axe xanh.

## Mục lục

- [1. Tái hiện theo tác vụ](#1-tái-hiện-theo-tác-vụ)
- [2. Hợp đồng semantic](#2-hợp-đồng-semantic)
- [3. Bàn phím và focus](#3-bàn-phím-và-focus)
- [4. Nội dung, hiển thị và input](#4-nội-dung-hiển-thị-và-input)
- [5. Sửa và kiểm lại](#5-sửa-và-kiểm-lại)
- [Nguồn](#nguồn)

## 1. Tái hiện theo tác vụ

Xác định kết quả người dùng cần đạt và bước bị chặn; kiểm route, trạng thái, dữ liệu, quyền và control.
Ghi browser/OS/AT, phiên bản app, cách input và scope; nếu chưa có runtime thì phân tích source có nhãn.
Tìm primitive/shared component và các callsite để biết lỗi cục bộ hay ở nền dùng chung.

| Loại căn cứ | Có thể kết luận | Chưa đủ kết luận |
|---|---|---|
| Ảnh | Chữ, bố cục và một số vấn đề tương phản có điều kiện | Semantic, keyboard, announcement hoặc tương tác |
| Mã | Handler, cấu trúc và ý định quản lý state/focus | Browser/AT thực sự diễn giải đúng |
| Accessibility tree | Name/role/state tại trạng thái đã lấy | Toàn bộ trải nghiệm đọc màn hình |
| Automated check | Các rule chạy trong phạm vi/config ghi nhận | Mọi tiêu chí đạt hoặc mọi trạng thái được phủ |
| Thử browser/AT thật | Hành vi đã thử trên tổ hợp đã ghi | Mọi tổ hợp thiết bị/AT đều giống nhau |

Đọc target và chuẩn đang áp dụng. Nếu cần dẫn tiêu chí, mở bản chính thức/Understanding tương ứng,
bao gồm điều kiện và exceptions; không sao nguyên checklist ngoài chưa kiểm.
Ví dụ WCAG 2.2 đã bỏ SC 4.1.1, và Focus Appearance 2.4.13 thuộc AAA; đây không phải lỗi AA tự động.
Ngưỡng thiết kế nội bộ có thể cao hơn chuẩn nhưng cần ghi đúng nguồn, không đổi tên mức conformance.

## 2. Hợp đồng semantic

Ưu tiên HTML native đúng ý nghĩa hoặc primitive phù hợp của dự án.
ARIA role không tự thêm hành vi bàn phím; tên/role sai có thể khiến control được hiểu khác chức năng thật.
Chỉ thêm role/state/property cần thiết và duy trì theo trạng thái thật; không dùng ARIA để che markup sai.

| Thành phần | Kiểm theo hợp đồng |
|---|---|
| Action/link | Hành động tại chỗ hay điều hướng; tên thấy được và tên truy cập nhất quán |
| Input | Label, description, required, invalid, error và giá trị thực |
| Toggle/selection | Vai trò, state, nhóm và thời điểm commit thay đổi |
| Composite widget | Pattern APG đúng loại, phần tử focusable và cơ chế điều hướng nội bộ |
| Table/list | Quan hệ dữ liệu/nhóm có trong cấu trúc, không chỉ trình bày bằng CSS |
| Dynamic region | Thông tin nào cần thông báo, thời điểm và mức khẩn cấp phù hợp |

Một “dropdown” có thể là select, menu, disclosure hoặc combobox; chọn theo tác vụ và dữ liệu.
Không áp menu keyboard cho mọi danh sách link chỉ vì giao diện giống menu.
Label dùng thông tin thật; thêm `aria-label` không được vô tình che chữ/giá trị mà người dùng cần đọc.
Mô tả phụ/error nối đúng control và không lặp toàn bộ hướng dẫn mỗi lần focus.

## 3. Bàn phím và focus

Viết trace: điểm vào → các bước keyboard → focus/state mong đợi → kết quả → nơi focus trở về.
Tab đi giữa widget, phím nội bộ theo đúng pattern. Focus và selection là hai trạng thái khác nhau.
Lựa chọn tự theo focus chỉ hợp khi pattern và độ trễ cho phép; không tự tải tác vụ nặng mỗi lần mũi tên.

| Chuyển trạng thái | Điều cần kiểm |
|---|---|
| Mở dialog/modal | Focus tới phần có nghĩa, background không tương tác theo pattern |
| Đóng/hủy | Focus trở về trigger hoặc đích logic nếu trigger đã mất |
| Non-modal popup | Người dùng vẫn chuyển tới phần khác đúng dự kiến; không trap mặc định |
| Submit lỗi | Error summary/field có thể tìm được; thông tin đã nhập được giữ |
| Loading/async xong | Không mất focus vào body, không thông báo lặp vô ích |
| Route đổi/list cập nhật | Vị trí đọc và selection được giữ hoặc chuyển có lý do |

Không xem mọi phím như cần áp cho mọi widget; Enter/Space/Escape/arrows phụ thuộc pattern.
Kiểm keyboard-only và chuyển qua pointer/touch rồi trở lại keyboard nếu đó là đường dùng thực tế.
Tránh positive tabindex để vá thứ tự DOM; sửa thứ tự nội dung hoặc cách tổ chức control.
Focus nhìn thấy và không bị che theo target; không chỉ kiểm màu outline trên một ảnh.

## 4. Nội dung, hiển thị và input

Kiểm màu resolved trên nền thực, alpha, state và theme; phân biệt control inactive với nội dung hoạt động.
Đánh giá text zoom, reflow, text spacing và vùng cuộn theo module gốc, không dùng screenshot nhỏ thay kiểm zoom.
Kích thước target có exceptions của chuẩn và quy ước native riêng; không ép một CSS pixel threshold lên mọi platform.
Focus Appearance cao hơn AA không tự biến thành tiêu chí AA, nhưng dự án vẫn có thể chủ động yêu cầu.

Thông tin thiết yếu có kênh khác ngoài màu; biểu đồ dùng [data-visualization.md](data-visualization.md).
Hình thông tin có alternative đúng ý nghĩa, hình trang trí không gây ồn; media cần alternative theo trường hợp áp dụng.
Đừng tạo live region cho mọi vùng thay đổi; ưu tiên thông tin mà người không nhìn thấy thay đổi cần biết.

Form cần giữ paste, password manager, IME và hỗ trợ nhập phù hợp.
Drag/gesture phức tạp có cách thao tác thay thế khi yêu cầu áp dụng; native gesture không miễn kiểm.
Motion kiểm preference và tác động tác vụ theo [interaction-motion-workflow.md](interaction-motion-workflow.md).
Không dùng animation completion làm điều kiện duy nhất để focus hoặc submit có hiệu lực.

## 5. Sửa và kiểm lại

Chọn thay đổi ở nguồn gần nhất giải thích được lỗi; cân nhắc mọi callsite nếu sửa primitive.
Giữ API và semantics hiện có khi chúng đúng; không thay thư viện widget để sửa một label đơn giản.
Thêm kiểm hành vi cho lỗi có nguy cơ lặp bằng harness sẵn có, không snapshot toàn app cho mọi sửa chữ.
Chạy lại automated checks với tags/config và trạng thái đã ghi; không bỏ A/AA cần thiết rồi báo full coverage.

Kiểm browser/AT phù hợp đối tượng, ghi từng tổ hợp. Tài liệu APG cũng cần thử với môi trường dự án;
một ví dụ đúng về mặt hướng dẫn không bảo đảm mọi browser/AT hoạt động giống nhau.
Khi không có browser/screen reader, bàn giao patch, source reasoning, test chạy được và **Not tested** rõ ràng.

| Finding | Tái hiện | Tác động/tiêu chí | Thay đổi | Kiểm sau sửa | Chưa phủ |
|---|---|---|---|---|---|
| ID nội bộ task | Bước + môi trường | Mức cản và nguồn đúng phiên bản | File/component | Pass/Fail/Not tested/N/A | Tổ hợp/state còn thiếu |

Severity theo tác động thật, không coi mọi tiêu chí A nặng hơn mọi AA.
Không dùng phần trăm lỗi tự động bắt được hoặc khẩu hiệu “HTML đúng = x% accessibility” làm bằng chứng.
Chuyển sang `/ui-verify` cho kiểm toàn luồng bị ảnh hưởng, dùng lại bằng chứng còn hợp lệ.

## Nguồn

- [W3C WCAG 2.2](https://www.w3.org/TR/WCAG22/), [APG Read Me First](https://www.w3.org/WAI/ARIA/apg/practices/read-me-first/) và [Keyboard Interface](https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/), đối chiếu 2026-12-08.
- [Product Engineer Skills — accessibility audit](https://github.com/Trystan-SA/product-engineer-skills/blob/5e0534c97f29b82a5e2077000eb1cb8732f03296/skills/accessibility-audit/SKILL.md), MIT; đọc 2026-12-08: scoped remediation và kết hợp tự động/thủ công; bỏ các quy tắc blanket không đúng mọi pattern.
- [Claude Skills — WCAG audit](https://github.com/mastepanoski/claude-skills/blob/ac3023830834f9c7c181649f31fbfd48c91837d3/skills/wcag-accessibility-audit/SKILL.md), MIT; đọc 2026-12-08: phạm vi/môi trường và cấu trúc finding; không nhập phần trăm, lịch audit cứng hoặc SC 4.1.1 lỗi thời.
