---
name: ui-demo
description: Dựng hình minh hoạ UI sản phẩm, poster, hero demo, bento trình diễn hoặc đoạn walkthrough có con trỏ và chuyển động. Dùng khi cần "làm demo sản phẩm chạy loop", "minh hoạ tính năng bằng giao diện", "video ngắn thao tác trên app", "product shot cho hero" hay /ui-demo. Chốt hành động và kết quả, dàn cảnh ở kích thước thật, tạo trạng thái tĩnh rồi kiểm toàn bộ diễn tiến và bản xuất.
argument-hint: "<tính năng cần minh hoạ> [still|loop|walkthrough]"
---

# /ui-demo — diễn giải một tính năng bằng cảnh có thể kiểm

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/product-demo-workflow.md` cho storyboard, playback và bản xuất.
Quyền, cổng và mốc duyệt theo dự án. Đây là nội dung trình diễn; prototype thao tác nghiệp vụ dùng `/ui-design`.
Nếu cần xác minh app thật, dùng `/ui-verify`; cảnh mô phỏng không là bằng chứng app đã chạy đúng.

## 1. Chốt câu chuyện và nơi đặt

1. Đọc brief, UI thật, component/token và quyền dùng asset. Xác định người xem cần hiểu điều gì,
   nơi đặt, kích thước hiển thị, nền xung quanh, định dạng và chế độ still/loop/phát một lần/theo thao tác.
2. Viết chuỗi **trạng thái đầu → tác động → thay đổi → kết quả**; chọn một điểm nhìn chính.
   Mỗi nhịp có nguyên nhân, đối tượng, nội dung cần đọc và thời điểm kiểm; chỉ thêm nhịp có ích.
3. Phân biệt capture app thật, mô phỏng bằng component và dữ liệu minh hoạ. Giữ tính năng/claim đúng nguồn;
   không dùng cảnh mô phỏng để tạo bằng chứng khách hàng, tính năng đã phát hành hoặc kết quả thật.

## 2. Dựng cảnh và khung tĩnh

4. Tái dùng component/token phù hợp; tách lớp trình diễn khỏi logic nghiệp vụ thật.
   Chốt khung, crop và mật độ ở kích thước nơi đặt. Bản hẹp có thể đổi bố cục để giữ nội dung quan trọng.
5. Làm poster thể hiện ý chính hoặc kết quả đã ổn định trước. Giữ chữ, trạng thái, chú giải và control
   của câu chuyện đọc được; phần nền có thể giản lược nhưng không thay nội dung chính bằng khối giả.
6. Định nghĩa timeline bằng trạng thái và mốc; đo vị trí mục tiêu từ layout hiện tại khi con trỏ cần chạm.
   Thay đổi kích thước, font tải muộn và nội dung dài không được làm con trỏ rời đối tượng.

## 3. Hoàn thiện playback có thể lặp lại

7. Chuyển cảnh có quan hệ: thao tác tạo phản hồi, kết quả giữ đủ thời gian đọc, reset có lý do.
   Chặn timer/timeline chồng khi replay, đổi route hoặc resize; cleanup phần đã tạo.
   Dữ liệu mẫu và đầu vào capture cần ổn định để so phiên bản trước/sau.
8. Bổ sung poster/reduced-motion, pause/replay hoặc điều khiển phù hợp cách phát.
   Control thật có ngữ nghĩa và focus; phần UI chỉ để minh hoạ không giả vờ nhận thao tác nghiệp vụ.

| Tín hiệu | Nhà tham chiếu |
|---|---|
| Ngắt, đảo, gesture hoặc phối hợp nhiều đối tượng | `/ui-motion`; `<FW>/06-design-ux/interaction-motion-workflow.md` |
| Khung, chữ, tương phản hoặc crop yếu | `<FW>/06-design-ux/visual-refinement.md` |
| Bố cục hero và câu chuyện cả trang | `/ui-marketing` |
| Ngưỡng tiếp cận và responsive | `<FW>/06-design-ux/accessibility.md`, `<FW>/06-design-ux/responsive-and-mobile-first.md` |

## 4. Xem cả chuỗi và xuất đúng định dạng

9. Kiểm poster, các mốc trước/trong/sau tác động, toàn chuỗi phát và điểm nối vòng ở kích thước đích.
   Xem bản hẹp, replay liên tiếp và reduced-motion; sửa lỗi crop, trạng thái, con trỏ hoặc reset rồi kiểm lại.
   Dãy ảnh kiểm từng mốc không thay bằng chứng phát liên tục. Dùng `/ui-verify` cho phần web áp dụng.
10. Mở chính file đã xuất khi có yêu cầu video/ảnh; kiểm kích thước, tỉ lệ, font, thời lượng và frame lỗi.
    Bàn giao nguồn sửa được, poster, kết quả xuất, cách replay, giới hạn mô phỏng, lệnh + exit code.
    Ghi **Pass / Fail / Not tested / N/A** riêng cho render, playback và export; chưa chạy là **Not tested**.
    Không cài runtime, provider, hook hoặc thêm reviewer chỉ vì công cụ tham khảo sử dụng chúng.
