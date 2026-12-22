---
title: Thiết kế trang marketing theo lời hứa và hành động
kind: method
updated: 2026-12-08
---

# Thiết kế trang marketing theo lời hứa và hành động

> Phương pháp của `/ui-marketing`: biến giá trị sản phẩm thành trang có nội dung, bằng chứng và hành động
> nhất quán. Dùng cho landing, trang giá, dịch vụ, sự kiện hoặc sản phẩm; chọn phần phù hợp phạm vi.
> Quyền, cổng và mốc duyệt tiếp tục theo dự án; tài liệu này không thêm quy trình duyệt riêng.

**Mục lục:** [Phạm vi](#1-chốt-tác-vụ-của-khách) · [Nội dung](#2-lập-bản-đồ-lời-hứa-và-bằng-chứng) ·
[Dàn trang](#3-chọn-cấu-trúc-và-nhịp-đọc) · [Vật liệu](#4-chứng-minh-bằng-sản-phẩm-và-vật-liệu-thật) ·
[Thực thi](#5-thực-thi-hành-động-và-trạng-thái) · [Kiểm](#6-kiểm-và-bàn-giao) · [Nguồn](#nguồn).

## 1. Chốt tác vụ của khách

Đọc brief, sản phẩm, trang hiện có, nội dung đã chốt và hành động sau trang. Ghi một câu: ai đang cân
nhắc điều gì, trang giúp họ quyết định gì, hành động thành công dẫn tới đâu. Xác định phạm vi tạo mới,
refresh hoặc redesign bằng [quy trình thiết kế giao diện](interface-design-workflow.md).

Chọn cấu trúc từ việc khách cần làm; tên ngành không đủ để suy ra toàn bộ trang. Bảng dưới là điểm
khởi đầu để chọn nội dung, không phải danh sách section bắt buộc hoặc lời hứa tăng chuyển đổi.

| Tác vụ khách | Nội dung giúp quyết định | Hành động và điểm kết thúc phù hợp |
|---|---|---|
| Thử phần mềm hoặc tải app | Tác vụ thật, kết quả, nền tảng hỗ trợ, giới hạn dùng thử | Mở luồng đăng ký, tải hoặc thử đúng điều kiện |
| Mua sản phẩm | Sản phẩm, lựa chọn, giá, thông số, giao nhận và điều kiện có thật | Chọn biến thể và đến bước mua đã giao |
| Đặt lịch hoặc tới địa điểm | Dịch vụ, thời gian, nơi chốn, khả năng đáp ứng và cách liên hệ | Chọn lịch, tìm đường hoặc liên hệ |
| Thuê dịch vụ | Công việc đã làm, phạm vi, cách hợp tác và người liên hệ | Gửi yêu cầu hoặc mở kênh liên hệ đúng |
| Tham dự sự kiện | Thời gian, địa điểm, nội dung, lựa chọn vé và điều kiện | Đăng ký hoặc tới nơi lấy vé |
| Theo dõi nội dung định kỳ | Nội dung mẫu, chủ đề, tần suất và tác giả đã xác minh | Đăng ký với thông tin đủ để hiểu cam kết |

Giữ thông tin nghiệp vụ và quy tắc ngành hiện có. Một trang giới thiệu ngắn không tự cần pricing,
FAQ hay form thu email; một trang giá cần làm rõ kỳ thanh toán và điều kiện của từng lựa chọn.

## 2. Lập bản đồ lời hứa và bằng chứng

Trong brief hiện có, ghi các cột **lời hứa / bằng chứng / nguồn / băn khoăn / hành động / chỗ thiếu**.
Lời hứa phải cụ thể với tác vụ; bằng chứng có thể là UI thật, ví dụ công việc, thông số hoặc quy trình.
Một ảnh trang trí không chứng minh khả năng sản phẩm. Viết câu mới dựa trên dữ kiện đã biết.

Phân loại nội dung thành đã xác minh, mẫu minh hoạ hoặc cần bổ sung. Giá, thời hạn, đánh giá, số khách,
logo đối tác và thành tích cần có nguồn phù hợp. Thiếu dữ kiện thì giữ chỗ có nhãn hoặc bỏ phần không
cần cho tác vụ; không tạo số, người hay lời nhận xét để cân bố cục.

Đưa điều kiện gần claim hoặc hành động có liên quan. Ví dụ giá theo tháng khi trả cả năm phải có
ngữ cảnh tương ứng; CTA dùng thử không được dẫn vào bước có yêu cầu khác mà trang chưa giải thích.
Theo [microcopy](content-and-microcopy.md) cho nhãn, giọng, thông báo và bản địa hoá.

## 3. Chọn cấu trúc và nhịp đọc

Lập dàn trang theo câu hỏi của khách. Mỗi section ghi mục đích, nội dung chính, hình minh chứng,
quan hệ với section trước/sau và vai trò với hành động. Khi hai section trả cùng một câu hỏi bằng
cùng một bằng chứng, cân nhắc gộp. Độ dài theo nội dung cần quyết định và brief, không theo số màn hình.

Chọn một ý xuyên suốt để khách nhận ra sản phẩm từ đầu tới cuối. Nhịp bố cục thay đổi khi thông tin
cần cách đọc khác: so sánh dùng hàng/cột có nhãn, câu chuyện có trình tự, case study có kết quả và bối
cảnh. Không thay đổi layout chỉ để tránh lặp, cũng không đặt mọi thứ vào cùng một lưới card.

Giữ token và component của sản phẩm. Khi được giao đổi hướng, dùng các phương án nhẹ trong quy trình
gốc; khi cần nguồn mới, dùng [nghiên cứu tham chiếu](visual-reference-research.md). Ghi đặc điểm được
chọn bằng quan hệ cụ thể: độ rộng vùng đọc, vai trò chữ, mật độ, crop, tương phản và vị trí CTA.

Các tính từ như cao cấp, sinh động hoặc tối giản chưa đủ để dựng. Chuyển chúng thành quyết định có
thể nhìn lại ở bản render. Kiểm style bằng [tinh chỉnh thị giác](visual-refinement.md), không áp bộ
cấm font/màu/card, chiều cao section cố định hoặc số lượng media của một website khác.

## 4. Chứng minh bằng sản phẩm và vật liệu thật

Lập danh sách vật liệu theo slot: nội dung cần cho thấy, nguồn, quyền dùng, tỉ lệ, focal point và
trạng thái sẵn có. Có sản phẩm chạy được thì ưu tiên capture đúng trạng thái kể chuyện với dữ liệu
được phép công khai. Kiểm thông tin riêng, overlay debug, lỗi ngoài mục đích và version của capture.

Nếu sản phẩm chưa có hoặc cần giản lược để giải thích, ghi đây là hình minh hoạ và giới hạn của nó.
Dùng [quy trình demo](product-demo-workflow.md) cho UI có dàn cảnh, poster hoặc loop; scene minh hoạ
không tự là bằng chứng hành vi app. Nội dung nhận diện bên thứ ba theo [giấy phép](../16-compliance-privacy/licensing-and-ip.md).

Chọn crop và kích thước theo chỗ hiển thị cuối. Hình đẹp ở khổ lớn có thể không đọc được trong hero
bên cạnh copy. Với mobile, ưu tiên phần chứng minh tác vụ; không chỉ thu cả cửa sổ desktop. Media
thiếu cần phương án thay thế có chức năng rõ; không bịa URL ảnh hoặc để khung rỗng giống asset bị lỗi.

## 5. Thực thi hành động và trạng thái

Xây trong stack, route và quy ước dự án. Hoàn thành một đường đi từ phần giải thích tới CTA và kết
quả trong phạm vi: route đúng, nhãn đúng, điều kiện rõ. Giữ liên kết ngoài có chủ đích; không dựng
control chỉ để trông giống form. Theo [form và validation](../07-frontend/forms-and-validation.md).

Với toggle giá, bộ chọn gói hoặc form, kiểm nội dung và kết quả ở mỗi trạng thái áp dụng, gồm lỗi,
đang xử lý và thành công. Giá/currency/kỳ thanh toán không mâu thuẫn giữa hero, bảng và bước tiếp.
Khi hành vi chưa được triển khai, đánh dấu phạm vi prototype phù hợp; không tạo trạng thái thành công giả.

Giữ nội dung chính đọc được khi media chưa tải hoặc motion bị giảm. Theo
[accessibility](accessibility.md), [responsive](responsive-and-mobile-first.md) và
[hiệu năng frontend](../07-frontend/performance-web-vitals.md). Motion phức tạp dùng `/ui-motion`.
Tracking hay thử nghiệm cần theo phạm vi và cơ chế dữ liệu hiện có; không tự thêm analytics để gọi trang hoàn chỉnh.

## 6. Kiểm và bàn giao

Đọc trang như người đang quyết định: có hiểu sản phẩm, thấy bằng chứng liên quan, tìm được điều kiện
và làm hành động không? Sau đó dùng `/ui-verify` với ma trận dự án; xem desktop/mobile, chữ dài,
crop, focus, trạng thái form và liên kết áp dụng. Sửa lỗi theo ảnh hưởng tới câu chuyện và tác vụ.

Kiểm claim với nguồn và ảnh với sản phẩm; không lấy điểm thị giác thay tính đúng của nội dung.
Đối chiếu CTA lặp lại, thông tin giá và dữ liệu locale. Nếu mục tiêu là tăng chuyển đổi, ghi giả
thuyết, hành vi cần đo và giới hạn bằng chứng; chỉ kết luận hiệu quả khi có dữ liệu phù hợp.

Bàn giao trang chạy được, dàn nội dung, nguồn claim/asset, CTA đã kiểm, lệnh + exit code và vấn đề
còn lại trong hồ sơ hiện có. Dùng **Pass / Fail / Not tested / N/A** theo từng phần; chưa chạy browser
là **Not tested** về render/thao tác. Không thêm reviewer, thang điểm hay số vòng polish mặc định.

## Nguồn

Đọc ngày 2026-12-08; tổng hợp bằng lời mới, không nhập theme, mã, prompt mẫu, media hoặc hook nguồn.
Các repo là tham khảo nghề nghiệp; chuẩn và yêu cầu dự án vẫn là căn cứ nghiệm thu.

- [Hallmark — anatomy](https://github.com/Nutlope/hallmark/blob/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark/references/anatomy.md) và [imagery, mục 4](https://github.com/Nutlope/hallmark/blob/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark/references/imagery.md), MIT: tác vụ khách quyết định cấu trúc; capture sản phẩm và phân biệt mẫu. Không lấy số lượng section, giới hạn từ hay scaffold.
- [OmD — landing](https://github.com/kwakseongjae/oh-my-design/blob/52afddb3d362b61952abc23fab99b4dff3e7b4b4/.claude/skills/omd-landing/SKILL.md), MIT phần mã: nối concept, section và ý nghĩa asset. Không lấy định mức mật độ/media, harness, benchmark hay brand assets.
- [MotionSites — build spec](https://github.com/Motionsites-AI/claude-skill/blob/a57e6d245ec4982fd804db5ac38711569bdfd094/plugins/motionsites-web-builder/skills/motionsites-web-builder/references/spec-template.md), MIT phần skill/reference: mô tả quyết định đủ cụ thể để dựng. Không nhập example/media có quyền riêng, quảng bá hoặc provider mặc định.
