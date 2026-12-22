---
name: design-presentation
description: Xây deck, board, case study và bản trình bày phương án thiết kế hoặc sản phẩm bằng câu chuyện, visual và bằng chứng; chuẩn bị HTML, PDF hoặc bản trình chiếu chỉnh sửa được. Dùng khi người dùng nói "deck trình bày thiết kế", "thuyết trình phương án", "board so sánh concept", "case study sản phẩm", "xuất slide editable" hay /design-presentation.
argument-hint: "<phương án, sản phẩm hoặc nội dung> [deck|board|case-study|export]"
---

# /design-presentation — trình bày phương án có căn cứ và file dùng được

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/design-presentation-workflow.md` và hướng dẫn công cụ đích đang có.
Thiết kế màn hình sản phẩm dùng `/ui-design`; chart dùng `/ui-data-viz`, quan hệ dùng `/ui-diagram`.
Giữ mốc duyệt, quyền và cổng dự án; không thêm checkpoint hỏi hoặc ép HTML-first.

## 1. Mục đích và hợp đồng đầu ra

1. Đọc brief, source, template/brand và tình trạng sản phẩm. Ghi người xem, quyết định/thông điệp,
   trình chiếu hay tự đọc, thời lượng, ngôn ngữ và nơi dùng; phân biệt concept với bản đã triển khai.
2. Chọn board/deck/document/web theo yêu cầu; ghi format, ratio, font, offline, notes và editability.
   Dùng công cụ host/dự án hỗ trợ, đọc khả năng export thật. Không hỏi lại điều đã đủ căn cứ.
   Không gọi ảnh toàn slide đặt trong PPTX là bản chỉnh sửa được nội dung.

## 2. Câu chuyện và hệ bố cục

3. Lập outline: mục đích từng phần, claim, evidence, visual và liên kết sang phần sau.
   Dùng số/đơn vị, nguồn, ngày/phiên bản thật; thiếu đo lường thì ghi giả thuyết, không bịa kết quả.
   Screenshot/quote giữ đúng ngữ cảnh; chart và diagram tạo từ dữ liệu/quan hệ chính xác.
4. So concept theo cùng brief, cỡ, mức hoàn thiện và ngữ cảnh; nêu trade-off và khuyến nghị có lý do.
   Chuyển chi tiết sang phụ lục/notes khi phù hợp, giữ dữ kiện cần cho kết luận người đọc thấy được.
5. Giữ type hierarchy/grid/spacing và vai trò màu nhất quán; thay nhịp/layout theo loại nội dung.
   Làm mẫu thông điệp chính và ca khó về mật độ/font/visual; thử export trước khi nhân rộng.
   Cỡ chữ theo khoảng cách đọc thật; chia nội dung thay vì thu chữ để nhét hết.

## 3. Sản xuất theo format đích

6. Với native editable, dùng text/shape/chart hỗ trợ sửa, group/layer rõ; ghi phần raster hóa.
   Với HTML, đợi font/asset sẵn sàng theo trạng thái thực, kiểm navigation và print riêng.
7. Với converter, đối chiếu text, shape, chart, font, effects, link và notes cần giữ.
   Kiểm fallback làm đổi wrap/text box; sửa source rồi sinh lại, không vá export lệch nguồn.
   Không nhập script/global install hay giới hạn CSS riêng của upstream thành chuẩn mặc định.

## 4. Kiểm chứng và bàn giao

8. Mở artifact đích, kiểm đủ trang và thứ tự; inspect từng trang và toàn deck cho clipping,
   overlap, crop, font, số liệu, nguồn và phần interactive biến mất khi xuất tĩnh.
   Nếu renderer bất thường, đối chứng file cùng loại đã biết đúng; thumbnail không đủ nghiệm thu.
9. Đọc `<FW>/06-design-ux/accessibility.md`: title riêng, reading order, alt, màu và tương phản.
   Dùng checker của công cụ khi có; PDF có text chọn được chưa chứng minh accessibility.
   HTML/board tương tác dùng `/ui-verify` cho keyboard/focus và hành vi thật.
10. Bàn giao source, deliverable, phần editable/rasterized, nguồn bằng chứng và hướng dẫn sửa/xuất.
    Ghi app/renderer đã thử, lệnh/exit code, **Pass / Fail / Not tested / N/A** và phần còn mở.
    Chưa mở file đích thì export **Not tested**; không tự gửi/publish cho bên khác hoặc thêm reviewer.
