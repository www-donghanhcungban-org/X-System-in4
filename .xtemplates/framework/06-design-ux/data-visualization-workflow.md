---
title: Thiết kế và kiểm biểu đồ theo câu hỏi dữ liệu
kind: method
updated: 2026-12-08
---

# Thiết kế và kiểm biểu đồ theo câu hỏi dữ liệu

Phương pháp của `/ui-data-viz`. [data-visualization.md](data-visualization.md) giữ yêu cầu model, fixture,
đơn vị, màu và alternative; tài liệu này giữ cách chọn biểu diễn và kiểm theo ngữ nghĩa dữ liệu.
Sơ đồ node/edge/trạng thái thuộc [diagram-design-workflow.md](diagram-design-workflow.md).

## Mục lục

- [1. Câu hỏi và hợp đồng dữ liệu](#1-câu-hỏi-và-hợp-đồng-dữ-liệu)
- [2. Model chung](#2-model-chung)
- [3. Encoding và scale](#3-encoding-và-scale)
- [4. Tương tác và khả năng đọc](#4-tương-tác-và-khả-năng-đọc)
- [5. Kiểm đối nghịch và bàn giao](#5-kiểm-đối-nghịch-và-bàn-giao)
- [Nguồn](#nguồn)

## 1. Câu hỏi và hợp đồng dữ liệu

Người đọc cần ra quyết định gì: so thứ hạng, xu hướng, phân bố, quan hệ, thành phần hay ngoại lệ?
Từ đó chọn mức tổng hợp và phạm vi; không chọn thư viện/chart đẹp trước khi biết câu hỏi.
Một bảng hoặc vài số có thể đáp ứng đủ. Chỉ thêm tương tác khi nó giúp trả lời câu hỏi thực.

| Trường | Điều cần ghi |
|---|---|
| Source | Query/export/API, timestamp, quyền và độ trễ |
| Grain | Một dòng là người, event, đơn hàng, ngày hay tổng nhóm |
| Unit | Tiền/đo/thời gian, scale và locale hiển thị |
| Missing | Không đo, không áp dụng, bị ẩn, chưa về hay giá trị 0 thật |
| Aggregate | Sum/mean/median/rate, numerator/denominator và weighting |
| Time | Timezone, khoảng đóng/mở, calendar và kỳ chưa đầy |
| Compare | Kỳ/nhóm đối chiếu có cùng định nghĩa không |

Giữ bất định của nguồn: estimate chưa thành actual, forecast chưa thành observation.
Không nối missing bằng 0 hoặc carry-forward trừ khi đó là quy tắc có ý nghĩa và được ghi rõ.
Với dữ liệu cá nhân/quyền, cách hiển thị nhóm nhỏ và export theo chính sách sẵn có; không tự mở rộng quyền.

## 2. Model chung

Tách pure model từ raw input thành giá trị vẽ, KPI, tooltip, bảng và mô tả, dùng chung công thức.
Model giữ số gốc và metadata; formatter mới áp locale/làm tròn. Không tính lại tổng trong component.
Khi tỷ lệ nhóm cần weighted average, không trung bình các phần trăm nếu denominator khác nhau.
Zero denominator có trạng thái riêng; không biến `NaN` hoặc vô cực thành “0%”.

Ví dụ fixture minh họa: nhóm A có 1 thành công/2, nhóm B có 9/90; tỷ lệ tổng là 10/92,
không phải trung bình của 50% và 10%. Fixture này chỉ kiểm phép tính, không mô tả sản phẩm.
Tiền giữ biểu diễn chính xác theo [units-time-and-money.md](../18-cross-cutting/units-time-and-money.md).
Tổng phần trăm có thể lệch do làm tròn; quy tắc chỉnh phần dư phải nêu và không làm sai số gốc.

Nếu chart downsample/bin/aggregate để vừa màn hình, bảng/tooltip giải thích cấp tổng hợp đang thấy.
Một mẫu đại diện để render nhanh không được thay số tổng của KPI bằng số trên mẫu đó.
Giữ nguồn và công thức có thể tái tính; chỉ chèn fixture demo có nhãn khi dữ liệu thật chưa được cấp.

## 3. Encoding và scale

| Câu hỏi | Hướng biểu diễn | Kiểm ngữ nghĩa |
|---|---|---|
| So giá trị theo nhóm | Bar/dot, bảng | Baseline, sort, tên nhóm và đơn vị |
| Thay đổi theo thời gian | Line/dot, interval đúng | Timezone, khoảng trống, kỳ chưa đầy |
| Phân bố | Histogram/box/density phù hợp | Bin/assumptions, sample size và outlier |
| Quan hệ | Scatter, facet | Đơn vị, biến gây nhiễu; correlation không thành causation |
| Thành phần của tổng | Stacked/part-to-whole có lý do | Cùng denominator, phần thiếu, tổng và so sánh khó |
| Chênh lệch/tích lũy | Slope/diverging/waterfall | Mốc, dấu, tổng trung gian và reconciliation |

Thanh/cột bắt đầu từ 0 vì chiều dài biểu diễn độ lớn; dữ liệu âm cần baseline 0 nằm giữa domain phù hợp.
Đường/điểm có thể dùng domain hẹp theo câu hỏi nhưng nhãn và ngữ cảnh phải rõ, không phóng đại kín đáo.
Không dùng config `min=0` mù quáng làm biến mất giá trị âm.
Log scale không chứa/cắt qua 0; xác định transform hợp dữ liệu và nói rõ nếu dùng thang phi tuyến.
Phân biệt number/time/category trước khi để thư viện tự suy loại; chuỗi ngày không tự bảo đảm time scale đúng.

Sort/category/color ổn định qua filter và cập nhật giúp giữ khả năng so sánh.
Facet cần scale chung nếu mục tiêu so độ lớn trực tiếp; scale riêng phải có dấu hiệu rõ.
Dual-axis, 3D và diện tích hình trang trí chỉ dùng khi có lập luận dữ liệu đủ mạnh và không tạo sai cảm nhận.
Nếu bubble encoding theo area, không áp giá trị trực tiếp vào radius rồi vô tình bình phương khác biệt.
Reference line/target/band cần nhãn nguồn/ý nghĩa; một đường trang trí không thành benchmark.

## 4. Tương tác và khả năng đọc

Chọn chart library đang có và kiểm version/API. Không nhập package/đồ họa upstream mặc định.
Tooltip cung cấp ngữ cảnh mà vẫn có cách đọc thông tin cần thiết bằng keyboard/touch/bảng.
Filter, brush và zoom giữ kết quả/selection có nghĩa; có đường reset nếu người dùng có thể bị lạc.
Không bắt hover để biết đơn vị, kỳ so sánh hoặc điều kiện ảnh hưởng cách hiểu.

Text/KPI dùng chữ thật. Caption nêu điều đáng đọc và caveat từ model, không thêm kết luận vượt dữ liệu.
Màu đi cùng nhãn/shape/dash khi cần phân biệt; contrast theo module gốc ở theme/state thực.
SVG accessibility label mặc định kiểu “dot” không đủ giải thích câu hỏi hay toàn bộ số liệu.
Decorative marks có thể ẩn khỏi accessibility tree; thông tin chính phải còn trong mô tả/bảng có nghĩa.
Không gắn hàng nghìn tab stop vào điểm dữ liệu chỉ để coi là hỗ trợ keyboard.

Responsive điều chỉnh tick, layout legend và mật độ, giữ đơn vị và câu hỏi chính.
Dữ liệu quá dày cần aggregate hoặc bảng/zoom có mục đích, không tự xóa điểm khó xếp.
Kiểm loading, empty, error, stale, permission và kỳ chưa chín như các trạng thái khác nhau.
Export thể hiện filter/period/source đang áp dụng; không xuất hình giống dashboard nhưng khác số.

## 5. Kiểm đối nghịch và bàn giao

Test pure model trên fixture có thể làm sai một cách khó thấy; chọn theo rủi ro chart thực tế.

| Fixture | Lỗi cần bắt |
|---|---|
| Denominator 0, nhóm khác trọng số | NaN và trung bình tỷ lệ sai |
| Missing xen giữa zero thật | Đường/tổng bị bịa liên tục |
| Số âm, outlier, category trùng | Domain cắt mất hoặc group sai |
| Boundary ngày/timezone | Một giao dịch vào sai kỳ |
| Waterfall tổng lệch | Tích lũy trông hợp lý nhưng không khớp cuối kỳ |
| KPI/tooltip/table cùng filter | Tính hai lần hoặc dùng nguồn cũ khác nhau |

Với lỗi quan trọng, chứng minh fixture bắt được lỗi hoặc kết quả độc lập; không chỉ snapshot implementation.
Render kiểm clipping, text, tick/legend, input và reduced motion nếu có.
Không có browser thì số/model có thể **Pass**, render/interaction vẫn **Not tested**.
Giao model/source, chart, alternative, quyết định scale/encoding và các kiểm/giới hạn dữ liệu.
Không đoán tác động kinh doanh từ việc chart nhìn rõ hơn; outcome cần phép đo phù hợp.

## Nguồn

- [Data visualization](data-visualization.md): nhà yêu cầu hiện có, model chung và fixture đối nghịch từ nghiên cứu Anatomy/diagram-design.
- [Observable Plot — scales](https://observablehq.github.io/plot/features/scales), đọc 2026-12-08: type/domain/unknown/transform cần phù hợp dữ liệu; không phụ thuộc bắt buộc vào Plot.
- [Observable Plot — accessibility](https://observablehq.github.io/plot/features/accessibility), đọc 2026-12-08: tên/mô tả SVG và mark không tự thay nội dung giải thích.
