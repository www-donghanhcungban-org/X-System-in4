---
name: ui-marketing
description: Xây trang marketing phục vụ quyết định mua, đặt lịch hoặc dùng thử — landing ra mắt sản phẩm, trang giá, giới thiệu dịch vụ và sự kiện. Dùng khi cần sắp lại lời hứa, bằng chứng, băn khoăn và CTA để khách quyết định; giải thích khác biệt các gói, kỳ thanh toán và bước đăng ký; hoặc /ui-marketing. Thực thi cấu trúc thuyết phục bằng nội dung và sản phẩm thật.
argument-hint: "<trang marketing> [mục tiêu hoặc đối tượng]"
---

# /ui-marketing — từ lời hứa tới hành động có căn cứ

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/marketing-interface-workflow.md` khi tạo trang, thay cấu trúc thuyết phục
hoặc lời hứa chưa có bằng chứng; sửa nhỏ chỉ cần phần khớp vấn đề. Quyền, cổng và mốc duyệt theo dự án.
Thiết kế màn hình vận hành hoặc prototype chức năng dùng `/ui-design`; nghiên cứu mẫu dùng `/ui-reference`.

## 1. Chốt việc khách cần làm

1. Đọc brief, trang hiện tại, nội dung thật, token/component và nơi CTA sẽ dẫn tới.
   Xác định khách, điều họ đang cân nhắc, lời hứa chính, hành động và phạm vi trang được giao.
2. Chọn cấu trúc theo việc: mua, đặt lịch, tải app, dùng thử, đăng ký, tham dự hoặc liên hệ.
   Ghi điều khách phải biết để hành động; giữ giá, điều kiện, địa điểm và thông tin nghiệp vụ đúng nguồn.
3. Lập bảng ngắn **lời hứa → bằng chứng → băn khoăn → hành động** trong brief hiện có.
   Phân biệt dữ kiện đã có, mẫu minh hoạ và chỗ thiếu; không tạo logo khách hàng, review hay số liệu.

## 2. Xây câu chuyện bằng nội dung và sản phẩm

4. Viết dàn trang theo câu hỏi của khách. Mỗi section có mục đích, nội dung, vật liệu minh chứng
   và quan hệ với CTA; không thêm section chỉ để đủ một công thức landing page.
5. Giữ hướng thị giác/token của dự án. Khi cần hướng mới, dùng quy trình chọn hướng của `/ui-design`;
   khi chỉ thiếu hierarchy, type hoặc nhịp đọc, dùng `<FW>/06-design-ux/visual-refinement.md`.
6. Dùng sản phẩm, công việc, địa điểm hoặc kết quả thật phù hợp lời hứa. Chọn crop ở kích thước hiển thị;
   mô phỏng chưa có thật phải được nhận diện là minh hoạ trong nội dung hoặc bàn giao phù hợp ngữ cảnh.

| Việc chuyên biệt còn thiếu | Dùng tiếp khi cần |
|---|---|
| Hero có UI minh hoạ, poster hoặc loop trình diễn | `/ui-demo` |
| So sánh tham chiếu trước khi chọn bố cục | `/ui-reference` |
| Câu chữ, nhãn, giọng và bản địa hoá | `/ui-content`; `<FW>/06-design-ux/content-and-microcopy.md` |
| Luồng sau CTA, lỗi hoặc phục hồi khó hiểu | `/ux-flow` |
| Ảnh store theo thiết bị và locale | `/ui-store-assets` |

## 3. Thực thi trang tới kết quả

7. Xây trong stack, route và component đang có; nội dung quan trọng đọc được ở màn hẹp.
   CTA có nhãn, đích đến và kết quả đúng; form có trạng thái nhập, lỗi và thành công trong phạm vi.
   Giá, kỳ thanh toán, điều kiện và liên kết cùng một offer phải nhất quán qua các section.
8. Tối ưu vật liệu theo nơi hiển thị; kiểm font, crop, chữ trên ảnh và nội dung khi media chưa tải.
   Motion phục vụ thông điệp; đọc `/ui-motion` khi có choreography, scroll hoặc vòng đời phức tạp.
   Không tự thêm dịch vụ, thư viện, tracking hoặc thao tác gửi dữ liệu thật để hoàn thiện demo.

## 4. Kiểm và bàn giao

9. Dùng `/ui-verify` với ma trận hiện hành: đọc từ đầu đến CTA, kiểm desktop/mobile, liên kết,
   bàn phím, form áp dụng, nội dung dài và lời hứa khớp hình minh chứng. Sửa lỗi quan trọng rồi kiểm lại.
10. Bàn giao trang, dàn nội dung, nguồn cho claim/asset, CTA đã kiểm, lệnh + exit code và chỗ thiếu.
    Dùng **Pass / Fail / Not tested / N/A**; chưa mở browser là **Not tested** về thị giác/thao tác.
    Tỷ lệ chuyển đổi chỉ là giả thuyết nếu chưa có đo lường phù hợp; ảnh đẹp hơn không chứng minh tăng trưởng.
    Giữ các kiểm bắt buộc của dự án; không thêm số lượt polish, điểm tự chấm hoặc reviewer mặc định.
