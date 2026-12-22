---
title: Thiết kế và đọc thử nghiệm UX
kind: method
updated: 2026-12-08
---

# Thiết kế và đọc thử nghiệm UX

Phương pháp của `/ux-experiment`, dùng khi quyết định có bất định và có cách thử phù hợp.
Không trì hoãn sửa lỗi đã rõ để lấy A/B; không gán bằng chứng nhân quả cho so sánh trước/sau đơn thuần.
Nội dung ở đây hỗ trợ thiết kế/phân tích, không tự bật thử nghiệm trên traffic thật.

## Mục lục

- [1. Thiết kế trước dữ liệu](#1-thiết-kế-trước-dữ-liệu)
- [2. Quần thể và đơn vị](#2-quần-thể-và-đơn-vị)
- [3. Cỡ mẫu và thời gian](#3-cỡ-mẫu-và-thời-gian)
- [4. Thực thi và tính hợp lệ](#4-thực-thi-và-tính-hợp-lệ)
- [5. Readout và quyết định](#5-readout-và-quyết-định)
- [Nguồn](#nguồn)

## 1. Thiết kế trước dữ liệu

Ghi quyết định có thể đổi và giả thuyết từ một nguồn cụ thể: nghiên cứu, lỗi luồng, dữ liệu hoặc nhu cầu.
Khi thay cả gói thiết kế, kết luận về gói đó; không suy chi tiết màu/nút riêng là nguyên nhân.

| Trường spec | Nội dung |
|---|---|
| Hypothesis | Thay đổi, đối tượng, cơ chế dự kiến và kết quả |
| Primary metric | Công thức, nguồn, unit, window và hướng tốt hơn |
| Guardrail | Tổn hại nào không chấp nhận, ngưỡng có lý do |
| MDE | Mức hiệu quả cần đo đủ nhạy để quyết định; tuyệt đối/tương đối |
| Randomization | Đơn vị, tỷ lệ gán, eligibility, enrollment và ổn định qua lần dùng |
| Analysis | Quần thể, estimator, uncertainty, segments và nhiều phép thử |
| Stop/decision | Quy tắc dừng, thời gian kết quả chín, cách xử lý lỗi dữ liệu/an toàn |

Metric định nghĩa tại [product-measurement-workflow.md](product-measurement-workflow.md).
Primary outcome bám giá trị cần quyết định; một click có thể tăng trong khi tác vụ hoàn tất giảm.
Phân biệt MDE dùng thiết kế cỡ mẫu với ngưỡng lợi ích kinh doanh hoặc biên tương đương nếu dự án dùng chúng.
Không đổi primary metric hoặc ngưỡng sau khi thấy kết quả mà vẫn gọi đó là kế hoạch từ trước.

## 2. Quần thể và đơn vị

Chọn đơn vị gán phản ánh ai có thể ảnh hưởng nhau. Dùng chung workspace có thể cần gán theo account;
đếm từng event là quan sát độc lập sẽ làm độ chắc chắn bị phóng đại nếu chúng thuộc cùng một người/cụm.
Ghi rõ assignment unit, observation unit, aggregation và estimator.
Ratio metric cần xem quan hệ tử/mẫu và biến thiên ở đơn vị gán, không chỉ tỷ lệ tổng từ dashboard.

Eligibility dựa trên điều kiện đã định. Ghi thời điểm enrollment, exposure và bắt đầu tính kết quả.
Nếu phân tích người thật sự tới bề mặt đổi, trigger phải có nghĩa tương đương ở cả hai nhánh,
không phụ thuộc việc treatment đã làm họ click hoặc chuyển đổi. Khi cần, có counterfactual logging
ở control. Lưu assignment population để tìm chỗ rơi mẫu trước/sau trigger.

Không lọc chỉ người hoàn thành, bỏ phiên lỗi của treatment hoặc lấy người đã thấy một control chỉ có ở B.
Các cách lọc đó có thể thay đổi nhóm so sánh và phá giá trị randomization.
Nêu interference/carryover nếu người có nhiều thiết bị, account, giai đoạn crossover hoặc trải nghiệm trước đó.
Không tự coi user ID là ổn định xuyên mọi môi trường; kiểm contract của hệ thống đang dùng.

## 3. Cỡ mẫu và thời gian

Ưu tiên công cụ/phương pháp được dự án dùng và kiểm version, assumptions, metric type.
Không nhập calculator ngoài chỉ vì một skill có script sẵn; phép tính cần kiểm được bằng đầu vào/lệnh.

| Đầu vào | Kiểm nhầm lẫn thường gặp |
|---|---|
| Baseline hoặc variance | Cùng unit/population/window với thử nghiệm sắp chạy |
| Effect | Phân biệt điểm phần trăm và phần trăm tương đối |
| Alpha/power | Nêu phương pháp, số phía và giả định; không mặc định thành sự thật sản phẩm |
| Allocation | Cỡ mẫu mỗi nhánh theo tỷ lệ thực, số variants và so sánh |
| Traffic | Đơn vị đủ điều kiện mới mỗi ngày, không phải tổng pageview |
| Delay/seasonality | Kết quả chín sau bao lâu, chu kỳ nào cần quan sát |

Ví dụ minh họa: từ 10% lên 11% là +1 điểm phần trăm, +10% tương đối; đây không phải kết quả sản phẩm.
Thiếu baseline/traffic thì dùng kịch bản có nhãn hoặc chỉ giao spec, không đưa một con số n chính xác giả.
Cluster, ratio, repeated measures, multiple comparisons hoặc sequential có thể cần phương pháp riêng.
Không dùng một công thức nhị thức đơn giản cho tất cả các trường hợp.

Chọn fixed-horizon hoặc sequential trước khi chạy, đúng quy tắc công cụ.
Xem kết quả nhiều lần không tự cho phép dừng khi p-value thuận lợi; kéo dài sau kết quả xấu cũng đổi thiết kế.
Lỗi dữ liệu/tổn hại có thể cần dừng theo quy trình an toàn hiện có, ghi khác với dừng vì đạt ý muốn.
Không đặt một số tuần tối đa chung cho mọi sản phẩm; đánh giá traffic, chu kỳ và chi phí quyết định.

## 4. Thực thi và tính hợp lệ

Nếu phạm vi có code, dùng flag/assignment hiện có, xử lý failover và ổn định trải nghiệm giữa lần dùng.
Forced variant kiểm cả UI, quyền, loading/error, outcome và exposure; không chỉ nhìn hai ảnh hero.
Đưa logic variant về ranh giới có thể gỡ. Giữ control còn dùng được và rollout theo quyền đã giao.
Chưa có service/runtime thì bàn giao spec/code kiểm được và ghi live execution **Not tested**.

Trước readout, xem allocation dự kiến so với số đơn vị quan sát bằng SRM test thích hợp, cùng duplicate,
join identity, missing logs, exposure, window và thay đổi cấu hình giữa chừng.
SRM là tín hiệu điều tra, không chỉ là nhìn tỷ lệ có gần 50/50. Theo dấu assignment → execution →
log processing → analysis; nếu chỉ triggered population lệch, kiểm lại điều kiện trigger và logging.
Không xóa mẫu hoặc cân lại tỷ lệ để che SRM. Ngưỡng cảnh báo lấy từ phương pháp đã chọn, không chép cứng.
Nếu chưa giải thích được vấn đề dữ liệu ảnh hưởng tính hợp lệ, không tuyên bố variant thắng.

Lưu nguồn export/query, ngày lấy, spec version và kiểm đã chạy. Dữ liệu giả chỉ dùng thử phép tính.
Đọc kiểm hợp lệ và outcome trễ trước effect size để tránh kết luận từ một đoạn dữ liệu thuận mắt.

## 5. Readout và quyết định

Tính effect tuyệt đối/tương đối, khoảng bất định và kiểm phù hợp với estimator; công bố assumptions.
Nếu baseline bằng 0, relative lift có thể không xác định: báo absolute effect thay vì “tăng vô hạn”.
Không significant không chứng minh tương đương; equivalence/non-inferiority cần thiết kế và biên đã định.
Guardrail không significant nhưng khoảng bất định còn chứa tổn hại lớn cũng chưa đủ chứng minh an toàn.
Segment post hoc, nhiều phép thử và novelty được ghi là giới hạn hoặc giả thuyết tiếp theo.

| Kết quả | Cách viết quyết định |
|---|---|
| Dữ liệu không hợp lệ | Chưa kết luận tác động; nêu nguyên nhân/việc cần kiểm |
| Hiệu quả rõ và guardrail trong giới hạn | Đề xuất rollout theo rule đã định, nêu chi phí và phạm vi |
| Khoảng bất định còn rộng | Chưa đủ phân biệt kết quả có ý nghĩa; không gọi “flat” |
| Hiệu quả nhỏ hoặc tradeoff | Đánh giá lợi ích thực tế, chi phí và điều kiện ra quyết định |
| Có hại | Đề xuất giữ control/rollback theo quy trình và nêu bằng chứng |

Readout mở bằng quyết định, độ tin cậy và hạn chế dữ liệu; sau đó bảng metric và cách tái tính.
Spec tái dựng sau dữ liệu phải mang nhãn post hoc. Dọn flag/code là task theo quy trình, không hành động ngầm.

## Nguồn

- [A/B test design](https://github.com/Trystan-SA/product-engineer-skills/blob/5e0534c97f29b82a5e2077000eb1cb8732f03296/skills/ab-test-design/SKILL.md) và [experiment readout](https://github.com/Trystan-SA/product-engineer-skills/blob/5e0534c97f29b82a5e2077000eb1cb8732f03296/skills/experiment-readout/SKILL.md), MIT; đọc 2026-12-08. Không nhập script hoặc quy tắc thời gian cứng.
- [Microsoft Research — Diagnosing Sample Ratio Mismatch](https://www.microsoft.com/en-us/research/articles/diagnosing-sample-ratio-mismatch-in-a-b-testing/), đọc 2026-12-08: SRM, các tầng gây mất mẫu và trigger/counterfactual logging. Hướng dẫn này không áp một p-value phổ quát.
