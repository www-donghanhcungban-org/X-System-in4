---
title: Nghiên cứu người dùng và tổng hợp bằng chứng
kind: method
updated: 2026-12-08
---

# Nghiên cứu người dùng và tổng hợp bằng chứng

Phương pháp sâu của `/ux-research`. Dùng để chuẩn bị nghiên cứu hoặc xử lý dữ liệu được cung cấp.
Phân tích đường đi của chuyên gia thuộc [task-flow-evaluation.md](task-flow-evaluation.md).
Hai loại công việc có thể bổ trợ nhau; không đổi tên walkthrough thành usability test.

## Mục lục

- [1. Câu hỏi và quyết định](#1-câu-hỏi-và-quyết-định)
- [2. Chọn phương pháp và mẫu](#2-chọn-phương-pháp-và-mẫu)
- [3. Thiết kế buổi nghiên cứu](#3-thiết-kế-buổi-nghiên-cứu)
- [4. Ghi và tổng hợp](#4-ghi-và-tổng-hợp)
- [5. Quyết định và bàn giao](#5-quyết-định-và-bàn-giao)
- [Nguồn](#nguồn)

## 1. Câu hỏi và quyết định

Bắt đầu từ một điều đội ngũ chưa biết nhưng có thể hành động khi biết. Ghi trong hồ sơ hiện có:

| Trường | Nội dung cần đủ |
|---|---|
| Quyết định | Xây, thay đổi, trì hoãn hoặc loại bỏ điều gì trong phạm vi task |
| Giả định | Niềm tin nào đang nâng đỡ quyết định; điều gì có thể bác bỏ nó |
| Đối tượng | Hành vi, nhiệm vụ, kinh nghiệm và điều kiện sử dụng liên quan |
| Nguồn đã có | Ghi chép, ticket, analytics, nghiên cứu cũ; ngày và phạm vi còn phù hợp |
| Điều chưa biết | Câu hỏi mà nguồn hiện có chưa trả lời |
| Hành động sau học | Quyết định có thể đổi theo những kết quả khác nhau |

Không dùng nghiên cứu chỉ để tìm người đồng ý với một phương án đã chọn.
Nếu mục tiêu đã rõ và lỗi đã có bằng chứng đủ, sửa trong phạm vi thay vì mở thêm nghiên cứu mặc định.
Tách câu hỏi về nhu cầu, khả năng dùng, cảm nhận, tần suất và tác động nhân quả; một phương pháp
không mặc nhiên trả lời được tất cả. Giữ nguồn gốc của mỗi loại bằng chứng khi kết hợp.

## 2. Chọn phương pháp và mẫu

| Điều cần biết | Cách tiếp cận | Điều không suy ra trực tiếp |
|---|---|---|
| Công việc, bối cảnh và cách xoay xở | Phỏng vấn theo sự kiện gần đây, quan sát nếu được phép | Nhu cầu thị trường theo tỷ lệ hoặc sẵn sàng trả tiền thật |
| Một luồng có thể hoàn thành không | Usability với tác vụ thực tế trên prototype/bản chạy | Conversion thực tế của toàn người dùng |
| Điểm rơi ở quy mô sử dụng | [Đo hành vi](product-measurement-workflow.md) | Lý do trong đầu từng người |
| Tác động của một thay đổi | [Thử nghiệm](ux-experiment-workflow.md) phù hợp | Cơ chế tâm lý nếu chưa có nghiên cứu bổ sung |

Tuyển theo hành vi gần đây và điều kiện tác vụ, không chỉ chức danh hoặc tự nhận là người dùng giỏi.
Xem có cần người đã bỏ dùng, người chưa dùng, thiết bị khác hoặc nhu cầu tiếp cận cụ thể không.
Ghi nguồn tuyển, incentive nếu có, phần mẫu khó tiếp cận và thiên lệch có thể có.
Không mặc định loại mọi nhân viên/chuyên gia nếu chính họ là nhóm mục tiêu; nêu lý do chọn/loại.

Quy mô mẫu phụ thuộc nhóm khác nhau, câu hỏi và mức chắc chắn cần thiết. Nghiên cứu định tính nhỏ
có thể phát hiện vấn đề nhưng không cung cấp ước lượng tỷ lệ chính xác cho quần thể.
Sự lặp lại chủ đề trong một nhóm không chứng minh đã bao phủ mọi nhóm.
Chỉ lên kế hoạch liên hệ khi chưa có quyền gửi; không tự gửi thư tuyển hoặc gọi dịch vụ panel.

## 3. Thiết kế buổi nghiên cứu

### Phỏng vấn khám phá

Đi từ một sự kiện đã xảy ra: bối cảnh → tác nhân → bước đã làm → công cụ/người liên quan → kết quả.
Hỏi sâu lúc có quyết định, workaround, chi phí hay mâu thuẫn; tránh pitch tính năng trước đoạn này.
Ví dụ câu hỏi do khung này đề xuất: “Lần gần nhất cần tổng hợp số liệu cho cuộc họp, bạn bắt đầu ở đâu?”
Theo sau bằng “Bạn đã làm gì tiếp?” và yêu cầu minh họa được phép dùng nếu có ích.
Phân biệt lời kể với quan sát trực tiếp. Đừng chuyển “tôi nghĩ sẽ dùng” thành hành vi đã dùng.

### Usability theo tác vụ

Viết mục tiêu bằng ngôn ngữ công việc, không gợi tên nút hoặc hướng dẫn từng bước.
Ví dụ giả lập: “Bạn cần tìm đơn giao muộn để trả lời khách trước cuộc gọi.”
Tránh “Chọn bộ lọc Giao muộn”; câu đó đã cho đáp án điều hướng.

| Tác vụ | Bắt đầu | Dữ liệu thử | Thành công quan sát | Trợ giúp | Điều kiện dừng |
|---|---|---|---|---|---|
| Điền theo sản phẩm | Route/trạng thái | Fixture hợp lệ | Kết quả cụ thể | Hành vi nào tính assisted | Bỏ cuộc, hết thời gian đã chọn hoặc bất tiện |

Chọn thứ tự để tránh tác vụ trước tiết lộ lời giải tác vụ sau; cân nhắc đổi thứ tự khi so hai thiết kế.
Chuẩn bị trạng thái rỗng/lỗi/quyền cần kiểm. Đừng chấm người tham gia thất bại vì fixture hỏng.
Kịch bản điều phối nêu quyền dừng, cách lưu/dùng dữ liệu, câu hỏi trung tính và cách đánh dấu trợ giúp.
Với test không điều phối, hướng dẫn phải tự đủ và có cách báo hoàn tất/bỏ cuộc.
Đo thời gian phải có ranh giới thống nhất; ghi thời gian môi trường lỗi riêng khi nó làm sai phép đo.

## 4. Ghi và tổng hợp

Dùng ID giảm định danh. Mỗi dòng bằng chứng có participant/segment, task, timestamp hoặc vị trí nguồn,
hành động, lời nói nếu có, kết quả và can thiệp của người điều phối.
Giữ dữ liệu gốc ở nơi được phép; không sao transcript chứa thông tin cá nhân vào repo cho tiện.

Tách bốn lớp: **quan sát → diễn giải → giả thuyết → đề xuất**.
Mỗi chủ đề phải nối lại được các quan sát cụ thể; trích dẫn không đại diện thay toàn bộ dữ liệu.
Lưu quan sát trái chiều và hành vi thành công để tránh chỉ tìm lỗi hoặc phá phần đang hiệu quả.
Nếu lời nói khác hành động, giữ cả hai và mô tả sự khác biệt, không đoán động cơ.

| Finding | Nguồn | Phạm vi | Tác động | Độ tin cậy | Điều trái chiều | Quyết định hỗ trợ |
|---|---|---|---|---|---|---|
| Mô tả cụ thể | ID + vị trí | n người trong N cùng nhóm | Cản/chậm/hồi phục | Theo chất lượng bằng chứng | Có/không/chưa tìm | Thay đổi hoặc học tiếp |

Đếm người và số lần riêng; một người gặp lỗi mười lần không thành mười người.
Ưu tiên theo tác động và phạm vi, không nhân các điểm tùy ý thành độ chính xác giả.
Số đếm từ mẫu nhỏ có thể mô tả phát hiện; không gọi “60% người dùng” khi mới là 3 trong 5 người thử.
Chỉ gộp nhóm khi điều kiện đủ tương đồng; ghi nhóm yếu/mất dữ liệu và các task không hoàn tất.

## 5. Quyết định và bàn giao

Plan gồm câu hỏi, phương pháp, mẫu, script, task và cách ghi; synthesis thêm bằng chứng, finding,
trường hợp trái chiều, quyết định và điều chưa trả lời. Dùng hồ sơ task sẵn có nếu chứa đủ.
[TASK-TRIAL.md](../templates/TASK-TRIAL.md) ghi kết quả thật; không thêm trường hợp người giả vào số mẫu.
Nghiên cứu chưa chạy ghi **Not tested**; không lấy tính hợp lý của script làm kết quả nghiên cứu.
Chuyển thay đổi nội dung sang `/ui-content`, đường đi sang `/ux-flow`, UI sang `/ui-design`.
Sau sửa, chọn kiểm nhỏ nhất có thể xác nhận giả thuyết quan trọng; không hứa hiệu quả đo lường khi chưa đo.

## Nguồn

- [Product Engineer Skills — user interviews](https://github.com/Trystan-SA/product-engineer-skills/blob/5e0534c97f29b82a5e2077000eb1cb8732f03296/skills/user-interviews/SKILL.md), MIT; đọc 2026-12-08: quyết định, sự kiện quá khứ, dấu vết và quan sát trái giả định.
- [Usability test plan](https://github.com/Trystan-SA/product-engineer-skills/blob/5e0534c97f29b82a5e2077000eb1cb8732f03296/skills/usability-test-plan/SKILL.md), MIT; đọc 2026-12-08: task trung tính, unaided/assisted và giới hạn mẫu.
- [Task-flow evaluation](task-flow-evaluation.md): phân biệt walkthrough và thử người dùng; nhà của đánh giá luồng.
