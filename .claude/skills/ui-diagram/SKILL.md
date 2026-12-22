---
name: ui-diagram
description: Thiết kế, chỉnh sửa hoặc chuyển đổi sơ đồ kiến trúc, sequence, flowchart, state machine, data flow và cây quan hệ từ nguồn có căn cứ. Dùng khi người dùng nói "vẽ sơ đồ luồng", "sơ đồ trạng thái", "diagram kiến trúc", "chuyển draw.io sang SVG", "rút gọn sơ đồ" hay /ui-diagram.
argument-hint: "<hệ thống, luồng hoặc nguồn sơ đồ> [create|refine|import|simplify|export]"
---

# /ui-diagram — sơ đồ giữ đúng quan hệ và trạng thái

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/diagram-design-workflow.md` theo loại sơ đồ và thao tác được giao.
Biểu đồ định lượng/KPI/trục/series dùng `/ui-data-viz`; minh họa vật thể dùng `/ui-illustration`.
Ngưỡng tiếp cận, cổng kỹ thuật và quyền thao tác theo module gốc và dự án.

## 1. Chốt câu hỏi và nguồn

1. Đọc brief, source diagram, SPEC/code/tài liệu có thẩm quyền; xác định câu hỏi, người đọc,
   phạm vi và phiên bản. Ghi hiện trạng, đề xuất hoặc giả định đúng trạng thái của chúng.
2. Chọn nguồn sửa được, định dạng xuất, kích thước dùng và độ chi tiết theo host/dự án.
   Dùng renderer sẵn có; không cài scripts hoặc đổi brand để giống upstream.
   Việc đã rõ tiếp tục theo quyền đã giao, không thêm checkpoint hỏi mặc định.

## 2. Đặt ngữ nghĩa trước hình thức

3. Liệt kê node/state, edge/transition, guard/event, group/boundary và legend có nguồn.
   Ghi ID/tên ổn định; tách unknown khỏi dữ kiện. Không suy quan hệ từ vị trí gần nhau.
4. Chọn dạng trả lời câu hỏi: sequence cho thứ tự gọi, flow cho nhánh, state cho chuyển trạng thái,
   architecture cho thành phần/ranh giới, data flow cho biến đổi dữ liệu. Không chọn vì hộp đẹp.
5. Đọc một đường đi bằng lời; kiểm hướng, điều kiện, lỗi/retry/cancel khi có trong scope.
   Phân biệt fail, skipped và not reached nếu nguồn phân biệt; không tự thêm thành phần để cân bố cục.

## 3. Bố cục, import và rút gọn

6. Giữ hướng đọc, nhóm theo quan hệ thật, nhãn đọc được ở cỡ đích; kiểm fan-in/out, self-loop,
   edge ngược chiều và crossing. Đường nối không che nhãn hoặc đi xuyên node không liên quan.
   Không áp trần node, palette/font hay kiểu connector của một tác giả cho mọi sơ đồ.
7. Với import, đối chiếu ID/label/edge/container/notes trước và sau; parser thành công chưa đủ.
   Với rút gọn, ghi node/edge đã gộp, đổi hoặc bỏ, lý do và nơi xem detail trong sổ biến đổi hiện có.
   Giữ multiplicity, guard, exception và boundary quan trọng; chia overview/detail khi cần.

## 4. Tiếp cận và xuất bản

8. Đọc `<FW>/06-design-ux/accessibility.md`; cung cấp tên ngắn và mô tả quan hệ đầy đủ cho sơ đồ
   phức tạp, đặt cạnh hoặc liên kết rõ. Không dùng màu/hover làm kênh nghĩa duy nhất.
9. Với SVG, dùng semantics theo cách nhúng và ID duy nhất cho từng instance. Với tương tác,
   kiểm keyboard/focus; bản tĩnh hoặc bản thay thế vẫn chứa nghĩa thiết yếu khi xuất PNG/PDF.
   Giữ nguồn sửa được và kiểm font, clipping, line wrap, arrowhead của chính file xuất.

## 5. Kiểm chứng và bàn giao

10. So nguồn→mô hình→render; inspect kích thước thật và container hẹp khi nhúng web.
    Dùng `/ui-verify` cho tương tác/UI, renderer/export checks có sẵn cho artifact; giữ ngưỡng hiện hành.
11. Bàn giao source, file xuất, mô tả văn bản, sổ biến đổi, phiên bản và giới hạn còn mở.
    Ghi lệnh/exit code và **Pass / Fail / Not tested / N/A**; chưa render là **Not tested** về thị giác.
    Không thêm reviewer/gate mặc định, không đổi baseline để che quan hệ bị mất.
