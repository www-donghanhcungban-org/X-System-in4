---
name: brand-identity
description: Phát triển hoặc mở rộng logo, wordmark, lockup, bộ nhận diện và brand guidelines theo thương hiệu và ngữ cảnh sử dụng. Dùng khi người dùng nói "thiết kế logo", "bộ nhận diện", "làm wordmark", "refresh logo", "hệ logo sub-brand", "chuẩn hóa bộ logo xuất" hay /brand-identity.
argument-hint: "<thương hiệu hoặc asset> [create|refresh|family|kit|export]"
---

# /brand-identity — logo và hệ nhận diện dùng được trong sản phẩm

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/brand-identity-workflow.md` theo việc tạo mới, mở rộng hoặc xuất asset.
Chuẩn hóa UI token/component dùng `/ui-system`; bộ minh họa dùng `/ui-illustration`.
Giữ quyền, scope và mốc duyệt của dự án; không thêm checkpoint hay lượt hỏi mặc định.

## 1. Brief và nguồn

1. Đọc tên chính xác, sản phẩm, người dùng, lời hứa thương hiệu và asset có thẩm quyền.
   Xác định create/refresh/sub-brand/export/integrate, phần được đổi và brand equity cần giữ.
2. Ghi nơi dùng, kích thước/nền, format sửa được và giới hạn sản xuất. Nếu chỉ tích hợp logo,
   giữ hình/tỷ lệ; không diễn giải thành quyền redesign. Không phát minh tagline hoặc thành tích.
3. Đối chiếu nguồn chính chủ trong ngành; ghi quan sát và ngày. Kiểm quyền asset/font theo
   `<FW>/16-compliance-privacy/licensing-and-ip.md`; thư viện logo tham khảo không thành assets dự án.

## 2. Ý tưởng và cấu trúc hình

4. Chuyển brief thành tiêu chí kiểm; mỗi hướng có ý tưởng một câu, loại mark và lý do phù hợp.
   Số hướng theo nhiệm vụ; so hướng khác ý nghĩa/hình thức, không gọi các bản đổi màu là concept riêng.
   Dùng công cụ host/dự án hỗ trợ; concept sinh ảnh tách khỏi vector/wordmark đã kiểm sản xuất.
5. Thử silhouette/khoảng âm đơn sắc; dựng geometry rồi sửa quang học theo bản render.
   Kiểm kerning, counter, dấu và tên đọc đúng; cân symbol/wordmark bằng mắt ở cỡ dùng thật.
   Làm small-size variant khi cần, không ép cùng viewBox, số màu/font hoặc tỉ lệ cho mọi brand.
6. Với reference/family, giữ quy tắc màu/scale/texture có ích; phát triển subject/motif riêng.
   Không sao chép dấu hiệu thương hiệu đặc trưng hoặc coi điểm similarity là bảo đảm khác biệt.

## 3. Kiểm ngữ cảnh và mở rộng hệ thống

7. So mark phẳng, reversed, nhỏ và lockup trong nơi dùng thực; kiểm sliver, nét hở, khoảng âm,
   đọc nhầm, alpha/crop. So các concept cùng cỡ/mức hoàn thiện; mockup không thay thử mark độc lập.
8. Xây kit trong scope: variants, clear space/minimum size có căn cứ, màu theo môi trường,
   font/role/fallback, graphic language và ví dụ dùng sai. Family nêu phần neo và biến số.
   Mở motion identity khi cần theo `<FW>/06-design-ux/interaction-motion-workflow.md`.
9. Đưa identity vào UI qua `<FW>/06-design-ux/design-system-and-tokens.md` và
   `<FW>/06-design-ux/accessibility.md`; màu brand chưa đủ chứng minh text/control đạt yêu cầu.
   Cập nhật nguồn authoritative, không dựng token registry song song.

## 4. Sản xuất và bàn giao

10. Giữ nguồn text/font/vector sửa được; outline một bản xuất khi portability và quyền font cho phép.
    Xuất định dạng consumer cần, mở file đích kiểm font/màu/scale/alpha; không suy CMYK/Pantone từ HEX.
    Accessible name của logo trong UI theo chức năng và ngữ cảnh, tránh đọc trùng label.
11. Bàn giao rationale, source, variants/exports, guide và kết quả **Pass / Fail / Not tested / N/A**.
    Ghi kiểm thực đã chạy, nguồn/rights đã xem và phần chưa biết; chưa mở export không gọi đã nghiệm thu.
    Không tự khẳng định độc quyền/đăng ký nhãn hiệu hoặc thêm ký hiệu đăng ký khi chưa có căn cứ.
