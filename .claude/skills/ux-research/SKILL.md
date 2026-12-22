---
name: ux-research
description: Nghiên cứu người dùng qua phỏng vấn discovery, lập kế hoạch usability test, kịch bản người điều phối và tổng hợp transcript/ghi chép thành insight có bằng chứng. Dùng khi cần phỏng vấn khách hàng, tuyển mẫu nghiên cứu, viết nhiệm vụ thử với người thật, phân tích ghi chép buổi thử, tìm nhu cầu chưa được kiểm chứng hoặc /ux-research. Nối câu hỏi nghiên cứu với quyết định sản phẩm, giữ dấu vết quan sát và dữ kiện trái giả thuyết.
argument-hint: "<quyết định hoặc câu hỏi nghiên cứu> [plan|synthesize]"
---

# /ux-research — nghiên cứu để trả lời một quyết định

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/user-research-workflow.md` cho thiết kế nghiên cứu và tổng hợp bằng chứng.
Tái dùng brief và hồ sơ nghiên cứu đã có. Walkthrough chuyên gia của một luồng dùng `/ux-flow`;
agent đóng vai persona không tạo ra người tham gia hay dữ liệu nghiên cứu.

## 1. Quyết định, nguồn và mẫu

1. Xác định quyết định đang mở, điều chưa biết và loại bằng chứng có thể đổi quyết định.
   Phân biệt tìm hiểu nhu cầu bằng trải nghiệm đã xảy ra với thử khả năng hoàn thành một tác vụ.
   Có đầu vào đủ thì làm tiếp; ghi giả định, không bắt lập lại brief để đủ biểu mẫu.
2. Kiểm nguồn được phép dùng: ghi chép/transcript, ticket, dữ liệu hành vi, prototype hay bản chạy.
   Ghi nguồn và thời điểm; không suy hành vi người dùng từ ảnh hay ý kiến của agent.
3. Chọn nhóm theo hành vi, kinh nghiệm, quyền, nền tảng và nhu cầu tiếp cận liên quan câu hỏi.
   Ghi cách tuyển, điểm thiếu đại diện và lý do quy mô mẫu; không coi một số mẫu cố định là bảo đảm.
   Soạn screener khi cần; việc liên hệ/tuyển người vẫn theo phạm vi và quyền của dự án.

## 2. Chuẩn bị buổi nghiên cứu

4. Với phỏng vấn: hỏi một lần gần đây họ thực hiện công việc, tác nhân khởi đầu, trình tự,
   công cụ, khó khăn, cách xoay xở và kết quả. Tránh giới thiệu giải pháp trước khi tìm hiểu vấn đề.
   Tách lời kể sự kiện, ý kiến, mong muốn và dự đoán; không biến lời đồng ý thành xác nhận nhu cầu.
5. Với usability: viết tình huống theo mục tiêu đời thực, tránh tên nút và đường đi cần bấm.
   Chốt trước điểm bắt đầu, dữ liệu thử, thành công quan sát được và khi nào tính là có trợ giúp.
   Cho phép bỏ cuộc; chuẩn bị lỗi/rỗng/hồi phục nếu chúng ảnh hưởng quyết định.
6. Kịch bản điều phối dùng câu hỏi trung tính, thông báo quyền dừng và cách dùng bản ghi.
   Ghi riêng mọi gợi ý/trợ giúp và lỗi môi trường; không gán lỗi prototype cho sản phẩm thật.
   Không tự gửi lời mời, xuất dữ liệu cá nhân hoặc ghi âm ngoài quyền đã được giao.

## 3. Tổng hợp không làm mất dấu vết

7. Mỗi quan sát có mã người tham gia, tác vụ, nguồn/vị trí, hành vi và lời nói nếu có.
   Trích dẫn giữ nguyên nghĩa; phần diễn giải gắn nhãn diễn giải. Không bịa câu nói hoặc điền ô trống.
   Chỉ đưa dữ liệu đã giảm định danh phù hợp vào repo; giữ dữ liệu gốc ở nơi dự án quy định.
8. Nhóm chủ đề từ quan sát, chỉ ra mẫu số theo nhóm và nêu trường hợp trái chiều.
   Tách số người gặp vấn đề với số lần gặp; mẫu nhỏ mô tả bằng số đếm, không suy tỷ lệ toàn bộ thị trường.
9. Xếp vấn đề theo tác động đến tác vụ, khả năng hồi phục và độ tin cậy; tần suất là dữ liệu riêng.
   Nối mỗi đề xuất với nguồn, điều còn chưa rõ và quyết định có thể đưa ra; tránh tự tạo persona đẹp mắt.

## 4. Bàn giao và thực thi theo phạm vi

10. Giao plan/script khi chưa có buổi thử; giao synthesis khi có dữ liệu thật.
    Dùng `<FW>/templates/TASK-TRIAL.md` nếu cần ghi kết quả tác vụ, không thêm schema bằng chứng mới.
    Thiếu người tham gia hoặc quyền đọc dữ liệu thì ghi **Not tested**, vẫn hoàn tất phần chuẩn bị.
11. Nếu nhiệm vụ gồm sửa: chuyển insight có căn cứ sang `/ui-design`, `/ui-content` hoặc `/ux-flow`.
    Hiệu quả sau sửa cần quan sát lại hoặc đo phù hợp; không ghi tăng conversion từ một walkthrough.
12. Báo quyết định được hỗ trợ, bằng chứng mạnh nhất, dữ kiện trái kỳ vọng, giới hạn mẫu và bước kế.
    Tái dùng kết quả còn hợp lệ; không mở vòng nghiên cứu hoặc reviewer mới cho mọi thay đổi nhỏ.
