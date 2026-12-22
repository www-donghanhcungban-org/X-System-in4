---
name: ux-experiment
description: Thiết kế và đọc kết quả thử nghiệm A/B, split test, randomization, MDE, cỡ mẫu, power, confidence interval, guardrail và sample ratio mismatch. Dùng khi cần kiểm giả thuyết bằng thử nghiệm ngẫu nhiên, xem A/B có thắng không, phân tích SRM, chọn quy tắc dừng hoặc /ux-experiment. Ghi kế hoạch trước dữ liệu, kiểm tính hợp lệ rồi mới diễn giải tác động và quyết định triển khai.
argument-hint: "<giả thuyết hoặc dữ liệu A/B> [design|readout]"
---

# /ux-experiment — thử nghiệm trả lời được quyết định

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/ux-experiment-workflow.md` trước khi tính cỡ mẫu hoặc kết luận thử nghiệm.
Gắn đo sự kiện dùng `/ux-measure`; nghiên cứu định tính dùng `/ux-research`.

## 1. Quyết định và thiết kế

1. Viết giả thuyết từ nguồn: thay đổi nào, cho ai, kết quả mong đợi và quyết định theo từng kết quả.
   Sửa lỗi đã rõ không cần trì hoãn để A/B; thiếu traffic thì giao thiết kế khả thi và phương án học khác.
   Gộp nhiều thay đổi chỉ khi quyết định cần đánh giá cả gói; không gán kết quả cho một chi tiết riêng.
2. Ghi primary metric, guardrail, MDE có ý nghĩa thực tiễn, đơn vị randomization và eligibility.
   Khi người dùng ảnh hưởng nhau trong tổ chức, xét randomize theo account/cụm và phân tích theo đơn vị đó.
   Phân biệt đơn vị gán, đơn vị quan sát và mẫu số; session/order không tự trở thành mẫu độc lập.
3. Chốt allocation, enrollment, exposure và quần thể phân tích trước dữ liệu.
   Không lọc hậu nghiệm chỉ người click/chuyển đổi. Trigger phải hợp lệ ở cả control và treatment,
   có counterfactual logging khi cần; giữ phân tích assignment để phát hiện mất mẫu sau gán.

## 2. Khả năng đo và thực thi

4. Ước lượng cỡ mẫu bằng phương pháp/platform phù hợp với metric và đơn vị độc lập.
   Ghi baseline/variance, MDE tuyệt đối hoặc tương đối, alpha, power, allocation và giả định lưu lượng.
   Không dùng số mặc định như bảo đảm; thiếu đầu vào thì nêu khoảng kịch bản, không bịa n chính xác.
5. Chọn quy tắc dừng fixed-horizon hoặc sequential đúng phương pháp của công cụ, thời gian ổn định
   và cửa sổ kết quả trễ. Ghi segment/so sánh đã định trước, xử lý nhiều phép thử và ngoại lệ an toàn.
6. Nếu phạm vi gồm code: dùng flag/assignment ổn định hiện có, fallback phù hợp và cùng cách đo hai nhánh.
   Kiểm forced variants, quyền/eligibility, flicker, exposure, lỗi và rollback trong môi trường được phép.
   Viết code/spec không đồng nghĩa đã bật traffic production; thực thi rollout theo quyền hiện hành.

## 3. Đọc tính hợp lệ trước lift

7. Lấy dữ liệu đủ để tính lại: số đơn vị gán/quan sát, kết quả, cửa sổ, query/export và phiên bản thử nghiệm.
   Kiểm SRM theo allocation đã định, duplicate, missing, thay đổi giữa chừng, carryover và kết quả chưa chín.
   SRM là tín hiệu cần điều tra; không sửa tỷ lệ bằng xóa mẫu hoặc bỏ qua cảnh báo để tuyên bố thắng.
8. Tính effect tuyệt đối/tương đối với khoảng bất định và phương pháp phù hợp.
   Metric tỷ số/cụm cần cách ước lượng đúng; không chạy phép kiểm nhị thức cho mọi loại dữ liệu.
   Không có công cụ/thông tin đủ thì giao công thức/query hoặc giới hạn, ghi phép tính chưa thực hiện.
9. Đối chiếu khoảng ước lượng với lợi ích tối thiểu, tổn hại chấp nhận được và guardrail đã định.
   Không significant không chứng minh bằng nhau; post-hoc segment là hướng nghiên cứu tiếp.
   Kế hoạch tái dựng sau khi thấy dữ liệu mang nhãn post hoc, không viết lại thành pre-registration.

## 4. Quyết định và dấu vết

10. Giao thiết kế hoặc readout có nguồn dữ liệu, phương pháp, kết quả kiểm hợp lệ, bất định và quyết định.
    Nêu ship/iterate/keep-control theo bằng chứng; cảnh báo dữ liệu hỏng đứng trước bảng lift.
    Tách đề xuất khỏi hành động đã làm; cleanup flag/code theo quy trình release của dự án.
11. Ghi **Pass / Fail / Not tested / N/A** cho các kiểm thực sự chạy.
    Dữ liệu mô phỏng dùng thử code phải mang nhãn mô phỏng, không trở thành kết quả sản phẩm.
    Không nhập calculator bên ngoài, thêm SDK hoặc gate để hoàn thành skill.
