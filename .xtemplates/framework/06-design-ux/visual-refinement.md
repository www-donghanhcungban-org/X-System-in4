---
title: Tinh chỉnh thị giác theo nội dung và bằng chứng
kind: method
updated: 2026-12-17
---

# Tinh chỉnh thị giác theo nội dung và bằng chứng

> Tài liệu chuyên sâu của `/ui-design` khi bố cục đã đúng hướng nhưng thứ bậc, nhịp đọc hoặc chi tiết
> còn yếu. Chọn phần khớp vấn đề đang thấy; giữ phạm vi extend/refresh/redesign đã giao.
> Các ngưỡng tiếp cận, responsive và hiệu năng tiếp tục ở module gốc.

**Mục lục:** [Bối cảnh](#1-đọc-bối-cảnh-và-khoanh-vùng) · [Chẩn đoán](#2-từ-dấu-hiệu-tới-can-thiệp) ·
[Chữ](#3-chữ-và-nội-dung-thật) · [Khoảng cách](#4-nhóm-khoảng-cách-và-mật-độ) ·
[Màu và hình](#5-màu-bề-mặt-và-hình-ảnh) · [Chống AI Slop](#6-phản-biện-giao-diện-generic) · [Kiểm lại](#7-kiểm-lại-và-bàn-giao) · [Nguồn](#nguồn).

## 1. Đọc bối cảnh và khoanh vùng

Đọc brief, nhiệm vụ chính của màn hình, token/component hiện hành và vùng được sửa. Xem bản render
ở viewport/trạng thái người dùng thực sự gặp. Ảnh tham chiếu gợi hướng thị giác; không đủ để suy ra
toàn bộ design system, hành vi, token hay hiệu quả sử dụng của sản phẩm nguồn.

Trước khi chỉnh, viết một nhận định cụ thể: “nhãn phụ cạnh số tiền có trọng lượng ngang hành động
thanh toán tại trạng thái có lỗi”, thay cho “trang chưa cao cấp”. Gắn nhận định với vùng và bằng chứng.
Nếu chưa có browser hoặc ảnh hợp lệ, ghi chẩn đoán từ mã là suy luận; chưa kết luận chất lượng render.

Không biến refresh thành redesign. Một quy tắc trong bộ tham khảo như cấm font, màu, gradient, card
hay giới hạn số từ không tự trở thành yêu cầu của dự án. Giữ nội dung thật, nhãn nghiệp vụ và hợp đồng
tương tác; thay đổi cần có quan hệ rõ với tác vụ hoặc định hướng đã chọn.

## 2. Từ dấu hiệu tới can thiệp

| Dấu hiệu cần xác minh trên bản chạy | Can thiệp có thể thử | Cách đối chiếu sau sửa |
|---|---|---|
| Mọi nội dung tranh nhau chú ý | Phân vai chính/phụ; thử trọng lượng chữ, tương phản và vị trí trước khi tăng cỡ | Đọc lướt theo tác vụ, kiểm lại tương phản và nội dung phụ |
| Nhãn khó gắn với dữ liệu hoặc trường nhập | Chỉnh quan hệ khoảng cách trong nhóm và giữa nhóm; căn theo trục có nghĩa | Nội dung dài, thông báo lỗi và bố cục hẹp còn cho thấy đúng nhóm |
| Dashboard nặng nề vì nhiều hộp | Xét vai trò từng container; dùng khoảng trắng, đường phân cách hoặc nền khi đủ biểu đạt nhóm | Giữ ranh giới tương tác, phân cấp và khả năng nhận biết trạng thái |
| Giao diện rỗng nhưng việc chính vẫn khó tìm | Dời hoặc gom thông tin theo thứ tự tác vụ; chỉnh mật độ tại vùng cần quét | Người đọc thấy điểm vào/kết quả; dữ liệu dài không đẩy hành động khỏi ngữ cảnh |
| Chữ, icon hoặc số nhìn lệch dù căn hình học | Kiểm font thật, baseline, kích thước nét và bounding box; sửa ở component chung nếu là lỗi lặp | Các kích thước/trạng thái của cùng thành phần vẫn nhất quán |
| Màu nhấn xuất hiện khắp nơi | Gắn từng màu với vai trò hoặc trạng thái; giảm nhấn ở vùng cạnh tranh không có lý do | Hành động, lỗi, lựa chọn và dữ liệu vẫn phân biệt bằng nhiều tín hiệu |
| Hình ảnh đẹp nhưng không giải thích sản phẩm | Chọn ảnh/đồ họa/ảnh sản phẩm mang thông tin liên quan, hoặc bỏ nếu không phục vụ tác vụ | Nội dung và hành động chính rõ; ảnh không phá crop, tải trang hoặc tiếp cận |
| Chỉ đẹp với câu ngắn và dữ liệu mẫu | Dùng tên, giá trị, nhãn lỗi và chuỗi tiếng Việt đại diện trước khi sửa layout | Wrap/truncation, dấu tiếng Việt, số và trạng thái biên đều còn đọc được |

Đây là các giả thuyết để chọn thay đổi, không phải thang điểm tự động. Một giao diện dày, nhiều màu
hoặc nhiều card vẫn có thể đúng với tác vụ. Khi vấn đề là đường đi, phục hồi hay hiểu hành động,
dùng [đánh giá luồng tác vụ](task-flow-evaluation.md), không cố chữa chỉ bằng styling.

## 3. Chữ và nội dung thật

Xác định vai trò tiêu đề, nội dung, nhãn, chú thích và số liệu từ thông tin người dùng cần quyết định.
Ưu tiên quan hệ giữa các vai trò: không tăng mọi heading chỉ vì chưa thấy hierarchy; cũng không làm
chữ phụ quá nhạt để tạo phân cấp. Lấy ngưỡng từ [accessibility](accessibility.md).

Kiểm font và trọng lượng thực sự tải, fallback, dấu tiếng Việt, nhịp dòng và độ rộng đoạn. Sửa cách
wrap theo câu thật ở viewport đích; xuống dòng cưỡng bức chỉ khi vẫn đúng ở các kích thước cần hỗ trợ.
Với cột số so sánh, cân nhắc số có độ rộng bằng nhau khi font hỗ trợ; giữ đơn vị, dấu âm và định dạng
địa phương đúng theo [đơn vị, thời gian và tiền](../18-cross-cutting/units-time-and-money.md).

Nhãn điều khiển nói rõ hành động và đối tượng; lỗi chỉ dẫn bước khôi phục. Không đổi nhãn nghiệp vụ
đã chuẩn hoá để câu nghe bắt mắt hơn. Theo [microcopy](content-and-microcopy.md) cho giọng và i18n.
Số liệu, khách hàng, nhận xét, logo và thành tích phải có nguồn; không tạo bằng chứng sản phẩm để lấp
chỗ trống trong bố cục. Dữ liệu minh hoạ được ghi rõ là minh hoạ.

## 4. Nhóm, khoảng cách và mật độ

Lấy scale đang dùng làm nền; không thay bằng thang cố định của repo tham khảo. Phân biệt khoảng cách
bên trong một nhóm với khoảng cách ngăn nhóm; kiểm quan hệ đó sau khi chuỗi wrap hoặc lỗi xuất hiện.
Nhận diện trục đọc và căn theo cấu trúc thông tin, không căn mọi phần tử chỉ để tạo hình đối xứng.

Mật độ theo việc người dùng làm: bảng vận hành cần quét nhiều dòng, trang đọc cần nhịp đọc, màn xác
nhận cần tập trung vào nội dung quyết định. Kiểm khoảng trống có giúp hiểu nhóm hay chỉ kéo dài luồng.
Giữ kích thước mục tiêu, focus và reflow theo [responsive](responsive-and-mobile-first.md).

Chỉnh quang học nhỏ có thể hợp lý ở icon hoặc logo; ghi nguyên nhân khi khác token. Lỗi lặp ở nhiều
callsite cần sửa component/token có chủ đích bằng [tiến hoá design system](design-system-evolution.md),
tránh tích luỹ override rời rạc. Không dùng che overflow để giấu nội dung bị tràn.

## 5. Màu, bề mặt và hình ảnh

Giữ semantic role: hành động, lựa chọn, thông tin, cảnh báo, lỗi và thành công không đồng nhất chỉ vì
cùng một màu nguồn. Kiểm cặp foreground/background ở từng theme/trạng thái; không suy tương phản
từ cảm giác nhìn. Theo [design system](design-system-and-tokens.md) và module accessibility.

Chọn container, nền, border, shadow theo quan hệ cần biểu đạt. Bớt một đường viền chỉ có ích khi
người dùng vẫn hiểu nhóm và điều khiển. Không cấm tuyệt đối card lồng nhau, màu thuần hay gradient;
cũng không thêm chúng chỉ vì mẫu tham khảo có sẵn.

Hình ảnh phải có chức năng và nguồn/quyền dùng theo [giấy phép](../16-compliance-privacy/licensing-and-ip.md).
Kiểm crop và focal point theo khung, kích thước tải theo nhu cầu, chữ phủ ảnh và nội dung thay thế.
Ảnh chụp sản phẩm phải phản ánh trạng thái có thật hoặc được ghi rõ là minh hoạ.
Chỉ thêm chuyển động khi giải thích trạng thái hoặc giúp thao tác; dùng
[phương pháp motion](interaction-motion-workflow.md) cho vòng đời tương tác cần xử lý.

## 6. Phản biện giao diện generic

Mục tiêu không phải làm mọi sản phẩm trông khác lạ bằng mọi giá. Mục tiêu là loại bỏ những quyết định
không xuất phát từ người dùng, nội dung, domain hoặc hệ thiết kế của sản phẩm. Một pattern phổ biến
vẫn đúng nếu nó giải quyết tác vụ tốt và có rationale.

### 6.1 Tín hiệu cần đặt câu hỏi, không phải lệnh cấm

| Tín hiệu | Câu hỏi phản biện | Bằng chứng cần tìm |
|---|---|---|
| Hero căn giữa + headline chung chung | Nội dung này có nói rõ sản phẩm và người dùng cụ thể không? | Brief, copy thật, hành động chính |
| Nhiều hàng card giống hệt nhau | Các nhóm dữ liệu/tác vụ có thực sự cùng vai trò không? | IA, task flow, dữ liệu đại diện |
| Gradient/blur/glow trang trí | Nó truyền trạng thái, chiều sâu hay bản sắc nào? | Design rationale, trạng thái tương tác |
| Inter hoặc font mặc định ở mọi dự án | Font có hỗ trợ giọng thương hiệu, tiếng Việt và khả năng đọc không? | Typography rationale, glyph coverage, render |
| Icon stock hoặc icon trộn nhiều bộ | Icon có giúp nhận diện nhanh và nhất quán không? | Icon source, semantic mapping |
| Animation trên mọi phần tử | Chuyển động có phản hồi hành động hoặc giải thích thay đổi không? | Interaction spec, reduced-motion, browser run |
| Ảnh stock/illustration vô danh | Hình ảnh có thể thuộc bất kỳ sản phẩm nào không? | Asset provenance, product context |
| Copy kiểu “Empower your workflow” | Người dùng có hiểu giá trị và bước tiếp theo không? | Nội dung thật, task trial |
| Dashboard có quá nhiều KPI | Mỗi chỉ số có hỗ trợ quyết định nào? | Metric definition, owner, data source |

Không tự động fail chỉ vì thấy một pattern. Đặc biệt không cấm tuyệt đối gradient, card, hero centered,
font phổ biến, icon hoặc animation. Nếu pattern phù hợp, giữ lại và ghi lý do.

### 6.2 Quy trình critique

1. **Brief fit:** nêu ba điều quan trọng nhất mà giao diện phải giúp người dùng hiểu/làm.
2. **Genericity test:** nếu thay logo và tên sản phẩm, phần lớn giao diện có thể dùng cho một sản phẩm
   bất kỳ không? Nếu có, xác định phần thiếu nội dung, domain detail hoặc signature.
3. **Signature test:** chỉ ra 1–3 lựa chọn thiết kế có chủ đích làm sản phẩm dễ nhận diện; không cần
   thêm chi tiết trang trí nếu bản sắc đến từ typography, dữ liệu hoặc cách tương tác.
4. **Evidence test:** mở đúng viewport/state; kiểm nội dung dài, rỗng, lỗi và thao tác. Không phê bình
   ảnh tĩnh như thể đã thử sản phẩm.
5. **Counter-argument:** nêu một lý do hợp lý để giữ pattern bị nghi ngờ. Nếu lý do dựa trên tác vụ,
   brand hoặc accessibility, không xóa chỉ để “trông ít AI hơn”.
6. **Action:** sửa tối đa các nguyên nhân có tác động rõ; không thêm polish vô hạn.

### 6.3 Cấu trúc finding

Mỗi finding phải ghi: mã/loại tín hiệu, vùng + viewport + state, tiêu chí brief liên quan, ảnh hoặc
bước tái hiện, tác động với người dùng, mức nghiêm trọng, đề xuất, độ tin cậy và rationale/waiver nếu
giữ pattern. Phân biệt lỗi chức năng, usability, visual identity và sở thích cá nhân.

Static checker chỉ được phát hiện dấu hiệu có thể giải thích bằng code/DOM/CSS. Nó không được kết luận
“xấu”, “thiếu taste” hoặc tự fail chỉ vì màu/gradient/font/card. Mỗi rule phải có fixture dương/âm,
kiểm false-positive trên pattern hợp lệ và cơ chế miễn trừ có lý do. Visual critique do LLM sinh là
giả thuyết cho reviewer, không phải bằng chứng độc lập.

## 7. Kiểm lại và bàn giao

Chọn những can thiệp cùng nguyên nhân trong vùng đã giao, kiểm trên cùng nội dung/trạng thái trước
và sau. Dùng `/ui-verify` với ma trận hiện hành; giữ các test bắt buộc. Không bắt mọi sửa nhỏ phải đi
qua một số lượt polish, số lần screenshot hoặc số reviewer cố định.

Ghi vấn đề, sửa đổi, lý do, vùng chịu ảnh hưởng và bằng chứng trong
[DESIGN-QUALITY-REVIEW](../templates/DESIGN-QUALITY-REVIEW.md) nếu cần hồ sơ. Phân biệt kết quả về
thị giác, chức năng và tiếp cận; **Pass / Fail / Not tested / N/A** phải phù hợp phần đã kiểm.
Ảnh đẹp hơn không chứng minh tỷ lệ hoàn thành tác vụ tăng. Khi cần đo điều đó, dùng
[TASK-TRIAL](../templates/TASK-TRIAL.md) và dữ liệu thử thật.

## Nguồn

Chọn lọc ý tưởng và viết lại theo hợp đồng X-Templates; không chép skill, stylesheet, preset, asset,
hook hay script nguồn. Các nguồn dưới đây là hướng dẫn nghề nghiệp, không phải chuẩn nghiệm thu.
Đọc và kiểm giấy phép ngày 2026-12-08; giá trị kỹ thuật luôn được xét cùng brief và module gốc.

- [s0xDk/refactoring-ui-skill](https://github.com/s0xDk/refactoring-ui-skill/blob/48872143abb0a8feb6d9bf58e222afbd800210b0/SKILL.md), MIT: hierarchy qua nhiều tín hiệu, quan hệ nhóm và nội dung trước bố cục. Không lấy scale, HSL hay một radius bắt buộc.
- [Unslop của Damir Sokolovsky](https://github.com/heydamir/unslop/blob/8091f22aaf303843caf45528541f746b4767e3de/skills/unslop/SKILL.md), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): nguồn tham khảo cho việc nhìn lại các lớp chi tiết trên bản render và giữ phạm vi polish. Tài liệu này tổng hợp lại theo chẩn đoán/tác vụ, không giữ chuỗi lượt, luật phong cách hay giới hạn kiểm của nguồn.
- [Nutlope/hallmark — craft](https://github.com/Nutlope/hallmark/blob/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark/references/craft.md), MIT: vai trò vật liệu/nội dung và độ hoàn thiện. Không nhập bộ cấm thị giác, theme random, lint hoặc APCA thay thế WCAG.
