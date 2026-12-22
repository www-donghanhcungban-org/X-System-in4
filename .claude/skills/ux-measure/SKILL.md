---
name: ux-measure
description: Đo hành vi sản phẩm, thiết kế tracking plan, event analytics, adoption funnel, activation, retention và đánh giá sau launch. Dùng khi cần gắn sự kiện đo tính năng, kiểm event bị đếm trùng, xác định mẫu số funnel, chẩn đoán ít người dùng tính năng, xem chỉ số sau ra mắt hoặc /ux-measure. Nối mục tiêu với hợp đồng sự kiện và dữ liệu thật qua analytics wrapper hiện có.
argument-hint: "<tính năng hoặc chỉ số> [plan|instrument|readout]"
---

# /ux-measure — đo đúng kết quả và đường tới giá trị

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/product-measurement-workflow.md` cho định nghĩa metric, tracking và phân tích.
Thử nghiệm ngẫu nhiên/đọc A/B dùng `/ux-experiment`; vẽ số đã có dùng `/ui-data-viz`.

## 1. Mục tiêu và hệ đo đang có

1. Đọc brief, định nghĩa thành công, đối tượng đủ điều kiện, rollout và nhịp sử dụng dự kiến.
   Xác định hành động đem lại giá trị; mở màn hoặc click chỉ là ý định nếu kết quả chưa xảy ra.
2. Tìm wrapper/schema sự kiện, danh tính user/account, cơ chế consent và công cụ phân tích hiện có.
   Đọc các callsite liên quan; dùng quy ước dự án, không tạo kênh analytics thứ hai hoặc nhà cung cấp mới.
   Chưa có hệ đo thì giao hợp đồng tracking và cấu hình đề xuất; khả năng nhận dữ liệu ghi **Not tested**.
3. Với mỗi metric, ghi đơn vị đếm, tử/mẫu, eligibility, cửa sổ thời gian, timezone và nguồn.
   Chốt baseline/target đã có; mục tiêu đặt sau khi xem kết quả phải mang nhãn đặt sau.

## 2. Hợp đồng sự kiện và adoption

4. Nối câu hỏi → metric → sự kiện → điều kiện phát → thuộc tính cần thiết → vị trí mã.
   Tách ý định UI, kết quả nghiệp vụ, lỗi và exposure; ghi phiên bản schema và cách deduplicate khi cần.
5. Với funnel: định nghĩa exposed/tried/activated/repeated theo hành vi sản phẩm, không áp một bộ event mẫu.
   Nêu entry point lúc phát sinh nhu cầu, điều kiện quyền/flag, thứ tự bước và cửa sổ chuyển đổi.
   Chỉ dùng retention nếu tác vụ có lý do lặp; tính năng một lần không bị chấm thấp vì không quay lại.
6. Giữ thuộc tính tối thiểu cho câu hỏi; dùng enum/bucket phù hợp thay dữ liệu gõ tự do.
   ID vẫn có thể là dữ liệu cá nhân; giữ policy, consent, retention và quyền truy cập của dự án.
   Không thu thêm dữ liệu hoặc gửi vào dịch vụ ngoài chỉ để làm báo cáo đẹp hơn.

## 3. Thực thi và kiểm dữ liệu

7. Nếu nhiệm vụ gồm gắn đo: triển khai qua wrapper đã có; kết quả thành công phát sau nguồn sự thật xác nhận.
   Không phát event trong thân render. Phân biệt retry truyền tải với một hành động nghiệp vụ mới.
   Ghi event ID/idempotency theo hạ tầng; không hứa exactly-once nếu chỉ kiểm một lượt click.
8. Kiểm luồng thành công, lỗi, double click, retry, back, refresh và consent bằng test/debug sẵn có.
   Đối chiếu payload, user/account, variant, thời điểm và số lần nhận; bảo đảm lỗi analytics không chặn tác vụ.
   SDK có exposure tự động thì kiểm trước khi gắn thêm; không đánh đồng evaluate flag với thấy giao diện.
9. Trước readout: kiểm gap, trùng, join identity, rollout, bộ lọc, độ trễ và cohort đủ thời gian quan sát.
   Số giảm do event mất không được gọi là giảm adoption. Không có dữ liệu thì giao query, không điền số mẫu vào kết luận.

## 4. Diễn giải và bàn giao

10. Tính tỷ lệ từ numerator/denominator thật; chỉ so cohort/cửa sổ có thể so được.
    Xem điểm rơi funnel rồi đối chiếu ticket/nghiên cứu; nguyên nhân chưa kiểm là giả thuyết.
    Trước/sau launch mô tả liên hệ, không chứng minh tác động nhân quả của một thay đổi.
11. Giao tracking plan, thay đổi mã nếu có, truy vấn/cấu hình, nguồn/thời điểm dữ liệu và kiểm đã chạy.
    Nêu quyết định keep/rework/remove theo mục tiêu đã thống nhất, không tự xóa tính năng hoặc bật rollout.
    Dashboard chỉ tạo khi có công cụ và phạm vi phù hợp; không thay dữ liệu thật bằng con số minh họa.
12. Dùng **Pass / Fail / Not tested / N/A** cho kiểm instrumentation; ghi caveat sát số liệu.
    Không thêm dependency, ngưỡng CI hoặc vòng reviewer chỉ vì dùng skill này.
