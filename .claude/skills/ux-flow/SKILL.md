---
name: ux-flow
description: Phân tích luồng tác vụ, kiến trúc thông tin (IA), cognitive walkthrough và ma sát trong onboarding, đăng ký, tìm kiếm, checkout hoặc luồng nhiều màn. Dùng khi người dùng nói "soi luồng", "người mới bị lạc", "rút ngắn thao tác", "khó tìm chức năng", "so sánh hai luồng", "chuẩn bị thử usability" hay /ux-flow. Truy vết bước và nhánh thật, phân biệt quan sát với giả thuyết, đề xuất cải thiện theo tác động.
argument-hint: "<tác vụ hoặc luồng> [điểm vào → kết quả]"
---

# /ux-flow — hiểu đường đi và chỗ người dùng có thể mắc

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/task-flow-evaluation.md` để phân tích luồng, bằng chứng và mức tác động.
Dùng lại brief, hồ sơ tính năng và kết quả còn hợp lệ; không mở thêm một vòng audit mặc định.

## 1. Chốt tác vụ và căn cứ

1. Đọc yêu cầu, brief/SPEC, route, control, handler và trạng thái liên quan.
   Ghi người dùng/kiến thức ban đầu, quyền, thiết bị/cách nhập liệu, điểm vào và kết quả quan sát được.
   Tái dùng `<FW>/templates/DESIGN-BRIEF.md`; brief đủ thì làm tiếp, không hỏi lại để đủ thủ tục.
2. Xác định bản đang xét và nguồn: app chạy, mã, ảnh/prototype, dữ liệu sử dụng hoặc buổi thử thật.
   Gắn mỗi kết luận với nguồn cụ thể; tách quan sát bản chạy, truy vết mã, suy luận và thử người dùng.
   Thiếu nguồn thì ghi **Chưa rõ**; ảnh một màn không chứng minh được nhánh, thời gian hoặc khả năng hồi phục.

## 2. Đi từng bước như người mới

3. Lập đường đi thông thường từ điểm vào tới thành công bằng route/trạng thái, nhãn control thật,
   hành động, đích và nhánh chính/bỏ qua/quay lại/lỗi/lần sau khi áp dụng.
   Phân biệt đường ngắn nhất với đường người dùng có thể tìm thấy; không dùng URL ẩn để bỏ bước cần kiểm.
4. Với mỗi hành động, hỏi bốn điều: người dùng có biết mục tiêu kế tiếp, thấy control phù hợp,
   hiểu control liên quan mục tiêu, và nhận ra kết quả/phản hồi để đi tiếp không?
   Trả lời theo kiến thức của người dùng trong brief, không theo hiểu biết mã nguồn của agent.
   Ghi giả thuyết vướng mắc cùng căn cứ; walkthrough của agent không phải thử usability với người thật.
5. Khi khó tìm thông tin: kiểm nhóm nội dung, nhãn, điều hướng và tìm kiếm theo tác vụ.
   Kiểm lối vào ngoài trang chủ, tên xuyên màn, kết quả rỗng và đường trở lại; không áp luật tối đa ba click.

## 3. Đánh giá ma sát và hồi phục

6. Đếm riêng hành động kích hoạt, ô cần nhập, màn, quyết định, chờ chặn và chuyển ngữ cảnh.
   Nêu cách đếm, ranh giới bắt đầu/kết thúc và nguồn đo/truy vết; so trước/sau trong cùng điều kiện.
   Số click không phải thời gian hay chất lượng UX; bớt bước có thể làm tăng sai sót hoặc mất quyền kiểm soát.
7. Với từng bước, chọn trạng thái có thể xảy ra từ `<FW>/06-design-ux/ui-states-and-feedback.md`.
   Kiểm lỗi/retry, quay lại/refresh, hết phiên, thao tác lặp và dữ liệu giữ lại theo rủi ro của luồng.
   Ghi người dùng phải nhập/làm lại gì; phân biệt đã xử lý, xử lý yếu, thiếu, ngõ cụt và chưa kiểm.
8. Xếp vấn đề theo tác động đến tác vụ và khả năng hồi phục; ghi độ tin cậy riêng.
   Tần suất chỉ lấy từ dữ liệu quan sát có mẫu số; không bịa tỷ lệ bỏ ngang hoặc tổng điểm UX.
   Đề xuất thay đổi nhỏ, nêu đánh đổi và cách kiểm; giữ yêu cầu nghiệp vụ, quyền, consent và an toàn dữ liệu.

## 4. Kiểm điều còn thiếu và bàn giao

9. Nếu nhiệm vụ đã gồm sửa giao diện, thực thi trong phạm vi qua `/ui-design`, kiểm bản chạy qua `/ui-verify`.
   Dùng lại bằng chứng hợp lệ; không thêm dependency, CI budget hoặc `review`/`review-alt` mặc định.
   Không có browser/app thì ghi **Not tested** cho tương tác/render chưa chạy, vẫn giao phân tích có căn cứ.
10. Khi cần thử với người thật, chuẩn bị tác vụ không gợi tên control và tiêu chí thành công/trợ giúp trước buổi thử.
    Dùng `/ux-research` nếu nhiệm vụ cần plan/script, tuyển mẫu hoặc synthesis chuyên sâu từ ghi chép thật.
    Dùng `<FW>/templates/TASK-TRIAL.md` cho kết quả thực tế và
    `<FW>/00-method/design-outcome-contract.md` khi dự án cần kiểm hợp đồng bằng chứng.
    Không ghi persona giả lập hay agent chạy app thành người tham gia, không thêm trường vào schema hiện có.
11. Bàn giao trong hồ sơ task: tác vụ/phạm vi, bảng đường đi, điểm mắc kèm nguồn,
    ma sát/hồi phục, thay đổi ưu tiên và điều chưa xác minh. Không bắt tạo thêm file khi hồ sơ đã chứa đủ.
    Kết quả kiểm dùng **Pass / Fail / Not tested / N/A**; giả thuyết hành vi giữ nhãn giả thuyết tới khi có bằng chứng.
