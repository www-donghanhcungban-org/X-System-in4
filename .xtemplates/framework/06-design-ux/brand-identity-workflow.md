---
title: Phát triển logo và hệ nhận diện theo ngữ cảnh sử dụng
kind: method
updated: 2026-12-08
---

# Phát triển logo và hệ nhận diện theo ngữ cảnh sử dụng

> Phương pháp cho `/brand-identity`: tạo hoặc mở rộng logo, wordmark, lockup và bộ quy tắc nhận diện.
> Giữ brand equity và quyền đã giao; không tự thay thương hiệu khi nhiệm vụ chỉ tích hợp asset.
> Quy trình này dùng mốc duyệt của dự án, không thêm checkpoint hoặc lượt hỏi mặc định.

**Mục lục:** [Brief](#1-brief-và-phạm-vi) · [Định hướng](#2-nghiên-cứu-và-định-hướng) ·
[Hình và chữ](#3-xây-hình-và-wordmark) · [Kiểm](#4-kiểm-trong-ngữ-cảnh-thật) ·
[Hệ nhận diện](#5-từ-logo-tới-hệ-nhận-diện) · [Xuất](#6-sản-xuất-và-bàn-giao) ·
[Nguồn](#7-nguồn-chọn-lọc).

## 1. Brief và phạm vi

Đọc tên chính xác, cách viết/dấu, sản phẩm, nhóm người dùng, lời hứa thương hiệu và asset đang có.
Xác định yêu cầu là tạo mới, refresh, thêm sub-brand, chuẩn hóa bộ xuất hay tích hợp logo đã chốt.
Ghi nơi dùng thực: favicon, header, app icon, tài liệu, biển hiệu hoặc in; kích thước nhỏ nhất, nền,
format sửa được, font và giới hạn sản xuất. Không tự phát minh tagline, tuổi đời, giải thưởng hay khách hàng.

| Tình huống | Việc cần làm |
|---|---|
| Tích hợp asset hiện có | Giữ hình/tỷ lệ; xử lý file, khoảng trống, nền và accessible name |
| Refresh có ràng buộc | Nêu phần equity phải giữ và phần được phép đổi; so cũ/mới cùng ngữ cảnh |
| Tạo identity mới | Chuyển brief thành tiêu chí phân biệt được; phát triển các hướng có ý nghĩa khác nhau |
| Sub-brand/product family | Chọn quan hệ với master brand và biến số nhất quán cho cả family |

Ghi mục tiêu và nguồn trong hồ sơ hiện có; độ sâu theo nhiệm vụ. Dùng công cụ vector/tạo ảnh được
host và dự án hỗ trợ, không cài script/bộ font upstream mặc định. Nếu dùng sinh ảnh cho khám phá,
tách concept đó khỏi logo vector/wordmark đã kiểm dùng cho sản xuất.

## 2. Nghiên cứu và định hướng

Đọc website/asset chính chủ của nhóm đối chiếu phù hợp; ghi ngày và nguồn. Tìm đặc trưng ngành,
điểm khó đọc, dấu hiệu quá giống và cơ hội khác biệt. Mô tả quan sát được, không coi nghiên cứu hình ảnh
là chứng nhận tên/nhãn hiệu có thể đăng ký. Quyền nguồn theo
[licensing-and-ip.md](../16-compliance-privacy/licensing-and-ip.md).

Chuyển tính từ thành lựa chọn có thể kiểm: tin cậy có thể thể hiện bằng cấu trúc chắc và chữ rõ;
thân thiện có thể dùng nhịp mềm nhưng vẫn đọc được ở kích thước đích. Mỗi hướng có ý tưởng một câu,
loại mark, logic hình/chữ và lý do hợp brief. Số hướng theo nhu cầu quyết định, không theo quota.
So hướng khác ý tưởng hoặc loại hình, tránh tạo nhiều biến thể màu rồi gọi là concept độc lập.

Nếu có reference, tách quan hệ màu, scale chữ, vật liệu và nhịp bố cục khỏi tên/logo, chữ tùy biến,
pose và tổ hợp dấu hiệu đặc trưng. Với family nhiều brand, giữ quy tắc chung nhưng thay ý nghĩa,
subject/hành động/motif theo từng brand. Không dùng phần trăm similarity cảm tính như bảo đảm khác biệt.

## 3. Xây hình và wordmark

Thử silhouette và khoảng âm ở đơn sắc trước khi dựa vào gradient hoặc hiệu ứng. Xác định trục,
proportion, mô-đun hình học có ích; sửa quang học theo bản render, không buộc mọi đường vào lưới.
Với chữ, kiểm kerning theo cặp và toàn từ, đầu/cuối nét, counter, dấu tiếng Việt và chữ dễ nhầm.
Biểu tượng và wordmark cần cân trọng lượng thị giác; bbox bằng nhau không chứng minh cân bằng.

Giữ nguồn vector sửa được, viewBox và geometry gọn nếu đầu ra cần SVG. Loại sliver, self-intersection
không chủ ý, mối nối hở và chi tiết biến mất khi thu nhỏ. Đường cong và độ dày theo optical size thực;
nếu một mark không chịu được mọi cỡ, làm small-size variant có lý do thay vì chỉ scale xuống.
Không ép cùng viewBox, góc, số màu hay số font cho mọi thương hiệu.

Giữ source text/font có thông tin để sửa; outline một bản xuất khi portability và quyền font cho phép.
Không hứa file portable nếu còn phụ thuộc font ngoài chưa đi kèm. Exact brand spelling kiểm thủ công
trên ảnh sinh; ảnh có chữ sai không được đưa vào bộ tài sản cuối chỉ vì hình đẹp.

## 4. Kiểm trong ngữ cảnh thật

| Kiểm | Cách quan sát | Lỗi cần xử lý |
|---|---|---|
| Nhận biết và silhouette | Đơn sắc, kích thước sử dụng, nền sáng/tối | Chi tiết lẫn, hình đọc thành ký hiệu khác |
| Wordmark | Đọc tên đầy đủ, dấu, cặp chữ và phiên bản nhỏ | Sai chính tả, kerning gãy, counter bít |
| Lockup | Horizontal/stacked/icon ở vùng đặt thật | Symbol áp đảo, baseline/căn quang học lệch |
| Reversed/background | Đặt trên nền được dùng và ảnh nếu cần | Nét mảnh mất, khoảng âm bị lấp, thiếu khoảng bảo vệ |
| Production | Mở export trong renderer/môi trường đích | Font thiếu, crop, alpha sai, màu đổi, raster mờ |

So các hướng ở cùng cỡ và cùng mockup phù hợp ngành; mockup không thay bản mark phẳng và thử nhỏ.
Phản hồi “to hơn/đậm hơn” chuyển thành vấn đề cần giải quyết rồi kiểm lại brief và ngữ cảnh.
Không tự tạo lượt duyệt mới: tiến hành phần đã có quyền; điểm cần quyết định theo giao thức dự án.
Kiểm hình học không chứng minh khác biệt thương hiệu; cần nhận xét cụ thể dựa trên tiêu chí đã ghi.

## 5. Từ logo tới hệ nhận diện

Chỉ làm các phần cần cho scope. Xây quy tắc giúp người khác tạo ứng dụng mới cùng một giọng thị giác;
pattern/shape lấy ý từ mark nhưng không lặp logo ở mọi nơi. Chọn biến số được phép thay đổi rõ ràng.

| Thành phần | Quy tắc hữu ích |
|---|---|
| Mark/lockup | Primary, alternative, small-size, reversed, monochrome theo use case |
| Clear space/minimum size | Đơn vị đo từ cấu trúc mark và ngưỡng đọc đã thử; minh họa hợp lệ/sai |
| Màu | Vai trò, giá trị cho môi trường cần giao, nền hợp lệ; bản in cần profile/spec của nhà in |
| Chữ | Family/weight/role, fallback, dấu tiếng Việt và license; phân biệt logo font với UI body |
| Graphic language | Icon, illustration, photography, pattern và layout có mục đích hỗ trợ |
| Family/dynamic identity | Phần neo cố định và biến số; master/endorsed/independent khi phù hợp chiến lược |

Màu thương hiệu không tự thành màu text/control dùng được. Khi đưa vào UI, map vai trò và kiểm theo
[design-system-and-tokens.md](design-system-and-tokens.md), [accessibility.md](accessibility.md).
Chỉ mở motion identity khi có yêu cầu, theo [interaction-motion-workflow.md](interaction-motion-workflow.md).
Giữ token/component authoritative của dự án, không tạo bộ token brand song song để thay design system.

## 6. Sản xuất và bàn giao

Giao nguồn chỉnh sửa, bộ export cần thiết, bảng variant→ngữ cảnh và hướng dẫn dùng ngắn. Tên file cho
biết mark/lockup/màu/kích thước khi liên quan; không tự tạo hàng trăm định dạng không có consumer.
Kiểm alpha, crop, scale, font và màu của file xuất; PDF/CMYK/Pantone cần pipeline tương ứng, không suy
ra từ một mã HEX. Không tự thêm ký hiệu đăng ký hoặc khẳng định đã tra cứu pháp lý khi chưa có bằng chứng.

Logo trong UI có accessible name theo chức năng: logo link cần tên/đích có nghĩa, tránh đọc trùng label
đã có. Giữ brand guide với source asset và quy trình cập nhật hiện hành; không tạo SSOT mới mặc định.
Bàn giao rationale, lựa chọn đã chốt, phần chưa chốt, xuất phẩm và kết quả **Pass / Fail / Not tested / N/A**.
Ghi rõ nguồn/rights nào đã xem và kiểm thị giác/production nào đã chạy; chưa render không gọi đã nghiệm thu.

## 7. Nguồn chọn lọc

Xác minh 2026-12-08; phương pháp tự viết từ nghiên cứu, không nhập bộ logo, font, mockup hoặc script.

- kaankiziltug, `logo-design-skill`, MIT nguồn © 2026; [commit 9e92d677c1c4b971c13f492d62d81a3de7d27442](https://github.com/kaankiziltug/logo-design-skill/tree/9e92d677c1c4b971c13f492d62d81a3de7d27442).
  Đọc `skills/logo-design/SKILL.md`, `references/identity-system.md`, `references/presentation-delivery.md`
  dưới cùng skill, `LICENSE` và `TRADEMARKS.md`. Nhận brief→form→context→identity/export;
  bỏ quota concepts, lượt duyệt bắt buộc, style và kích thước cứng.
- [TRADEMARKS.md tại commit trên](https://github.com/kaankiziltug/logo-design-skill/blob/9e92d677c1c4b971c13f492d62d81a3de7d27442/TRADEMARKS.md)
  loại bộ logo tại `assets/library/svg/` khỏi MIT; không nhập các marks đó vào repo hay bộ nhận diện mới.
- MengTo, `Skills`, MIT © 2026; [commit ce62413effcfca620acaa36b983bb97732c562b8](https://github.com/MengTo/Skills/tree/ce62413effcfca620acaa36b983bb97732c562b8).
  Đọc `agent-skills/codex/generate-reference-inspired-brand-worlds/SKILL.md` và `LICENSE`;
  nhận phân biệt ngữ pháp tham khảo với dấu hiệu riêng và ma trận family, không lấy ảnh mẫu hay điểm similarity.
