---
name: ui-material3
description: Thiết kế và triển khai giao diện Material Design 3, Material You hoặc Jetpack Compose Material3; chọn component M3, semantic color roles, dynamic color, adaptive navigation và list-detail/supporting pane. Dùng khi dự án chọn M3, cần Material3 theming, M3 Expressive hay /ui-material3.
argument-hint: "<màn hình hoặc component M3> [build|theme|adapt|components|review]"
---

# /ui-material3 — Material 3 theo tác vụ và nền tảng

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/material3-interface-workflow.md` theo phần việc được giao.
Áp dụng khi dự án đã chọn Material 3; ngưỡng token, responsive và tiếp cận ở module gốc/blueprint.

## 1. Xác định implementation và tác vụ

1. Đọc platform, thư viện/version, theme, navigation, design system và phạm vi màn hình hiện có.
   Phân biệt Compose Material3, web component library và bản thiết kế; không mặc định chúng có cùng API.
   Xác minh API experimental, target và khả năng hỗ trợ bằng docs chính chủ đúng phiên bản.
2. Xác định mục tiêu, hành động chính, nội dung, destination và state cần có của luồng.
   Tự quyết trong scope; giữ quyền và mốc duyệt hiện hành, không thêm vòng chấm điểm/approval bắt buộc.
   Dùng `/ux-flow` nếu vấn đề cần giải quyết là cả hành trình thay vì lựa chọn component M3.

## 2. Chọn component theo hành vi

3. Phân biệt action, navigation, selection, input và feedback trước khi chọn component/variant.
   Ghi tác động tức thì hay chờ submit; dùng switch, checkbox, radio, chip hoặc button theo contract thật.
   Không biến card/chip thành mọi loại control hoặc tạo giao diện chỉ giống Material về hình dáng.
4. Dùng primitive của implementation đã chọn; giữ label, value, selected/disabled/busy/error và focus.
   Chọn modal, sheet, inline error hoặc snackbar theo khả năng tiếp tục/khôi phục tác vụ.
   Không đổi component nếu làm thay đổi dữ liệu gửi, thời điểm commit hoặc cách hủy ngoài ý định.

## 3. Theme và cấu trúc thích ứng

5. Map semantic color roles và cặp foreground/background đúng mục đích; dùng typography/shape/elevation có sẵn.
   Kiểm light/dark, dynamic color khi được hỗ trợ và fallback brand khi không có nguồn dynamic.
   Không coi màu sinh tự động là bằng chứng contrast đạt; dùng `/ui-system` cho mapping/migration sâu.
6. Chọn navigation và canonical layout theo không gian cửa sổ, nội dung và input đang có.
   Với list-detail/supporting pane, kiểm lúc gộp/tách pane, Back, selected item, scroll và draft.
   Phân biệt dp/sp của native với CSS px của web; dùng ngưỡng/size class của phiên bản và dự án.
7. Xử lý insets/keyboard, cửa sổ nhỏ, split-screen và vùng bị che khi có liên quan.
   Không gắn layout cố định vào nhãn phone/tablet hoặc kéo giãn một cột để lấp đầy màn hình rộng.
8. Chỉ dùng M3 Expressive ở điểm giúp phân cấp/feedback; giữ khả năng đọc và mật độ phù hợp tác vụ.
   Đọc `/ui-motion` cho lifecycle/reduced motion; không sao chép duration/shape preset lên mọi màn hình.

## 4. Kiểm chứng và bàn giao

9. Kiểm semantic control, focus, screen reader, text scaling và contrast theo chuẩn của dự án.
   Đọc `<FW>/06-design-ux/accessibility.md` và `<FW>/06-design-ux/ui-states-and-feedback.md`.
   Với web, kiểm keyboard/browser; với Android, kiểm TalkBack, Back và cửa sổ trên runtime phù hợp.
10. Chạy lint/build/test liên quan có sẵn; so cùng theme, dữ liệu và state trước/sau.
    Kiểm ranh giới đổi layout và component state bị tác động; không mở rộng test khi đã đủ bằng chứng.
11. Bàn giao quyết định component/role/layout, hành vi giữ hoặc đổi có chủ đích và phần còn thiếu.
    Ghi lệnh, phiên bản/runtime và **Pass / Fail / Not tested / N/A**; chưa chạy nền tảng thì **Not tested**.
    Screenshot đẹp hoặc dependency mang tên Material3 không chứng minh semantics, tiếp cận hay adaptive đạt.
