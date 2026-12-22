---
name: ui-illustration
description: Tạo và tích hợp minh họa giao diện, bộ hình onboarding/empty state, isometric SVG, hình giải thích cơ chế tương tác hoặc scene 3D theo target khả thi. Dùng khi người dùng nói "minh họa sản phẩm", "bộ illustration", "hình isometric", "interactive explainer", "dựng scene theo ảnh mục tiêu" hay /ui-illustration.
argument-hint: "<vị trí, thông điệp hoặc scene> [asset|series|explain|isometric|scene]"
---

# /ui-illustration — minh họa đúng mục đích và ngữ cảnh sản phẩm

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/interface-illustration-workflow.md`; chỉ mở nhánh tương tác/3D khi cần.
Quan hệ/trạng thái chính xác dùng `/ui-diagram`; dữ liệu định lượng dùng `/ui-data-viz`.
Logo/identity dùng `/brand-identity`; ngưỡng kỹ thuật và quyền tiếp tục theo dự án.

## 1. Brief và ngôn ngữ bộ hình

1. Đọc UI, copy, brand và asset hiện có; ghi thông điệp, nơi dùng, cỡ/crop, nền/theme,
   format sửa được và mức tương tác. Phân biệt trang trí, thông tin và control.
2. Chọn kỹ thuật theo mục tiêu: line/flat, textured, isometric hoặc scene; dùng công cụ của host
   cho nhiệm vụ tạo/sửa ảnh và pipeline dự án cho SVG/code/scene. Không ép cài kit hay dịch vụ mới.
3. Tách reference thành shape, nét, màu vai trò, texture, ánh sáng và khoảng trống; giữ brand.
   Xác minh quyền nguồn theo `<FW>/16-compliance-privacy/licensing-and-ip.md`, không nhập assets mẫu.
   Bộ hình giữ ngữ pháp chung nhưng có subject/hành động riêng; thử ca đại diện trước khi nhân rộng.

## 2. Hình giải thích và hình học

4. Với explainer, viết một câu ánh xạ cơ chế vật thể→khái niệm, nêu giới hạn phép ví von.
   Dùng cùng model/state cho geometry, motion, readout và caption; số/đơn vị phải có căn cứ.
   Nếu metaphor gây hiểu sai quan hệ, đổi cách diễn đạt hoặc chuyển sang diagram.
5. Với isometric/2.5D, dùng một hệ world/projection, camera thấy cơ chế chính và vùng chuyển động.
   Kiểm screen-space overlap, painter order; split phần đi trước/sau vật khác hoặc xử lý depth đúng.
   Dây/ống gắn vào endpoint thật; sửa geometry khi xuyên vật, không che lỗi bằng bias/layer.
6. Giữ chi tiết có chức năng, nét/bóng/ánh sáng nhất quán; kiểm silhouette ở kích thước dùng thật.
   Phần tĩnh reuse; chỉ cập nhật transform/geometry đổi. Không áp quota parts hoặc style xanh cố định.

## 3. Scene và vòng so sánh có điều kiện

7. Khi cần scene/3D, lấy capture hiện trạng làm baseline nếu có sản phẩm. Ghi target có thể render,
   camera/viewport/state, material/lighting và budget; target không phải bằng chứng bản chạy.
8. Render blockout rồi so composition/camera, tiếp theo lighting, material và chi tiết.
   Mỗi vòng lưu capture thực cùng điều kiện và lệch cụ thể; sửa nguyên nhân lớn trước.
   Kiểm runtime theo budget dự án, so ảnh lại sau tối ưu; dừng theo tiêu chí/budget hiện hành.
   Không mở vòng vô hạn, thêm reviewer hay đổi chức năng chỉ để giống target.

## 4. Tích hợp và kiểm chứng

9. Đặt vào layout thật; kiểm crop, vùng chữ, scaling, alpha, theme và tải asset.
   Đọc `<FW>/06-design-ux/accessibility.md`; alt/caption theo vai trò, complex figure có mô tả đủ nghĩa.
   SVG nhiều instance dùng ID riêng; canvas/WebGL cần nội dung/fallback phù hợp khi không chạy được.
10. Với hình động đọc `<FW>/06-design-ux/interaction-motion-workflow.md`: keyboard/focus,
    reduced motion, pause/cleanup và fallback tĩnh. Dùng `/ui-verify` khi nhúng sản phẩm.
11. Bàn giao nguồn/export, hướng dẫn dùng, nguồn/rights, model nếu có và bằng chứng đã thử.
    Ghi **Pass / Fail / Not tested / N/A**; chưa render hoặc chưa chạy engine thì không báo đã kiểm
    thị giác/frame rate. Giữ scope, quyền và mốc duyệt đã có, không thêm checkpoint mặc định.
