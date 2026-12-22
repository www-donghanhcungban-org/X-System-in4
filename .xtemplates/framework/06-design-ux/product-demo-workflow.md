---
title: Dàn cảnh và kiểm demo UI sản phẩm
kind: method
updated: 2026-12-08
---

# Dàn cảnh và kiểm demo UI sản phẩm

> Phương pháp của `/ui-demo` cho UI minh hoạ tĩnh, hero/bento, walkthrough hoặc loop trình diễn.
> Kết quả cần giải thích một tính năng ở nơi hiển thị cuối và có nguồn sửa được.
> Quyền, cổng và mốc duyệt theo dự án; không bắt cài bộ trình diễn hoặc dịch vụ tạo media.

**Mục lục:** [Contract](#1-chốt-nơi-đặt-và-loại-bằng-chứng) · [Story](#2-viết-chuỗi-nguyên-nhân-và-kết-quả) ·
[Dàn cảnh](#3-dựng-cảnh-ở-kích-thước-cuối) · [Playback](#4-thực-thi-playback-và-vòng-đời) ·
[Kiểm](#5-kiểm-poster-chuỗi-và-bản-xuất) · [Bàn giao](#6-bàn-giao-khả-năng-sửa-và-giới-hạn) · [Nguồn](#nguồn).

## 1. Chốt nơi đặt và loại bằng chứng

Đọc brief, UI thật, token/component, nội dung và vật liệu được phép dùng. Ghi nơi đặt, khung hiển
thị, nền xung quanh, thiết bị, định dạng cần xuất và cách phát: tĩnh, loop, một lần khi xuất hiện
hoặc theo hành động. Không dùng một kích thước hero cố định cho mọi sản phẩm.

Phân biệt các đầu ra sau; lựa chọn theo điều người xem cần hiểu và điều dự án đã có.

| Loại | Chứng minh được | Giới hạn cần giữ |
|---|---|---|
| Capture ứng dụng thật | Giao diện/trạng thái của build được chụp hoặc quay | Không tự chứng minh mọi flow, hiệu năng hay kết quả thực tế |
| Cảnh dựng bằng component | Cách tính năng được giải thích bằng hình và chuyển động | Là minh hoạ; nút giả và dữ liệu mẫu không chứng minh backend |
| Prototype chức năng | Đường đi và trạng thái được triển khai trong phạm vi thử | Dùng `/ui-design`; ghi những phần mô phỏng hoặc chưa nối dữ liệu |

Chỉ giữ dữ liệu được phép công khai. Tên khách, số doanh thu, thông báo hay logo không được dùng làm
bằng chứng nếu là mẫu. Giữ quyền asset/font/frame theo [giấy phép](../16-compliance-privacy/licensing-and-ip.md).
Đừng truyền sự hạn chế của mô phỏng thành thông tin kỹ thuật khó hiểu trong trải nghiệm người xem.

## 2. Viết chuỗi nguyên nhân và kết quả

Mô tả ý chính bằng một thay đổi người xem nhận ra. Lập storyboard nhỏ trong hồ sơ tính năng: trạng
thái đầu, tác động, phản hồi, kết quả và điều kiện kết thúc/reset. Mỗi nhịp ghi đối tượng, chữ cần
đọc, lý do chuyển động, trạng thái trước/sau và mốc cần kiểm.

Ví dụ minh hoạ: chọn một hàng → mở phần sửa → đổi giá trị → tổng liên quan cập nhật → giữ kết quả.
Chuyển động hướng mắt tới quan hệ đó; con trỏ không di chuyển vô cớ để lấp thời gian. Nếu hệ thống
tự chạy, dùng tín hiệu hệ thống phù hợp thay việc dựng một con trỏ thao tác không cần thiết.

Độ dài nhịp theo nội dung và nơi đặt. Cho chữ/kết quả đủ thời gian đọc; không áp số giây hoặc số
nhịp của ví dụ nguồn. Giảm chi tiết không liên quan nhưng giữ ngữ cảnh để người xem nhận ra sản phẩm.
Chuỗi không được giả tính năng đã phát hành hoặc kết quả khách hàng nếu brief chỉ là concept.

Chọn poster từ trạng thái ổn định đủ nói ý chính. Nó phục vụ người chưa bấm phát, chế độ giảm chuyển
động, thumbnail hoặc tài nguyên chưa tải. Một frame giữa hiệu ứng có thể đẹp nhưng không giải thích
được kết quả; kiểm poster riêng trước khi mở rộng timeline.

## 3. Dựng cảnh ở kích thước cuối

Dùng component và token sản phẩm nếu chúng phù hợp dàn cảnh. Tách state minh hoạ, dữ liệu mẫu và
timeline khỏi mutation hay kết nối thật. Dựng một cảnh hoàn chỉnh về khung, chữ và crop trước khi
thêm motion; không cần nhập kit của nguồn để làm cửa sổ, điện thoại hoặc dashboard.

Chọn đối tượng chính và vùng kết quả; phần phụ tạo ngữ cảnh. Đọc tất cả chữ quan trọng ở kích thước
thực, không chỉ ở bản zoom. Nếu UI thu nhỏ quá mức, crop chi tiết hoặc dựng bố cục compact theo
[responsive](responsive-and-mobile-first.md), thay vì co toàn bộ và làm thông tin mất khả năng đọc.

Ghi ranh giới crop, lớp che, popup và con trỏ. Nội dung chính, focus hoặc kết quả phải còn trong
khung khi layout đổi. Phần ngoài khung chỉ lược bỏ khi không mất ý nghĩa; không giấu lỗi overflow.
Dùng [tinh chỉnh thị giác](visual-refinement.md) cho hierarchy, type, mật độ và quan hệ nhóm.

Phần nền có thể giản lược chữ khi chỉ đóng vai trò minh hoạ; nhãn thao tác, số hoặc thông điệp đang
là trọng tâm cần nội dung rõ. Brand riêng của sản phẩm được giữ theo quyền đang có; không mượn
icon/asset nhận diện bên thứ ba chỉ vì example cùng kiểu app.

## 4. Thực thi playback và vòng đời

Diễn tiến được điều khiển từ trạng thái hoặc timeline có mốc rõ. Giữ dữ liệu đầu vào ổn định để
replay và capture so được cùng thời điểm. Ngẫu nhiên chỉ dùng khi cần và có cách tái hiện khi kiểm.
Chọn CSS/API/thư viện sẵn có theo nhu cầu; không tự thêm dependency cho một hiệu ứng đơn giản.

Con trỏ minh hoạ cần định vị từ mục tiêu thật trong layout, cập nhật khi resize hoặc font tải xong.
Hành động phải khớp phần tử đang hiện; một cú nhấn không được xảy ra trước khi menu đến vị trí.
Khi một hàng thêm/bớt, các đối tượng liên quan đổi cùng quan hệ thay vì dịch chuyển rời rạc.

Định nghĩa replay, pause, thoát khỏi viewport, đổi route và teardown. Không để timer/timeline cũ
tiếp tục ghi state sau reset; không tạo hai con trỏ hoặc listener sau nhiều lần phát. Khi cần xử
lý ngắt, đảo chiều, gesture hoặc resize, dùng [motion](interaction-motion-workflow.md).

Loop trở về đầu bằng chuyển tiếp có ý nghĩa hoặc reset được nhìn hiểu; dữ liệu không tự lùi ngay
trước mắt không có nguyên nhân. Giữ kết quả đủ lâu; kiểm điểm nối vòng bằng phát liên tục.
Seek đến các mốc hữu ích cho chẩn đoán nhưng không chứng minh sự liên tục giữa chúng.

Theo [accessibility](accessibility.md) cho cách phát và điều khiển. Cung cấp poster/reduced-motion
phù hợp. Nút play/pause/replay thật có ngữ nghĩa, focus và tên; UI minh hoạ không tạo hàng chục
tab stop giả. Tách phần trang cần tiếp cận khỏi chi tiết trang trí theo vai trò thực tế.

## 5. Kiểm poster, chuỗi và bản xuất

Chọn ma trận theo nơi đặt và rủi ro: kích thước rộng/hẹp, font/media ổn định, trạng thái ban đầu,
trước/trong/sau hành động, pause/replay, reduced-motion và điểm nối vòng. Theo `/ui-verify` cho
phần web có thao tác. Giữ kiểm dự án hiện có, dùng lại bằng chứng còn đúng của cùng phiên bản.

Xem poster và dãy frame có nhãn thời điểm để tìm crop, chữ, trạng thái hoặc con trỏ sai. Sau đó
xem chuỗi phát liên tục, bao gồm vòng tiếp theo nếu là loop. Phân biệt những phần đã xem với phần
chỉ suy từ mã; build thành công hoặc contact sheet không đủ chứng minh playback.

Nếu cần file xuất, mở chính file đó. Kiểm định dạng, kích thước, tỉ lệ, thời lượng, frame đầu/cuối,
font/media đã vẽ và chất lượng ở nơi hiển thị. Kiểm alpha/nền theo nơi dùng; trường hợp ảnh tĩnh
không cần chạy kiểm video. Không xuất thêm nhiều định dạng khi yêu cầu không cần.

Sửa theo tác động: thiếu ý chính, crop/legibility, sai trạng thái, đứt chuyển động rồi polish.
Lặp trên vùng chịu ảnh hưởng và dừng khi đáp ứng tiêu chí; không nhập gate riêng, số vòng cố định
hoặc reviewer của một kit tham khảo.

## 6. Bàn giao khả năng sửa và giới hạn

Giao nguồn/component sửa được, dữ liệu mẫu, storyboard/timeline cần thiết, poster và file xuất được
yêu cầu. Nêu cách replay/capture, nơi thay nội dung/asset, phiên bản UI minh hoạ, giới hạn và nguồn.
Không gọi mô phỏng là kiểm thử ứng dụng thật hoặc gọi bản ghi là tương tác trực tiếp của người dùng.

Ghi lệnh + exit code và **Pass / Fail / Not tested / N/A** riêng cho render, playback, reduced-motion
và export. Chưa có browser/công cụ xuất thì phần đó là **Not tested** cùng cách kiểm còn thiếu;
không tự nối service, tài khoản hoặc bắt tạo ảnh mới để vượt thiếu công cụ.

## Nguồn

Đọc ngày 2026-12-08; tổng hợp mới về dàn cảnh và bằng chứng, không vendor kit, code, app icon hoặc media.

- [Stageshow — SKILL](https://github.com/benjitaylor/skills/blob/299140fafd08df55a9c234e610c3f64af3f45531/stageshow/SKILL.md) và [motion](https://github.com/benjitaylor/skills/blob/299140fafd08df55a9c234e610c3f64af3f45531/stageshow/references/motion.md), MIT phần mã; asset nhận diện có quyền riêng. Lấy kích thước nơi đặt, chuỗi có nguyên nhân, poster và kiểm cả loop; bỏ kit bắt buộc, preset, định mức và rehearsal gate.
- [Hallmark — imagery, mục 4](https://github.com/Nutlope/hallmark/blob/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark/references/imagery.md), MIT: ưu tiên vật liệu sản phẩm thật và phân biệt mẫu. Không nhập script capture hoặc luật cấm frame tuyệt đối.
