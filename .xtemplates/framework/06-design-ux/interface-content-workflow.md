---
title: Nội dung giao diện, microcopy và bản địa hóa
kind: method
updated: 2026-12-08
---

# Nội dung giao diện, microcopy và bản địa hóa

Phương pháp của `/ui-content`: câu chữ có nhiệm vụ trong một trạng thái sản phẩm cụ thể.
[content-and-microcopy.md](content-and-microcopy.md) giữ yêu cầu tiếng Việt, i18n và anti-dark-pattern.
Tài liệu này hướng dẫn chọn, sửa, triển khai và kiểm chuỗi trong ngữ cảnh.

## Mục lục

- [1. Inventory và sự thật sản phẩm](#1-inventory-và-sự-thật-sản-phẩm)
- [2. Cấu trúc nội dung](#2-cấu-trúc-nội-dung)
- [3. Trạng thái và hồi phục](#3-trạng-thái-và-hồi-phục)
- [4. Ngôn ngữ và localization](#4-ngôn-ngữ-và-localization)
- [5. Thực thi và kiểm](#5-thực-thi-và-kiểm)
- [Nguồn](#nguồn)

## 1. Inventory và sự thật sản phẩm

Đọc brief, GLOSSARY, route/component, string catalog, contract/API và nội dung hỗ trợ liên quan.
Ghi người đọc, tác vụ, kiến thức ban đầu, giọng, locale và phần được phép đổi.
Không viết lại toàn app khi nhiệm vụ chỉ sửa thông báo lỗi; giữ thuật ngữ có giá trị nhận biết.

| Key/vị trí | Trạng thái | Chuỗi hiện có | Người đọc cần biết | Đề xuất | Nguồn sự thật |
|---|---|---|---|---|---|
| Theo catalog đang có | Điều kiện code | Bản hiện tại | Để quyết định/hành động | Câu cụ thể | Handler/contract/tài liệu |

Kiểm các động từ hứa kết quả: lưu, gửi, hoàn thành, xóa, đồng bộ, đặt hàng.
Nếu hệ thống mới nhận request nhưng chưa xử lý xong, không viết “Đã hoàn tất”.
Nếu timeout làm trạng thái không chắc chắn, đừng khuyến khích gửi lặp trước khi có cách kiểm/dedup.
Số liệu, chứng thực, tên khách hàng và lời hứa về thời gian/giá cần có nguồn đã cung cấp.
Nguồn thiếu thì bỏ lời hứa chưa có căn cứ hoặc ghi điểm cần xác minh, không tự làm câu có vẻ cụ thể hơn.

## 2. Cấu trúc nội dung

Xếp thông tin theo quyết định tại thời điểm đó: mục tiêu → điều kiện/hệ quả cần biết → hành động.
Tiêu đề giúp nhận ra nơi đang ở; nhãn giúp dự đoán việc xảy ra; mô tả giải thích điểm chưa tự hiểu.
Mỗi câu giữ một nhiệm vụ chính; cắt phần lặp lại control bên cạnh khi không thêm nghĩa.

| Loại chuỗi | Kiểm chất lượng |
|---|---|
| Heading | Nêu nội dung/công việc, phân biệt được với màn gần giống |
| Button | Hành động và đối tượng đủ rõ; phù hợp state hiện tại |
| Link | Đích/ý nghĩa đủ nhận biết, không dùng một nhãn mơ hồ cho nhiều đích khác nhau |
| Helper text | Giải thích điều kiện thực, ở trước thời điểm người dùng cần nó |
| Tooltip | Thông tin bổ sung; không giấu điều kiện bắt buộc hoặc action duy nhất |
| Confirmation | Hệ quả thật, đối tượng, khả năng hồi phục và lựa chọn rõ |

Ví dụ minh họa: đổi “Tiếp tục” thành “Xem lại đơn” chỉ đúng khi bước kế thực sự là màn xem lại.
Không áp quy tắc mọi button phải dài hoặc luôn có động từ khi ngữ cảnh đã đủ rõ.
Giữ tên nhìn thấy trong accessible name theo yêu cầu tiếp cận; không dùng nhãn truy cập khác nghĩa.
Nội dung điều khoản/consent/giá cần chủ sở hữu domain xác thực khi chưa có nguồn; skill không tự tạo chính sách.

## 3. Trạng thái và hồi phục

Thiết kế câu chữ cùng [ui-states-and-feedback.md](ui-states-and-feedback.md), không thêm toast cho mọi thay đổi.

| Trạng thái | Nội dung nên trả lời |
|---|---|
| Chưa có dữ liệu | Khu vực này dùng làm gì, thao tác khởi đầu nào có thật |
| Không có kết quả | Bộ lọc/từ khóa nào có thể đổi, dữ liệu gốc có còn không |
| Thiếu quyền | Có thể làm gì, cách xin quyền nếu sản phẩm hỗ trợ |
| Lỗi nhập | Trường nào, quy tắc nào chưa đúng, sửa thế nào; dữ liệu giữ nguyên |
| Lỗi mạng/server | Kết quả đã biết tới đâu, có thử lại an toàn không, lúc nào cần cách khác |
| Xung đột | Phiên bản/dữ liệu nào thay đổi, lựa chọn hòa giải được hỗ trợ |
| Loading | Đang làm gì nếu hữu ích; tiến độ chỉ hiện khi đo được |
| Success | Kết quả đã xác nhận và hành động tiếp có giá trị |

Thông báo không đổ lỗi cho người dùng; kỹ thuật chi tiết nằm ở log/support code khi cần.
Không tiết lộ tài khoản tồn tại, dữ liệu riêng hoặc lý do quyền nhạy cảm nếu contract không cho phép.
Nếu có undo, nêu rõ phạm vi/thời gian thật; không dùng “có thể khôi phục” khi backend xóa vĩnh viễn.
Lựa chọn từ chối/hủy có ngôn ngữ dễ hiểu và công bằng; không dùng xấu hổ hoặc che chi phí để tăng chuyển đổi.

## 4. Ngôn ngữ và localization

Dùng glossary thống nhất đối tượng, trạng thái và hành động. Nêu các từ cần giữ nguyên như brand/code.
Tiếng Việt có dấu, NFC, chính tả, xưng hô và giọng nhất quán; tránh từ khoa trương không tăng thông tin.
Giọng trang trọng, thân thiện hoặc dí dỏm phụ thuộc sản phẩm; không áp một danh sách từ cấm toàn cầu.
Trong lỗi nhạy cảm, giảm cách nói đùa có thể làm người dùng hiểu sai mức nghiêm trọng.

Hệ i18n giữ câu theo đơn vị có nghĩa, không nối các mảnh với thứ tự chỉ đúng một ngôn ngữ.
Kiểm plural/select, placeholder, gender nếu áp dụng và chuỗi rỗng; không tự dịch tên key/identifier.
Số/ngày/tiền định dạng theo locale và [units-time-and-money.md](../18-cross-cutting/units-time-and-money.md).
Giữ giá trị machine-readable riêng; đổi format không đổi nghĩa timezone hoặc tiền tệ.

Pseudo-localization phát hiện độ dài/tràn, không chứng minh bản dịch tự nhiên.
RTL cần xét direction của đoạn và mixed-script value, layout logical và thứ tự icon có nghĩa.
Tên riêng, địa chỉ, mã đơn hoặc email có thể cần isolation; kiểm hệ i18n/renderer đang dùng.
Giữ escaping, tránh nhét HTML không tin cậy vào translation; markup được phép theo cơ chế dự án.

## 5. Thực thi và kiểm

Sửa đúng source catalog, locale files hoặc component; giữ key ổn định khi chỉ thay cách nói cùng nghĩa.
Thay nghĩa có thể cần key hoặc contract mới, migration theo quy ước dự án; không tái dùng key làm bản dịch cũ sai.
Thêm mô tả context cho translator khi hệ thống có chỗ chứa, không tạo kho thuật ngữ song song.

Kiểm lint/placeholder/plural hiện có; đọc chuỗi trong toàn tác vụ, cả trạng thái hiếm và kết quả lỗi.
Render với tên dài, số lớn, chuỗi dịch nở, text scaling, viewport nhỏ và mode cần hỗ trợ.
Truncation không được che hành động/hệ quả quan trọng; helper text cần xuất hiện đúng lúc và đúng quan hệ.
Đọc màn hình/keyboard chỉ báo đã kiểm khi chạy được, theo [accessibility-remediation-workflow.md](accessibility-remediation-workflow.md).

Giao bảng trước/sau theo key hoặc diff nguồn, lý do, glossary delta, source cho claim và kết quả kiểm.
Không có bản chạy thì layout/AT **Not tested**; ngôn ngữ chưa được người thông thạo kiểm ghi giới hạn đó.
Đo hiệu quả câu chữ qua [nghiên cứu](user-research-workflow.md) hoặc [thử nghiệm](ux-experiment-workflow.md)
khi quyết định cần dữ liệu, không tự thêm vòng duyệt cho từng câu.

## Nguồn

- [Anti-slop copywriting](https://github.com/miqdadbadjuber/anti-slop/blob/aff9f88931fd0b168d4d350e6a94c17cd9682c7e/skills/antislop-copywriting/SKILL.md), MIT; đọc chọn lọc tone, claims và cấu trúc 2026-12-08. Diễn giải nguyên tắc kiểm sự thật, bỏ lời khoa trương và giữ giọng; không nhập word-ban list hoặc delivery gate.
- [Content and microcopy](content-and-microcopy.md), [UI states](ui-states-and-feedback.md): nhà yêu cầu hiện có về ngôn ngữ, định dạng, feedback và lựa chọn công bằng.
