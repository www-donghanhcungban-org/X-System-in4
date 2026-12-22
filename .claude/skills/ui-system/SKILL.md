---
name: ui-system
description: Chuẩn hóa design system từ UI hiện có; trích xuất và map token, định nghĩa component contract/variant/state, kiểm drift giữa thiết kế và code, hoặc migrate UI lên hệ component đã chọn. Dùng khi người dùng nói "chuẩn hóa token", "tách design system", "hợp đồng component", "đồng bộ design-code", "migration giao diện" hay /ui-system.
argument-hint: "<vùng UI hoặc component family> [extract|map|contract|migrate|drift]"
---

# /ui-system — tiến hóa token và component từ hiện trạng

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/design-system-evolution.md` cho trích xuất, contract, migration hoặc drift;
đọc phần tương ứng với việc được giao. Ngưỡng và cổng kỹ thuật ở module gốc, blueprint của dự án.
Một thay đổi token đã chỉ rõ giá trị/phạm vi đi thẳng vào nguồn hiện có và kiểm vùng chịu ảnh hưởng.

## 1. Xác định nguồn và phạm vi

1. Đọc brief/SPEC, nguồn token, schema, component, callsite và tài liệu thiết kế của vùng cần làm.
   Phân biệt nguồn chỉnh sửa với output sinh; xác định ownership, hướng đồng bộ và baseline đang dùng.
   Có nhiều UI package thì tìm quy tắc ưu tiên của dự án; không tự gom thành một hệ thống mới.
2. Ghi kết quả cần đạt, phạm vi file/consumer và phần hành vi phải giữ trong hồ sơ tính năng hiện có.
   Chọn một family/luồng đại diện có ca khó để thử trước khi nhân rộng trong phạm vi đã giao.
   Tự quyết chi tiết chuyên môn theo dự án; giữ các mốc duyệt hiện hành, không thêm lượt hỏi mặc định.

## 2. Trích xuất theo bằng chứng

3. Inventory token/theme, style override, variant, state và callsite thực; mỗi kết luận có nguồn.
   Ghi file/selector hoặc bản render, phiên bản, theme, kích thước và dữ liệu khi có liên quan.
4. Tách **observed** từ source, **measured** trên bản render, **inferred** và **unknown**.
   Screenshot tĩnh không chứng minh font chính xác, motion, hover/focus hay breakpoint chưa thấy.
   Không điền giá trị suy đoán để làm đầy schema; cập nhật tài liệu/schema đang có, không tạo bản song song.

## 3. Map token và làm rõ contract

5. Map theo vai trò trước, giá trị sau; resolve alias theo mode, rồi chuẩn hóa bằng công cụ sẵn có.
   Phân loại exact, tương đương có căn cứ, ambiguous hoặc gap; giữ các ứng viên và độ lệch quan sát được.
   Cùng mã màu không đủ để đổi text token thành border token; gap không tự sinh token hay đổi thiết kế.
6. Đối chiếu props, slots, defaults, events/payload, variants/states và accessible name với callsite thật.
   Ghi trạng thái hỗ trợ, không áp dụng, dự kiến và chưa kiểm; dùng case khó của family làm mẫu.
   Đọc `<FW>/06-design-ux/design-system-and-tokens.md`; chỉ thêm token/component khi giải quyết nhu cầu thật.

## 4. Migration và drift có kiểm soát

7. Với migration, tách thay đổi thị giác có chủ đích khỏi hành vi cần giữ; kiểm trên cùng đầu vào.
   Theo component, so giá trị hiển thị/commit, validation, payload, keyboard/focus, lỗi và khôi phục.
   Thử pilot rồi cập nhật các consumer trong scope; không âm thầm đổi nghiệp vụ hoặc quét toàn app.
8. Với drift, so **baseline đã thống nhất / code hiện tại / thiết kế hiện tại** theo tên và vai trò.
   Chỉ một bên đổi thì theo hướng đồng bộ đã chọn; hai bên đổi thì giải quyết bằng ownership và bằng chứng.
   Chưa đủ căn cứ thì không ghi đè; thiếu baseline thì không kết luận bên nào làm lệch.
9. Chỉnh nguồn authoritative, sinh lại output bằng pipeline hiện có và cập nhật tài liệu tương ứng.
   Dùng lại baseline/record của dự án; không dựng SSOT, schema, validator hoặc file đồng bộ mới mặc định.

## 5. Kiểm chứng và bàn giao

10. Dùng `/ui-verify`, các kiểm token/contrast và test hành vi sẵn có cho vùng chịu ảnh hưởng.
    Đọc `<FW>/06-design-ux/accessibility.md`, `<FW>/06-design-ux/ui-states-and-feedback.md` và
    `<FW>/07-frontend/forms-and-validation.md` theo component; giữ chuẩn WCAG và ngưỡng hiện hành.
    OKLCH/gamut chỉ đọc sâu khi đang tạo ramp, đổi không gian màu hoặc thấy sai khác màu có căn cứ.
11. Sửa nguyên nhân dùng chung và kiểm lại các consumer chịu tác động; không nới baseline/ngưỡng để đạt.
    Không thêm `review`/`review-alt` mặc định; dùng lại bằng chứng hợp lệ của cùng phiên bản.
12. Bàn giao nguồn, mapping/contract đã đổi, consumer đã chuyển, drift đã giải quyết và phần còn mở.
    Ghi lệnh, exit code và **Pass / Fail / Not tested / N/A**; chưa render là **Not tested** về thị giác,
    đọc source không thay bằng chứng đã thử tương tác. Số đếm luôn ghi đơn vị và phạm vi đã quét.
