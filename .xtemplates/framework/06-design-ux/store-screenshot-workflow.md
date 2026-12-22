---
title: Thiết kế và xuất bộ screenshot cho store
kind: method
updated: 2026-12-08
---

# Thiết kế và xuất bộ screenshot cho store

> Phương pháp của `/ui-store-assets` cho App Store, Google Play và asset listing liên quan.
> Đầu ra gồm nguồn sửa được, bộ ảnh, thông tin locale/thiết bị và bằng chứng của chính file xuất.
> Quyền, cổng và mốc duyệt theo dự án; việc làm asset không tự bao gồm gửi listing hoặc phát hành app.

**Mục lục:** [Ma trận](#1-lập-ma-trận-theo-store-và-slot) · [Capture](#2-chọn-trải-nghiệm-và-capture-có-thật) ·
[Dàn ảnh](#3-dàn-bộ-ảnh-và-từng-crop) · [Locale](#4-bản-địa-hoá-cả-copy-và-trải-nghiệm) ·
[Xuất](#5-giữ-nguồn-và-xuất-có-thể-tái-hiện) · [Kiểm](#6-kiểm-file-và-bàn-giao) · [Nguồn](#nguồn).

## 1. Lập ma trận theo store và slot

Đọc brief, app/build, danh sách thiết bị hỗ trợ, thị trường và bộ ảnh đang có. Xác định asset cần
làm: screenshot, feature graphic hoặc slot cụ thể khác. Các loại này có yêu cầu khác nhau; không
áp khung quảng cáo điện thoại cho mọi màn hình hoặc mọi vị trí trong store.

Mở tài liệu chính thức của store tại thời điểm làm. Ghi URL, ngày xác minh, yêu cầu bắt buộc,
khuyến nghị và lựa chọn riêng của dự án. Kích thước, số ảnh và nội dung được phép có thể thay đổi;
không coi số trong template bên thứ ba là nguồn chuẩn hoặc khóa kích thước lâu dài trong skill.

Lập bảng sau trong hồ sơ asset hiện có, chỉ gồm tổ hợp có thật trong phạm vi:

| Trường | Ý nghĩa và cách dùng |
|---|---|
| Store / slot | Nơi nhận file; giữ riêng screenshot và graphic quảng bá |
| Thiết bị / hướng | Đúng UI mục tiêu; ghi bố cục riêng nếu khác |
| Locale | Ngôn ngữ copy, ngôn ngữ UI capture và fallback được phép |
| Size / format / alpha / dung lượng | Giá trị lấy từ spec áp dụng; kèm nguồn và ngày |
| Số lượng / thứ tự | Khoảng yêu cầu, danh sách file dự kiến và cách xếp |
| Capture / phiên bản | Ảnh gốc, build, màn/trạng thái và dữ liệu dùng |
| Trạng thái kiểm | Metadata, nội dung, thị giác, bản xuất và ô còn thiếu |

Spec cho một slot có thể yêu cầu UI thuần hoặc hạn chế chữ/frame; xử lý trước quyết định dàn ảnh.
Giữ phân biệt điều bắt buộc với hướng dẫn để được hiển thị ở một vị trí khuyến nghị. Nếu chưa đọc
được nguồn, ghi phần chưa xác minh; tiếp tục vật liệu đã rõ nhưng chưa kết luận sẵn sàng nộp.

## 2. Chọn trải nghiệm và capture có thật

Xác định điều người xem cần hiểu ở mỗi ảnh: tác vụ, tính năng, kết quả hoặc khác biệt có thật.
Liên kết thông điệp với trạng thái app chứng minh nó. Một câu về khả năng đồng bộ cần vật liệu
cho thấy đúng khả năng đó; không dùng hình đẹp không liên quan thay bằng chứng.

Capture từ bản app và nền tảng cần giới thiệu với dữ liệu được phép công khai. Giữ bản gốc, version,
nguồn và trạng thái. Loại thông tin riêng, debug overlay hoặc thông báo không thuộc câu chuyện theo
quyền dữ liệu hiện có. Đừng vẽ lại tính năng chưa tồn tại rồi gọi là screenshot của app.

UI tablet, foldable, desktop hoặc watch có thể khác điện thoại. Capture bố cục phù hợp thay vì
kéo giãn ảnh hoặc chèn vào frame khác. Với concept được yêu cầu, nhận diện nó là minh hoạ và ghi
giới hạn; không dùng kết quả concept để chứng minh tuân thủ slot yêu cầu capture trải nghiệm thật.

Font, frame, logo và ảnh có nguồn/quyền dùng theo [giấy phép](../16-compliance-privacy/licensing-and-ip.md).
Chỉ dùng frame phù hợp nền tảng và điều kiện áp dụng; repo MIT không tự cấp quyền mọi asset đi kèm.
Claim, review, award và số người dùng có căn cứ vẫn cần phù hợp quy định nội dung của slot.

## 3. Dàn bộ ảnh và từng crop

Sắp thứ tự theo thông tin khách cần, không theo danh sách tính năng nội bộ. Mỗi ảnh có một ý trọng
tâm và nội dung đọc được ở nơi nó xuất hiện. Có thể dùng lợi ích, thao tác hoặc điểm khác biệt nếu
slot cho phép; headline không được chiếm UI hoặc vượt giới hạn nội dung của chính store.

Chốt tỉ lệ, vùng an toàn, crop, vị trí subject và hierarchy. Kiểm chữ bằng kích thước xem thực,
thumbnail và bản xuất đầy đủ. Nguyên tắc chữ ở [tinh chỉnh thị giác](visual-refinement.md); không
bắt nền có màu, nhấn một từ, thêm trang trí hoặc đổi layout ở mọi ảnh.

Cả bộ có thể giữ hệ chữ/màu và nhịp ổn định. Khi câu chuyện cần chuyển bố cục, giữ tính liên tục bằng
nội dung và vai trò hình ảnh. Đừng tạo một panorama duy nhất làm từng ảnh riêng trở nên không hiểu.
Người xem hoặc vị trí hiển thị có thể không cho thấy tất cả ảnh cùng lúc.

Nếu dùng đồ hoạ nối hai ảnh, dàn trên canvas liên tục rồi kiểm từng crop. Chữ, nội dung bắt buộc,
kết quả chính và phần UI cần hiểu nằm trong ảnh riêng. Mép nối phải có chủ đích; không cắt đối tượng
quan trọng hoặc che lỗi bằng shadow. Không bắt mỗi deck phải có một hiệu ứng nối.

## 4. Bản địa hoá cả copy và trải nghiệm

Dùng danh sách locale của dự án. Tách nội dung theo locale khỏi định dạng bố cục để sửa và kiểm
được; ghi nơi UI capture cần đổi theo thị trường. Dịch theo thông điệp và thuật ngữ, không chỉ thay
từng chữ. Theo [content và microcopy](content-and-microcopy.md) cho giọng, định dạng và i18n.

Kiểm font thực tải, dấu tiếng Việt, chuỗi dài, xuống dòng, số/ngày và đơn vị. Với RTL, kiểm hướng
chữ, dấu câu, alignment và quan hệ với UI; không tự lật toàn bộ screenshot hoặc device frame.
Một bản dịch vừa khung không bảo đảm đúng nghĩa hoặc khớp tính năng của thị trường đó.

Phân biệt locale hoàn chỉnh, fallback có chủ đích và bản dịch còn thiếu. Preview fallback có thể
che lỗi trong bundle; đối chiếu manifest với file xuất để không giao nhiều thư mục có cùng copy
nguồn. Ghi rõ phần cần người có ngữ năng phù hợp kiểm nếu chưa có bằng chứng đó.

## 5. Giữ nguồn và xuất có thể tái hiện

Tái dùng công cụ/renderer của dự án. Bộ ảnh nhỏ có thể dùng file thiết kế hoặc nguồn khai báo đơn
giản; không phải dựng editor mới hoặc cài framework của nguồn tham khảo. Nếu đã có editor, giữ
deck, asset gốc, locale và phương án phục hồi khi đổi cấu trúc.

Lưu manifest cạnh nguồn hiện có: slot, thứ tự, locale, copy, capture, crop/layout, size và đường
dẫn đầu ra. Giữ quy ước tên sắp thứ tự ổn định, tránh ghi đè giữa nền tảng, hướng và locale. Đây là
thông tin bàn giao theo task, không thêm một schema hoặc SSOT bắt buộc cho toàn dự án.

Trước khi render/export, bảo đảm font và hình thật đã sẵn sàng trong công cụ đang dùng. Đường dẫn
tồn tại hoặc HTTP thành công chưa chứng minh image đã vẽ. Xử lý tài nguyên thiếu với trạng thái
rõ; không chấp nhận ảnh thiết bị đen/rỗng chỉ vì lệnh xuất kết thúc không lỗi.

Xuất đúng ma trận. Scale một nguồn chỉ khi layout/crop và spec cho phép; những tổ hợp có UI hoặc
tỉ lệ khác cần composition riêng. Theo định dạng, alpha và nền yêu cầu của slot, không suy từ
đuôi tên file. Nếu công cụ chưa có, chuẩn bị nguồn/manifest và ghi phần export chưa kiểm.

## 6. Kiểm file và bàn giao

Kiểm metadata của mọi file: format thật, kích thước, alpha, dung lượng, số lượng và tên/thứ tự theo
manifest. Mở chính file xuất để kiểm font, locale, UI, crop, cạnh trống và nội dung thiếu. Contact
sheet hỗ trợ so cả bộ, không thay xem chi tiết ở kích thước đủ đọc.

Chọn kiểm hình theo tổ hợp có khác biệt, gồm từng locale và cấu trúc/cỡ có thể đổi bố cục; ghi rõ
phạm vi đã xem. Metadata đúng không tự là thị giác đúng. Không gọi toàn bộ ma trận Pass nếu còn
biến thể chưa mở; giữ **Pass / Fail / Not tested / N/A** riêng theo ô và loại kiểm.

Bàn giao bundle được yêu cầu, nguồn sửa được, manifest, contact sheet, spec/ngày đọc, asset/source,
lệnh + exit code và phần còn thiếu. Export chưa chạy là **Not tested**. Chỉ nộp hoặc sửa listing khi
đã có quyền cho hành động đó; hoàn thiện file không cần tự kết nối tài khoản hay thuê bao mới.

## Nguồn

Đọc ngày 2026-12-08; kiểm lại yêu cầu store trước mỗi lần xuất để nộp. Không chép template hoặc preset.

- [Apple — Screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications): nguồn yêu cầu theo display, format và biến thể; không ghi cứng bảng kích thước vào phương pháp này.
- [Google Play — Preview assets](https://support.google.com/googleplay/android-developer/answer/9866151?hl=en): phân biệt slot, loại thiết bị, yêu cầu và khuyến nghị; UI thực, copy và frame phải theo phần áp dụng.
- [App Store Screenshots — SKILL](https://github.com/ParthJadhav/app-store-screenshots/blob/e889033b68f418952cc65ba897fe2b1ec63d1564/skills/app-store-screenshots/SKILL.md), MIT: đọc phần copy/deck, cross-canvas, localization, export và QA; lấy manifest, kiểm crop riêng và chờ media vẽ. Không nhập scaffold, style prompt, luật quảng cáo tuyệt đối hoặc kích thước chưa đối chiếu chính chủ.
