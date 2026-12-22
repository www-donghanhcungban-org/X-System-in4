---
name: ui-data-viz
description: Thiết kế biểu đồ số liệu, KPI, chart, dashboard analytics, trục và thang đo, chuỗi thời gian, tooltip và bảng dữ liệu thay thế. Dùng khi cần chọn dạng biểu đồ, sửa số giữa KPI và tooltip lệch nhau, xử lý missing/zero, thiết kế readout dữ liệu hoặc /ui-data-viz. Xác định câu hỏi phân tích và mô hình số trước khi chọn encoding, giữ đơn vị, mẫu số và kỳ so sánh nhất quán.
argument-hint: "<câu hỏi hoặc bộ số liệu> [chart|KPI|dashboard]"
---

# /ui-data-viz — số đúng, biểu diễn đúng, đọc được

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/data-visualization-workflow.md` cho lựa chọn biểu diễn và kiểm dữ liệu.
Yêu cầu chuẩn ở `<FW>/06-design-ux/data-visualization.md`; sơ đồ quan hệ/trạng thái dùng `/ui-diagram`.
Định nghĩa và thu event dùng `/ux-measure`; skill này không tự tạo dữ liệu sản phẩm.

## 1. Câu hỏi và mô hình số

1. Xác định người đọc cần so sánh, tìm xu hướng/phân bố, kiểm quan hệ hay theo dõi ngưỡng nào.
   Ghi quyết định cần đưa ra và mức chi tiết; nếu một con số/bảng trả lời đủ thì chọn cách đó.
2. Đọc schema và nguồn, phạm vi thời gian, timezone, đơn vị tiền/đo, grain và công thức tổng hợp.
   Phân biệt missing, zero, không áp dụng và bị ẩn vì quyền; không điền 0 để nối đường cho đẹp.
3. Chốt model dữ liệu thuần cho chart/KPI/tooltip/bảng: numerator/denominator, làm tròn,
   kỳ so sánh, sort/bin và quy tắc totals. Giữ giá trị chính xác đến lớp trình bày.
   Dữ liệu minh họa có nhãn rõ; nguồn chưa có thì bàn giao schema/fixture mẫu, không suy thành metric thật.

## 2. Chọn biểu diễn theo ý nghĩa

4. Dùng encoding đáp ứng câu hỏi: bar/dot cho so sánh, line cho thời gian có thứ tự,
   distribution cho độ trải, scatter cho quan hệ; chỉ dùng part-to-whole khi tổng và phần cùng mẫu số.
   Giải thích lựa chọn và một đánh đổi quan trọng, không gom mọi chart vào dashboard.
5. Kiểm scale/domain, baseline, đơn vị, interval, loại dữ liệu và thứ tự.
   Thanh/cột dùng mốc 0; đường/điểm có domain hẹp phải rõ ngữ cảnh. Log không nhận 0/giá trị khác dấu.
   Không dùng dual-axis, 3D hoặc diện tích biểu tượng để tạo cảm giác tăng trưởng không có căn cứ.
6. Giữ category/color/ordering ổn định qua filter và theme, gắn nhãn khi cần đọc chính xác.
   Biểu diễn uncertainty hoặc dữ liệu chưa đầy kỳ khi nó thay đổi cách hiểu; không làm trơn che mất điểm bất thường.

## 3. Tương tác và khả năng đọc

7. Dùng chart library đã có; đổi stack chỉ khi yêu cầu không thể đáp ứng hợp lý.
   Tooltip, brush, zoom và filter có mục đích; keyboard/touch phải đọc được thông tin thiết yếu.
   Bảng/mô tả thay thế cùng model và cùng filter; không bắt người đọc hover để biết con số quan trọng.
8. Kiểm loading/empty/error/stale và permission; responsive chọn bớt tick/mật độ có lý do,
   không bỏ điểm hoặc đổi tổng mà không báo. Text thật cho KPI, đơn vị/locale ngay cạnh số.
9. Dùng màu cùng nhãn/kiểu nét/hình, kiểm nền/theme và text scaling theo module a11y.
   Canvas/SVG cần mô tả đúng câu hỏi và nguồn, không chỉ accessible name chung chung "chart".

## 4. Kiểm số và hình

10. Thử fixture đối nghịch phù hợp: denominator 0, kỳ thiếu, số âm, category trùng,
    waterfall lệch tổng, timezone boundary hoặc một KPI và tooltip dùng công thức khác.
    Test meaningful phải bắt lỗi số thực; snapshot hình đẹp không thay test tính toán.
11. So model với bảng, tooltip, nhãn và export; render kiểm clipping, tick, legend và các input khi có công cụ.
    Không có runtime thì ghi **Not tested** cho hình/tương tác, vẫn giao model và phép kiểm dữ liệu chạy được.
12. Giao chart cùng nguồn/công thức, quyết định encoding, kiểm đã chạy và giới hạn dữ liệu.
    Giữ cổng hiện có; không thêm một thư viện hay tập verifier ngoài chỉ vì upstream có sẵn.
