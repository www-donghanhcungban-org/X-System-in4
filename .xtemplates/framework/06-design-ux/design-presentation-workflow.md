---
title: Trình bày phương án thiết kế và sản phẩm bằng bằng chứng
kind: method
updated: 2026-12-08
---

# Trình bày phương án thiết kế và sản phẩm bằng bằng chứng

> Phương pháp cho `/design-presentation`: deck, case study hoặc board trình bày phương án/sản phẩm,
> từ câu chuyện tới file dùng được trong môi trường đích. Dùng công cụ trình bày/thiết kế hiện có;
> giữ scope, mốc duyệt và cổng của dự án, không ép HTML-first hoặc thêm lượt xin phép.

**Mục lục:** [Đầu ra](#1-người-đọc-và-hợp-đồng-đầu-ra) · [Câu chuyện](#2-câu-chuyện-và-nguồn-chứng-minh) ·
[Mẫu đại diện](#3-hệ-bố-cục-và-mẫu-đại-diện) · [Sản xuất](#4-sản-xuất-theo-format-đích) ·
[Kiểm](#5-kiểm-nội-dung-tiếp-cận-và-export) · [Bàn giao](#6-bàn-giao) ·
[Nguồn](#7-nguồn-chọn-lọc).

## 1. Người đọc và hợp đồng đầu ra

Đọc brief, tài liệu nguồn, trạng thái sản phẩm và template đang dùng. Xác định ai xem, cần hiểu/ra
quyết định gì, trình chiếu hay tự đọc, thời lượng, ngôn ngữ và nơi dùng. Case study cần phân biệt việc
đã làm, phương án đề xuất và kết quả đo; không biến mockup thành bằng chứng triển khai.

Chọn deliverable theo nhu cầu đã giao: board, deck, document hay case study web; ghi aspect ratio,
format, font, offline, notes, editability và môi trường mở. Tự chọn chi tiết đã đủ căn cứ, không dừng
để hỏi format khi nhiệm vụ hoặc bối cảnh đã chỉ rõ. Thiếu công cụ thì giao phần làm được và nêu hạn chế.

| Nhu cầu | Lựa chọn và điều cần kiểm |
|---|---|
| Cộng tác sửa chữ/shape/chart | Format native hỗ trợ chỉnh sửa; không gọi ảnh toàn slide là editable |
| Bản đọc/chia sẻ cố định | PDF hoặc format phù hợp; kiểm số trang, text/search, link và accessibility |
| Demo/điều hướng/animation trong browser | HTML theo runtime dự án; có bản tĩnh khi cần gửi hoặc offline |
| So sánh phương án cùng tiêu chí | Board hoặc slide đồng dạng để so, kèm ngữ cảnh dùng thực |

Không lấy hạn chế của một converter HTML→PPTX làm chuẩn cho mọi backend. Nếu cần chuyển đổi,
đọc khả năng thật của công cụ/phiên bản đang có trước khi xây layout phức tạp.

## 2. Câu chuyện và nguồn chứng minh

Lập outline trước hình thức. Một cấu trúc có thể dùng: mục tiêu → hiện trạng/vấn đề → bằng chứng →
phương án → trade-off → khuyến nghị → bước kế tiếp. Rút phần không phục vụ mục tiêu; không dùng
cấu trúc này bắt buộc cho mọi deck. Tiêu đề từng slide nên nêu thông điệp hoặc câu hỏi có ích.

| Slide/section | Điều cần ghi trong outline |
|---|---|
| Mục đích | Người đọc cần biết/so sánh/quyết định gì sau phần này |
| Claim | Một luận điểm chính, với trạng thái observed/measured/proposed nếu liên quan |
| Evidence | Dữ liệu, screenshot, flow, quote hoặc prototype; nguồn và ngày/phiên bản |
| Visual | Chart/diagram/mockup/table phù hợp loại thông tin |
| Liên kết | Phần trước dẫn đến kết luận này thế nào; bước tiếp theo có căn cứ gì |

Giữ con số, đơn vị, mẫu đo, mốc thời gian và nguồn. Screenshot phải là phiên bản thật đã nêu; concept
được gắn nhãn. Chưa đo conversion/usability thì trình bày giả thuyết và cách kiểm, không tạo kết quả.
Trích dẫn người dùng giữ nghĩa/ngữ cảnh; không tạo testimonial để lấp layout. Dùng data visualization
và diagram chính xác cho dữ liệu/quan hệ, không sinh ảnh giả chart hoặc chữ trong bảng.

Trình bày concept bằng brief → ý tưởng → ứng dụng → điểm mạnh/yếu theo cùng tiêu chí. So concept
ở cùng mức hoàn thiện, cỡ và ngữ cảnh; khuyến nghị rõ lý do thay vì cho người đọc tự đoán lựa chọn.
Phần chi tiết không phục vụ trình chiếu chuyển phụ lục/notes khi format và nhiệm vụ cho phép.

## 3. Hệ bố cục và mẫu đại diện

Dùng template/brand hiện có; định nghĩa type hierarchy, grid, spacing, màu vai trò, caption/source,
đánh số và cách đặt visual. Các layout giải quyết loại nội dung: mở đầu, so sánh, dữ liệu, quy trình,
concept, kết luận. Thay đổi nhịp theo nội dung mà vẫn giữ các điểm neo thị giác nhất quán.

Dựng mẫu đại diện trước khi nhân rộng: một trang thông điệp chính và một trang khó về mật độ,
ngôn ngữ hoặc chart. Thử luôn export vào format đích để lộ lỗi font, text box và editability sớm.
Số mẫu theo rủi ro; không ép ba directions hoặc chờ thêm phê duyệt nếu quyền đã có.

Chọn cỡ chữ theo viewport/khoảng cách đọc thực và nguồn hướng dẫn của dự án. Kiểm title dài, chữ có
dấu, số nhiều chữ số, legend và caption ở kích thước trình chiếu; không giảm toàn bộ chữ để nhét thêm.
Nếu quá tải, phân tầng nội dung hoặc chia trang; giữ dữ kiện cần kết luận trong phần người đọc tiếp cận được.
Crop ảnh phải giữ chủ thể cần chứng minh. Không làm mọi item bằng nhau khi vai trò trong câu chuyện khác nhau.

## 4. Sản xuất theo format đích

Với format chỉnh sửa, dùng text/shape/chart native khi có hỗ trợ; grouping và layer giúp người tiếp
tục sửa dễ hiểu. Nội dung nào phải raster hóa thì ghi rõ. Không gọi một PPTX có ảnh nền và vài ô chữ
là chỉnh sửa toàn bộ; bản concept hình ảnh vẫn là asset raster dù đặt trong file native.

Với HTML, tách nội dung/style theo quy mô và pipeline hiện có. Kiểm load font/asset bằng trạng thái
thực trước capture/export, không chỉ sleep cố định. Chọn trạng thái tĩnh có nghĩa cho bản PDF;
nội dung reveal/hover và animation cần hiện đủ khi in. Kiểm print CSS, page break, overflow và phần
ẩn trong component/iframe; navigation hoạt động không chứng minh tất cả slide đã được export.

Với chuyển đổi, làm bảng mất mát cho text, shape, chart, image, font, effects, links và notes liên quan.
Kiểm font đích và phép đo layout; fallback có thể đổi line wrap/chiều cao text box. Sửa ở nguồn có
thẩm quyền rồi sinh lại, tránh vá bản xuất khiến nguồn và deliverable lệch nhau.
Không sao chép script chuyển đổi, lệnh global install hoặc giới hạn CSS của upstream thành workflow mặc định.

## 5. Kiểm nội dung, tiếp cận và export

Kiểm file thực, không chỉ thumbnail. Nếu renderer hiển thị bất thường, thử file cùng loại đã biết
đúng để phân biệt lỗi môi trường với lỗi artifact. Ghi ứng dụng/renderer và giới hạn đã gặp; không
khẳng định tương thích PowerPoint/Keynote/WPS khi chỉ mở được bằng một renderer khác.

| Mặt kiểm | Bằng chứng cần xem |
|---|---|
| Nội dung | Slide count/order; title, số liệu, đơn vị, nguồn và phần bị bỏ so với outline |
| Thị giác | Mỗi trang bản xuất; clipping, overlap, font, crop, contrast và nhịp toàn deck |
| Chỉnh sửa | Các text/shape/chart đã hứa sửa được; font và liên kết dữ liệu nếu áp dụng |
| Tương tác | Next/back, keyboard/focus, link, notes/media khi có; bản tĩnh vẫn đủ nghĩa |
| Tiếp cận | Title riêng, reading order, alt text, màu không là kênh duy nhất, cấu trúc nội dung |

Dùng tiêu chuẩn ở [accessibility.md](accessibility.md). Với native slide, kiểm reading order và
Accessibility Checker của công cụ khi có; thứ tự layer nhìn thấy có thể khác thứ tự đọc. PDF có
text chọn được chưa chứng minh có tag/reading order đúng; báo riêng khả năng đã kiểm.
Với bản web hoặc board tương tác, dùng `/ui-verify`; chart theo
[data-visualization.md](data-visualization.md), diagram theo [diagram-design-workflow.md](diagram-design-workflow.md).
Sửa nguyên nhân dùng chung rồi export/kiểm lại vùng ảnh hưởng; không thêm reviewer hoặc gate riêng.

## 6. Bàn giao

Giao file nguồn, deliverable theo format đã chốt, preview cần thiết và ghi chú sửa/xuất bằng pipeline
hiện có. Tóm tắt thông điệp, khuyến nghị và nguồn bằng chứng; file phải đủ nội dung để dùng độc lập.
Ghi phần editable/rasterized, app/renderer đã thử, font phụ thuộc và điểm còn mở thực sự liên quan.
Báo **Pass / Fail / Not tested / N/A**, lệnh/exit code khi có. Chưa mở file đích thì kiểm export là
**Not tested**; không thay bằng nhận xét từ HTML hay thumbnail. Không tự gửi/publish cho bên khác.

## 7. Nguồn chọn lọc

Xác minh 2026-12-08; nội dung diễn giải, không nhập template, assets, converter hoặc scripts.

- alchaincyf (花叔·花生), `huashu-design`, MIT © 2026; [commit 40db3790f842e0cba5898127e7f5b18c558b31aa](https://github.com/alchaincyf/huashu-design/tree/40db3790f842e0cba5898127e7f5b18c558b31aa).
  Đọc `SKILL.md`, `references/slide-decks.md`, `references/editable-pptx.md`, `references/verification.md`,
  `LICENSE`. Nhận format sớm, mẫu đại diện, so font/export và đối chứng renderer; bỏ HTML-first,
  ba phương án/cổng hỏi bắt buộc, script phụ thuộc và lời hứa độ trung thực tuyệt đối.
- `logo-design-skill`, MIT nguồn; [commit 9e92d677c1c4b971c13f492d62d81a3de7d27442](https://github.com/kaankiziltug/logo-design-skill/tree/9e92d677c1c4b971c13f492d62d81a3de7d27442):
  `skills/logo-design/references/presentation-delivery.md`; nhận cách gắn concept với brief và so cùng ngữ cảnh,
  không nhập quota, mockup/logo thư viện hoặc checkpoint mới.
- [Microsoft — Make your PowerPoint presentations accessible](https://support.microsoft.com/en-us/accessibility/powerpoint/make-your-powerpoint-presentations-accessible-to-people-with-disabilities):
  title, alt text, reading order và kiểm khả năng tiếp cận theo công cụ đích.
