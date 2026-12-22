---
name: ui-content
description: Viết và sửa microcopy, nhãn nút, thông báo lỗi, hướng dẫn khôi phục, empty state, thuật ngữ và chuỗi bản địa hóa trong sản phẩm. Dùng khi câu chữ UI khó hiểu, CTA mơ hồ, cần giọng tiếng Việt tự nhiên, đồng nhất terminology, kiểm i18n/RTL/plural hoặc /ui-content. Nối nội dung với hành động và trạng thái thật, giữ thông tin cần để người dùng quyết định.
argument-hint: "<màn hình hoặc bộ chuỗi> [locale và giọng]"
---

# /ui-content — nội dung giúp hiểu và thực hiện tác vụ

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/interface-content-workflow.md` cho content inventory và vòng sửa trong ngữ cảnh.
Quy ước ngôn ngữ/IME/i18n ở `<FW>/06-design-ux/content-and-microcopy.md`.
Trang thuyết phục mua/đăng ký dùng `/ui-marketing` khi cần cả cấu trúc nội dung và bố cục.

## 1. Hiểu trạng thái và người đọc

1. Đọc task, màn/route, component, string catalog và GLOSSARY của sản phẩm.
   Xác định người đọc cần biết gì trước hành động, kết quả thật sau hành động và điều họ có thể sửa.
   Tái dùng tone/thuật ngữ hiện có; không đổi giọng toàn app vì một câu chưa hay.
2. Lập inventory vừa đủ: key/vị trí, trạng thái, chuỗi hiện tại, vấn đề, chuỗi đề xuất và căn cứ.
   Kiểm sự thật từ handler/contract/tài liệu: có lưu chưa, có gửi chưa, có tính phí hay có thể hoàn tác không.
   Thiếu sự thật thì ghi thiếu và dùng câu trung tính; không bịa số liệu, lời chứng thực hoặc tính năng.
3. Xác định locale, độ dài, cách xưng hô, mức trang trọng và yêu cầu domain.
   Giữ thông tin quan trọng cho quyết định; ngắn hơn không mặc nhiên rõ hơn.

## 2. Viết theo mục đích của chuỗi

4. Nhãn hành động nói việc sẽ xảy ra; tên đồ vật/hành động nhất quán qua màn, tìm kiếm và trợ giúp.
   Link dẫn đi khác button thực hiện; tên truy cập giữ từ nhãn nhìn thấy theo yêu cầu tiếp cận.
   Hành động phá hủy nêu đối tượng/hệ quả và đường phục hồi thực có, không hứa undo khi không có.
5. Error cho biết điều gì thất bại, dữ liệu đã được giữ hay chưa và bước sửa phù hợp.
   Tách lỗi field, quyền, mạng, server và xung đột; tránh mã kỹ thuật vô nghĩa với người dùng.
   Không lộ dữ liệu riêng hoặc nói chắc thao tác thất bại khi trạng thái server còn chưa xác định.
6. Empty state phân biệt chưa có dữ liệu, không có kết quả, lọc quá hẹp, thiếu quyền và lỗi tải.
   Loading nói đúng tiến độ biết được; success xác nhận kết quả và bước tiếp nếu có ích.
   Consent/pricing/cancel giữ lựa chọn rõ, không làm xấu lựa chọn từ chối hoặc giấu điều kiện.

## 3. Bản địa hóa và thực thi

7. Dùng hệ i18n đang có, giữ key ổn định khi phù hợp; tránh nối mảnh câu làm hỏng thứ tự ngôn ngữ.
   Kiểm biến nội suy, plural/select, locale số/ngày/tiền và timezone theo hợp đồng dữ liệu.
   Không dịch identifier/code/brand theo suy đoán; dùng glossary và nguồn được giao.
8. Với tiếng Việt, kiểm dấu, NFC, chính tả, cách xưng hô và câu lặp sáo rỗng.
   Với RTL/mixed script nếu thuộc scope, kiểm direction/logical layout và chuỗi gồm số hoặc tên riêng.
   Giữ cơ chế escaping; không đưa HTML không tin cậy vào bản dịch để sửa bố cục.
9. Sửa trong string source/component đúng nhà; xem long string, plural zero/one/many khi áp dụng,
   text expansion, text scaling, truncation và nhãn điều khiển. Nội dung mẫu phải mang nhãn mẫu.

## 4. Kiểm trong ngữ cảnh và bàn giao

10. Đọc toàn tác vụ với nội dung mới; xác nhận câu chữ khớp trạng thái thật và thứ tự người dùng gặp.
    Dùng lint/i18n tests hiện có và bản render khi có công cụ; kiểm file không chứng minh layout đã đọc được.
    Dịch chưa được người thông thạo kiểm thì ghi giới hạn, không tự nhận đã được native reviewer duyệt.
11. Giao chuỗi sửa theo key/vị trí, lý do, glossary delta và các trường hợp chưa xác minh.
    Dùng **Pass / Fail / Not tested / N/A** cho kiểm chạy được; kết luận tăng conversion cần dữ liệu riêng.
    Không mở thêm gate hoặc yêu cầu người dùng duyệt từng câu nếu phạm vi đã cho phép thực thi.
