---
name: ui-store-assets
description: Thiết kế bộ screenshot App Store, Google Play, feature graphic và asset listing theo thiết bị và locale. Dùng khi làm ảnh giới thiệu app lên store, bản địa hóa deck screenshot sang tiếng Nhật hoặc ngôn ngữ khác, kiểm xuống dòng, xuất bundle có manifest, localize screenshot hay /ui-store-assets. Lập ma trận slot size format, dùng capture app thật và kiểm từng file xuất.
argument-hint: "<app và store> [thiết bị, locale, định dạng]"
---

# /ui-store-assets — bộ ảnh store có nguồn và kiểm được bản xuất

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/store-screenshot-workflow.md` cho ma trận slot, locale và export.
Quyền, cổng và mốc duyệt theo dự án; tạo bộ ảnh không tự mở rộng thành đăng listing hoặc phát hành app.
Ảnh hero/loop trên website dùng `/ui-demo`; thiết kế giao diện app dùng `/ui-design`.

## 1. Lập phạm vi và ma trận đầu ra

1. Đọc brief, capture hiện có, build app, thương hiệu và nơi lưu bộ ảnh đang dùng.
   Xác định store, loại slot, thiết bị, hướng màn hình, locale, thứ tự ảnh và kết quả cần giao.
2. Xác minh yêu cầu hiện hành từ tài liệu chính thức của từng store; ghi URL và ngày đọc.
   Phân biệt điều bắt buộc, khuyến nghị và lựa chọn thiết kế. Không lấy preset nguồn làm quy định store.
3. Lập ma trận **slot × thiết bị/hướng × locale × kích thước** cùng format, alpha, giới hạn và nguồn capture.
   Dùng hồ sơ hiện có; thông tin thiếu không cản phần khác thì ghi giả định và tiếp tục phần đã rõ.

## 2. Dàn nội dung từ trải nghiệm thật

4. Mỗi ảnh trả lời một câu hỏi hoặc cho thấy một khả năng cụ thể. Chọn thứ tự theo người xem cần hiểu;
   headline, proof, frame hay ảnh nối chỉ dùng khi slot cho phép và nội dung có căn cứ.
5. Capture đúng nền tảng/trạng thái/version với dữ liệu được phép dùng. Không kéo giãn màn điện thoại
   để giả bản tablet, không dựng tính năng chưa có như ảnh chụp thật; ghi rõ vật liệu minh hoạ khi áp dụng.
6. Thiết kế ở tỉ lệ đích, kiểm chữ và UI cả khi thu nhỏ. Với ảnh nối, từng crop vẫn đủ ý;
   không cắt thông tin quan trọng qua mép. Giữ nguồn, quyền dùng font, device frame và asset.

## 3. Bản địa hoá và chuẩn bị export

7. Theo danh sách locale của dự án; dịch thông điệp theo ngữ cảnh và đồng bộ capture UI nếu cần.
   Kiểm dấu tiếng Việt, font, số/ngày, xuống dòng, độ dài và RTL. Fallback không được che bản dịch còn thiếu.
8. Giữ nguồn chỉnh sửa được cùng manifest: nội dung mỗi locale, đường dẫn capture, slot, thứ tự và size.
   Tái dùng renderer/công cụ sẵn có; lưu thay đổi có thể phục hồi, không ghi đè asset gốc hoặc deck khác.

| Việc cần xử lý sâu | Nhà tham chiếu |
|---|---|
| Nội dung và locale | `<FW>/06-design-ux/content-and-microcopy.md` |
| Chữ, grouping, crop, tương phản | `<FW>/06-design-ux/visual-refinement.md` |
| Quyền dùng hình, font và frame | `<FW>/16-compliance-privacy/licensing-and-ip.md` |
| Editor có thao tác web cần kiểm | `/ui-verify` |

## 4. Kiểm chính file xuất và bàn giao

9. Chờ font/media render ổn định rồi export. Đọc metadata file để kiểm format, kích thước, alpha,
   dung lượng và đủ số file theo ma trận. Mở ảnh thật: không nền rỗng, lỗi font, sai locale hay crop.
   Xem từng ảnh độc lập, cả bộ theo thứ tự và bản thu nhỏ; kiểm riêng cấu trúc/cỡ/locale có thể đổi layout.
10. Bàn giao nguồn sửa được, bundle, contact sheet, manifest, nguồn spec, lệnh + exit code và ô còn thiếu.
    Ghi **Pass / Fail / Not tested / N/A** riêng cho metadata, thị giác và xuất file; export chưa chạy là
    **Not tested**. Không gọi bundle sẵn sàng nộp nếu còn biến thể bắt buộc chưa kiểm hoặc thiếu.
    Chỉ nộp lên store khi hành động đó nằm trong quyền đã có; không tự cài service hay dùng tài khoản trả phí.
