---
title: Đo hành vi, adoption và hiệu quả sau ra mắt
kind: method
updated: 2026-12-08
---

# Đo hành vi, adoption và hiệu quả sau ra mắt

Phương pháp của `/ux-measure`: một câu hỏi sản phẩm phải nối được tới định nghĩa số và dữ liệu kiểm lại được.
Không mặc định dự án cần vendor, dashboard hoặc thu thêm dữ liệu. Dùng hệ đo và quyền hiện có.

## Mục lục

- [1. Hợp đồng metric](#1-hợp-đồng-metric)
- [2. Adoption và entry point](#2-adoption-và-entry-point)
- [3. Tracking plan](#3-tracking-plan)
- [4. Kiểm instrumentation](#4-kiểm-instrumentation)
- [5. Phân tích sau launch](#5-phân-tích-sau-launch)
- [Nguồn](#nguồn)

## 1. Hợp đồng metric

Đọc brief, mục tiêu, guardrail, rollout, query/dashboard cũ và wrapper đo đang dùng.
Tên như “activation” hay “active user” không đủ làm định nghĩa; kiểm code và dữ liệu thực hiện nó.

| Trường | Câu hỏi cần trả lời |
|---|---|
| Kết quả | Giá trị nào người dùng thực sự nhận được |
| Tử số | Hành vi thành công nào, đếm bao nhiêu lần trên mỗi đơn vị |
| Mẫu số | Ai đủ điều kiện, quyền/gói/nền tảng/flag nào |
| Đơn vị | Người, account, phiên, thao tác hay đơn hàng |
| Thời gian | Window, timezone, ngày bắt đầu, thời gian dữ liệu đến trễ |
| Nguồn | Event/query/report nào; phiên bản, filter và timestamp |
| Diễn giải | Tăng/giảm nghĩa gì; metric có thể bị tối ưu sai ra sao |

Mở màn, xem hướng dẫn, click và gửi request là tín hiệu khác hoàn tất tác vụ.
Giữ metric gần kết quả cần biết; thêm guardrail khi tối ưu chỉ số chính có thể gây hại ở chỗ khác.
Baseline, target và ngày xem lại lấy từ quyết định đã có. Nếu tái dựng sau launch, ghi rõ thời điểm đó.
Không điền số “hợp lý” vào cột measured. Dữ liệu mẫu chỉ kiểm schema và phép tính.

## 2. Adoption và entry point

Lập đường đủ điều kiện → biết/có cơ hội thấy → bắt đầu → nhận giá trị → dùng lại khi cần.
Mỗi sản phẩm có thể bỏ/đổi bước; không tạo funnel chuẩn nếu hành vi không tuần tự.
Ghi các điểm vào và thời điểm nhu cầu xuất hiện: route, quyền, flag, context, lời hứa và action.
Khoảng trống giữa nhu cầu và nơi tìm thấy tính năng là một giả thuyết discoverability, chưa phải nguyên nhân đã đo.

| Đoạn cần xem | Kiểm trước khi đề xuất sửa |
|---|---|
| Ít người đủ điều kiện thấy entry point | Quyền, rollout, vị trí, cách log exposure và đúng mẫu số |
| Thấy nhưng không bắt đầu | Nội dung giá trị, nhu cầu đúng lúc, click/intent đã log đúng chưa |
| Bắt đầu nhưng không xong | Nhánh lỗi, nỗ lực trước giá trị, mạng/quyền và dữ liệu mất |
| Không dùng lại | Tần suất tác vụ kỳ vọng, kết quả đã đủ cho công việc một lần hay chưa |
| Rời sau thời gian đầu | Cohort đã đủ tuổi, thay đổi sản phẩm và bằng chứng từ người đã bỏ dùng |

Empty state, mẫu, import và lưu tiến độ có thể giảm công sức ban đầu nếu phù hợp tác vụ.
Reminder/notification cần đúng nhu cầu và lựa chọn đã cho phép; không tự thêm chiến dịch gửi tin.
Thay đổi UI theo bằng chứng qua `/ui-design` hoặc `/ux-flow`, không tối ưu funnel bằng che lựa chọn.

## 3. Tracking plan

Tìm lớp wrapper, schema sự kiện, quy ước identity/group và consent trước khi thêm callsite.
Mỗi event cần một câu hỏi sử dụng nó; không ghi toàn bộ thao tác hoặc payload cho việc chưa xác định.

| Event | Phát lúc nào | Nguồn sự thật | ID/dedup | Thuộc tính tối thiểu | Metric |
|---|---|---|---|---|---|
| Theo naming dự án | Điều kiện chính xác | UI/server/job | Hành động nào là một occurrence | Enum/bucket/ID được phép | Tử số/bước/guardrail |

Outcome quan trọng phát sau khi trạng thái nghiệp vụ được xác nhận; intent ở handler phù hợp.
Nếu công việc async, accepted/queued và completed là hai kết quả khác nhau.
Identity ổn định qua đăng nhập và account switch cần có quy tắc join, không tự gộp tất cả anonymous ID.
ID có thể là dữ liệu cá nhân; giảm định danh không tự làm dữ liệu vô danh.
Không gửi free text, email, nội dung tài liệu hoặc thông tin không cần cho câu hỏi vào analytics.

Ghi retry, idempotency và dedup ở lớp nào. Giao thức at-least-once có thể cần event ID và xử lý trùng
ở phía nhận; “gọi wrapper một lần” không chứng minh pipeline exactly-once.
Khi có flag, kiểm SDK tự log exposure và điểm evaluate. Tránh log cùng exposure hai lần.
Chưa có hệ đo thì giao hợp đồng và thiết kế tích hợp; không tự khởi tạo tài khoản/SDK/provider.

## 4. Kiểm instrumentation

Kiểm code nơi phát và đầu nhận có sẵn trong môi trường được phép; lỗi đo không được phá tác vụ chính.
Không thêm dữ liệu thật vào fixture. Dùng dữ liệu giả có nhãn để phát hiện hỏng hợp đồng.

| Tình huống | Điều cần đối chiếu |
|---|---|
| Thành công | Outcome sau commit/xác nhận, đúng identity và payload |
| Lỗi/hủy | Không phát success; mã lỗi có nhóm nghĩa, không lộ nội dung nhạy cảm |
| Double click/retry | Một hay nhiều hành động nghiệp vụ; dedup có giữ đúng ý nghĩa |
| Back/refresh/remount | Không tăng event chỉ vì render lại; exposure theo hợp đồng |
| Consent/quyền/flag | Chỉ thu trong phạm vi cho phép và cùng cách hiểu giữa variants |
| Offline/delayed | Thứ tự occurrence và received time, retries, timeout, mất/trùng |

Lưu payload rút gọn an toàn, lệnh/test, môi trường và exit code; không lưu token hay dữ liệu người dùng.
Không có quyền xem đầu nhận thì chỉ khẳng định wrapper/unit test đã kiểm, phần nhận dữ liệu **Not tested**.
Nếu event được dùng làm điều kiện phân tích A/B, kiểm cả assignment và trigger theo
[ux-experiment-workflow.md](ux-experiment-workflow.md).

## 5. Phân tích sau launch

Trước khi đọc tỷ lệ, kiểm gap theo ngày, duplicate, identity join, rollout, cohort tuổi và window.
Đối chiếu denominator đủ điều kiện và thời gian quan sát tương đương; đừng so tuần rollout 10% với target toàn bộ.
Cohort vừa vào chưa có đủ thời gian retention không phải cohort thất bại.
Query cần ghi filter, timezone, cửa sổ chuyển đổi, cách loại bot/test traffic đã định và phiên bản schema.
Không tùy ý bỏ segment xấu sau khi thấy kết quả mà không ghi thay đổi phương pháp.

| Metric | Baseline/target có nguồn | Actual + tử/mẫu | Window | Chất lượng dữ liệu | Hành động |
|---|---|---|---|---|---|
| Điền số thật hoặc chưa có | Ghi ngày đặt mục tiêu | Không chỉ một tỷ lệ | Cùng định nghĩa | Gap/trễ/caveat | Giữ, sửa, học thêm |

So trước/sau phải nêu seasonality, chiến dịch, giá, thay đổi cohort và incident có thể ảnh hưởng.
Liên hệ chưa thành tác động nhân quả; một holdout cũng cần kiểm thiết kế và nhóm so sánh có hợp lệ không.
Chẩn đoán điểm rơi bằng dữ liệu rồi dùng [nghiên cứu](user-research-workflow.md) để tìm lý do khi cần.
Giao query/tracking plan, kết quả kiểm, giới hạn và đề xuất theo mục tiêu; không tự remove feature/rollout.
Dashboard dùng [data-visualization-workflow.md](data-visualization-workflow.md) để giữ số nhất quán.

## Nguồn

- [Instrument feature](https://github.com/Trystan-SA/product-engineer-skills/blob/5e0534c97f29b82a5e2077000eb1cb8732f03296/skills/instrument-feature/SKILL.md), MIT; đọc 2026-12-08: wrapper, tracking plan, event theo outcome và kiểm trùng.
- [Adoption plan](https://github.com/Trystan-SA/product-engineer-skills/blob/5e0534c97f29b82a5e2077000eb1cb8732f03296/skills/adoption-plan/SKILL.md), MIT; đọc 2026-12-08: eligible users, value moment, điểm vào và nhịp dùng.
- [Launch review](https://github.com/Trystan-SA/product-engineer-skills/blob/5e0534c97f29b82a5e2077000eb1cb8732f03296/skills/launch-review/SKILL.md), MIT; đọc 2026-12-08: chất lượng dữ liệu trước kết luận và mục tiêu có lịch sử.
