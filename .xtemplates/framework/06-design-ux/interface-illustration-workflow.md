---
title: Minh họa giao diện, hình giải thích và scene có mục tiêu
kind: method
updated: 2026-12-08
---

# Minh họa giao diện, hình giải thích và scene có mục tiêu

> Phương pháp cho `/ui-illustration`: chọn ngôn ngữ minh họa theo sản phẩm, tạo bộ hình nhất quán,
> hoặc xây hình giải thích tương tác và scene 3D khi nhiệm vụ cần. Đọc nhánh áp dụng; công cụ, quyền,
> ngưỡng hiệu năng và motion tiếp tục theo host, dự án và module gốc.

**Mục lục:** [Brief](#1-brief-và-vai-trò-của-hình) · [Ngôn ngữ](#2-ngôn-ngữ-thị-giác-và-bộ-hình) ·
[Hình giải thích](#3-hình-giải-thích-từ-mô-hình) · [Hình học](#4-hình-học-và-che-khuất) ·
[Scene](#5-scene-3d-và-vòng-so-sánh) · [Tích hợp](#6-tích-hợp-và-kiểm-chứng) ·
[Bàn giao](#7-bàn-giao) · [Nguồn](#8-nguồn-chọn-lọc).

## 1. Brief và vai trò của hình

Đọc UI, nội dung, asset và brand hiện có. Ghi hình xuất hiện ở đâu, thông điệp/đối tượng, kích thước
hiển thị, tỷ lệ crop, nền/theme, format, nhu cầu sửa và mức tương tác. Phân biệt hình trang trí,
hình mang thông tin và control; empty state cần hỗ trợ nhiệm vụ người dùng thay vì che hướng dẫn.

| Nhu cầu | Cách tiếp cận |
|---|---|
| Spot/empty state/onboarding | Một ý rõ, silhouette đọc ở kích thước nhỏ, vùng trống phù hợp nội dung |
| Bộ hình sản phẩm hoặc bài viết | Giữ ngữ pháp chung; thay subject và hành động theo nội dung từng hình |
| Giải thích cơ chế/thuật toán | Mô hình đúng, metaphor có ánh xạ, readout và trạng thái đồng bộ |
| Scene/3D trong sản phẩm | Target khả thi, camera/lighting/material, render thật và budget của runtime |
| Quan hệ chính xác hoặc dữ liệu định lượng | Dùng `/ui-diagram` hoặc [data-visualization.md](data-visualization.md) |

Dùng công cụ tạo/sửa ảnh theo hướng dẫn host cho nhiệm vụ sinh ảnh; SVG/code/scene dùng pipeline mà
dự án hỗ trợ khi cần chỉnh hình học hay tương tác. Không dùng ảnh sinh làm sơ đồ chính xác hoặc giả
screenshot chứng minh bản chạy. Không cài bộ scene, font hay lấy asset thương hiệu vì upstream có sẵn.

## 2. Ngôn ngữ thị giác và bộ hình

Tách reference thành quy tắc có thể áp dụng: hình khối, nét, quan hệ màu, texture, chiều sâu,
ánh sáng, mật độ và vai trò khoảng trống. Giữ định hướng thương hiệu đã có; tên/logo/pose/layout đặc
trưng của reference không thành template mặc định. Ghi nguồn và quyền asset theo
[licensing-and-ip.md](../16-compliance-privacy/licensing-and-ip.md); không coi public repo là quyền dùng mọi ảnh.

Chọn line/flat cho khả năng đọc và biến thể gọn; isometric khi chiều sâu giúp hiểu thành phần;
texture/painting khi cảm xúc là mục tiêu; scene khi góc nhìn hoặc cơ chế tương tác tạo giá trị.
Không gắn một palette xanh, số props, kiểu slab hay mật độ chi tiết cho tất cả yêu cầu.

Định nghĩa phần cố định của bộ hình: góc nhìn, tỷ lệ nét, ánh sáng, vai trò màu, padding và crop.
Phần thay đổi: subject, hành động và chi tiết truyền tải ý nghĩa riêng. Thử một hình đại diện và một
ca khó về tỷ lệ/nền trước khi nhân rộng; bản sau khác câu chuyện, không chỉ đổi màu hoặc xếp lại props.
Ở kích thước thật, chủ thể phải đọc trước chi tiết. Zoom lớn để tìm lỗi, không dùng zoom lớn để biện hộ
cho chi tiết làm hình nhỏ khó hiểu. Kiểm alpha thực nếu đầu ra cần trong suốt, không chỉ nền caro vẽ sẵn.

## 3. Hình giải thích từ mô hình

Viết một câu: vật thể nào thay cho khái niệm nào, điều gì chuyển động và chuyển động đó có nghĩa gì.
Ví dụ cache có thể dùng cơ chế khóa khi khóa khớp; nói rõ đâu là phép ví von, đâu là hành vi thật.
Nếu metaphor khiến người đọc suy ra sai thứ tự, lực, số lượng hoặc quan hệ nhân quả, đổi metaphor
hoặc dùng diagram. Không cần biến mọi khái niệm thành máy cơ khí dày đặc.

Tách model/state khỏi renderer khi phù hợp: input → trạng thái → geometry/readout/caption cùng một
snapshot. Dùng số và đơn vị có nguồn, ghi minh họa nếu là dữ liệu giả định; tránh gauge chạy trễ khiến
nhãn giai đoạn và con số mâu thuẫn. Lập danh sách phần có chức năng, giữ chi tiết giúp hiểu cấu trúc.
Phần tĩnh precompute/reuse; chỉ cập nhật transform hoặc geometry thực sự đổi, tránh dựng cả cây mỗi frame.
Control có tên, bàn phím, focus và reset nếu áp dụng; nội dung vẫn hiểu khi không dùng motion.

## 4. Hình học và che khuất

Với isometric/2.5D, đặt mọi điểm trong cùng hệ world và dùng một phép chiếu/camera nhất quán.
Chọn góc để thấy cơ chế cần giải thích, fit cả phần cao và biên chuyển động vào khung; không crop mất
endpoint để tăng mật độ. Đặt chữ/chi tiết trên mặt bằng face transform, tránh dán phẳng lên mặt nghiêng.

- Sắp phần xa trước, gần sau theo hình học; nhóm đi cả trước lẫn sau vật khác cần split hoặc depth xử lý đúng.
- Với chuyển động, kiểm thứ tự ở đầu/cuối và lúc giao nhau; thứ tự tĩnh đúng không chứng minh cả hành trình.
- Dây/ống có điểm vào ra, đi qua khe có thật; sửa geometry khi xuyên vật thay vì che bằng bias/layer.
- Dùng bóng tiếp xúc và hướng sáng nhất quán khi style cần chiều sâu; silhouette phân biệt rõ hoặc overlap rõ.
- Gắn texture, seam và chi tiết vào mặt; kiểm đường cụt, khe trắng, tangent và clip boundary ở zoom lớn.
- So theo screen space sau chiếu: hai vật cách xa trong world vẫn có thể chồng kín nhau trên hình.

Số mặt/parts và hệ shading theo mục tiêu/runtime. Không nhập kit hoặc audit upstream làm dependency mặc định;
kiểm hình học và bản render bằng công cụ dự án thực sự có. Khi dùng component thư viện, đọc đúng version,
API/theme, nguồn, license, bundle và lifecycle; demo chạy không chứng minh package phù hợp production.

## 5. Scene 3D và vòng so sánh

Chỉ mở nhánh này khi đầu ra cần scene/độ sâu hoặc có runtime tương ứng. Với sản phẩm có sẵn, capture
hiện trạng làm baseline. Target dùng brief, reference được phép hoặc bản dựng định hướng; ảnh target
phải mô tả kết quả có thể render trong engine/camera/thiết bị đích, không hứa khớp concept art vô điều kiện.
Không cần nối dịch vụ tạo ảnh mới nếu target bằng sketch hoặc specification đã đủ rõ.

1. Chốt camera, tỷ lệ/viewport, scene state, nguồn sáng chính, material và nội dung được phép thay đổi.
2. Dựng blockout silhouette/composition trước; render thật để so camera, scale và vị trí chủ thể.
3. So tiếp lighting/exposure, màu và shadow; sau đó material/texture, cuối cùng chi tiết cục bộ.
4. Mỗi vòng lưu target + capture thực cùng điều kiện + lệch cụ thể + thay đổi cần sửa; không dùng score
   cảm tính làm bằng chứng hoàn tất. Chỉnh nguyên nhân lớn trước, không che camera sai bằng texture.
5. Kiểm runtime sau thay đổi tốn tài nguyên: tải asset, frame time, memory và fallback theo ngân sách
   dự án. Tối ưu xong so lại ảnh; snapshot giống chưa chứng minh sản phẩm hoạt động hoặc đủ nhanh.

Dừng theo tiêu chí hoàn thành/budget hiện có; vấn đề không tiến triển thì xem lại camera, asset hay cách
dựng thay vì lặp chỉnh vi mô. Không mở vòng vô hạn, thêm reviewer hoặc ưu tiên giống ảnh hơn chức năng.
Luật performance ở [performance-web-vitals.md](../07-frontend/performance-web-vitals.md) và budget runtime.

## 6. Tích hợp và kiểm chứng

Đặt asset trong layout thật, kiểm crop, vùng chữ, theme/nền, scaling và kích thước tải. Với SVG inline,
prefix ID cho mỗi instance; với canvas/WebGL, có nội dung thay thế và trạng thái khi runtime không có.
Hình thông tin cần alt/caption theo [accessibility.md](accessibility.md); complex figure cần bản mô tả
quan hệ/cơ chế đầy đủ. Hình trang trí không tạo tiếng đọc thừa; control cần semantics riêng.

Với hình động, đọc [interaction-motion-workflow.md](interaction-motion-workflow.md): reduced motion,
pause khi không cần vẽ, cleanup listener/frame/resource khi unmount và kiểm tương tác thực.
Chọn static fallback đọc được; không coi `aria-hidden` là giải pháp cho toàn bộ scene tương tác.
Inspect export và hình nhúng ở kích thước đích; dùng `/ui-verify` khi nằm trong sản phẩm.

## 7. Bàn giao

Bàn giao asset nguồn và export, cách dùng/crop/theme, ý nghĩa, alt/caption, model/state nếu có và quyền
nguồn đã xác minh. Ghi vòng sửa có tác động, bằng chứng render/runtime cùng phần chưa kiểm.
**Pass / Fail / Not tested / N/A** theo từng mặt; chưa chạy engine thì không tuyên bố frame rate,
chưa mở export thì không tuyên bố chất lượng file. Giữ các biến thể có ích theo quy ước phiên bản dự án.

## 8. Nguồn chọn lọc

Xác minh 2026-12-08; nội dung được diễn giải, không nhập scripts, scene, assets hoặc dataset.

- Ryan, `anatomy`, MIT © 2026; [commit 1482e8469b0a9e0d8cc18ea2740a01423d29ae80](https://github.com/wheresryan22/anatomy/tree/1482e8469b0a9e0d8cc18ea2740a01423d29ae80): `SKILL.md`, `references/craft.md`, `references/verify.md`, `LICENSE`.
  Nhận model chung, projection/occlusion và kiểm junction; bỏ quota parts, style cứng, script/gate bắt buộc.
- Ryan, `anatomy-figures`, MIT © 2026; [commit d4590e39369d813cd98450f6f6407634a25ad85a](https://github.com/wheresryan22/anatomy-figures/tree/d4590e39369d813cd98450f6f6407634a25ad85a): `README.md`, `package.json`, `LICENSE`, `dist/index.d.ts`, `dist/types.d.ts`, `dist/easing.js`, `dist/element/easing.js`.
  Đọc thêm `dist/chunks/chunk-X7CYD6UA.js` (wrapper React) và `chunk-Y747DWCS.js` cùng thư mục (projection/geometry).
  Tham khảo integration/theme/entry riêng; tree có bản phân phối dist, không có src/test/CI; không mặc định thêm dependency.
- MengTo, `Skills`, MIT © 2026; [commit ce62413effcfca620acaa36b983bb97732c562b8](https://github.com/MengTo/Skills/tree/ce62413effcfca620acaa36b983bb97732c562b8): `agent-skills/illustration/illustration-isometric-mono/SKILL.md`, `agent-skills/codex/generate-reference-inspired-brand-worlds/SKILL.md`, `LICENSE`.
  Nhận ngôn ngữ bộ hình và projection/face placement; bỏ palette/kit cố định và phần trăm giống ảnh giả định.
- Anshu Chimala, `dream-loop`, MIT © 2026; [commit 9bddb901f7d071cfefdd21e264267c757177a9df](https://github.com/achimala/dream-loop/tree/9bddb901f7d071cfefdd21e264267c757177a9df): `SKILL.md`, `references/pro-mode/workflow.md`, `LICENSE`. Nhận target→render→compare; bỏ routing thuê bao, ép dịch vụ, score/gate và vòng vô hạn.
