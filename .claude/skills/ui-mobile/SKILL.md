---
name: ui-mobile
description: Sửa trải nghiệm mobile web/PWA và React Native/Expo — viewport, bàn phím che input, safe area, touch/pointer, scroll/sheet, Back, app lifecycle và hiệu năng trên thiết bị. Dùng khi UI đúng trên desktop nhưng lỗi điện thoại, cần native feel cho mobile hoặc /ui-mobile.
argument-hint: "<màn hình hoặc lỗi mobile> [web|pwa|react-native|expo]"
---

# /ui-mobile — tương tác phù hợp điện thoại và môi trường chạy

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/mobile-interface-workflow.md`; chỉ nạp nhánh web/PWA hoặc React Native/Expo cần dùng.
Với SwiftUI hoặc Material 3 chuyên biệt, phối hợp `/ui-swiftui` hoặc `/ui-material3` theo stack thực tế.

## 1. Tái hiện và nhận diện nền tảng

1. Đọc manifest, router, layout shell, input/scroll/gesture code, target và support matrix của dự án.
   Ghi OS/browser hoặc SDK/native runtime, chế độ browser/PWA, kích thước và các bước gây lỗi.
   Phân biệt lỗi viewport, keyboard, input, lifecycle và performance trước khi chọn kỹ thuật sửa.
2. Kiểm công cụ/thiết bị đang có; dùng bằng chứng người dùng cung cấp cùng source để thu hẹp nguyên nhân.
   Emulation/simulator/device là các lớp bằng chứng riêng; không gọi đã kiểm điện thoại khi chỉ resize desktop.
   Tiếp tục phần có thể thực hiện, giữ quyền/mốc duyệt hiện hành; không tự cài SDK hay thư viện mặc định.

## 2. Nhánh mobile web và PWA

3. Chọn layout/visual viewport và vh/svh/dvh theo tác vụ; kiểm lại khi browser chrome/keyboard thay đổi.
   Đừng coi dvh là cách sửa mọi lỗi keyboard; theo khả năng browser và support matrix đã chọn.
   Đặt safe-area inset ở nơi sở hữu cạnh đó, giữ CTA/input nhìn thấy và tránh padding bị cộng hai lần.
4. Dùng capability query cho hover/pointer; touch và chuột có thể cùng tồn tại trên một thiết bị.
   Giữ focus-visible, pinch zoom và text selection ở nội dung; chỉ sửa tap highlight khi có feedback thay thế.
   Pointer-down phục vụ phản hồi nhấn; hành động commit vẫn theo control semantic/click và có thể hủy.
5. Xác định phần tử sở hữu scroll và gesture; dùng touch-action/overscroll-behavior ở phạm vi cần thiết.
   Giữ cuộn trang, zoom và lối thao tác thay thế; xử lý pointercancel, mất capture và gesture bị ngắt.
   Không chặn touchmove toàn trang hoặc tắt zoom để che lỗi input/layout.
6. Kiểm inputmode/type/autocomplete/enterkeyhint theo loại dữ liệu, IME và validation hiện có.
   Sau lỗi/submit hoặc mở keyboard, focus và vùng nhập phải tiếp tục dùng được; không đổi payload để sửa UI.

## 3. Nhánh React Native và Expo

7. Đọc SDK, router/navigation, architecture và thư viện gesture/motion đang dùng trước khi chọn API.
   Dùng cơ chế safe area/keyboard của stack; kiểm provider, navigator và screen đang xử lý inset nào.
   Giữ text scaling và semantics accessibility của native; không chép CSS/DOM fixes sang native.
8. Ưu tiên navigation, back, sheet và refresh có sẵn khi đáp ứng task; giữ lựa chọn/draft qua interruption.
   Kiểm background/foreground, keyboard và deep link liên quan; request hoặc gesture cũ không commit sai state.
9. Với motion/gesture, dùng `/ui-motion` cho mục đích, hủy, interruption và reduced motion.
   Chọn native driver/worklet hoặc cơ chế hiện có theo thuộc tính được hỗ trợ; không mặc định thêm Reanimated.
   Đo JS/UI thread khi có giật; tránh setState mỗi frame và tác vụ nặng trên đường tương tác.

## 4. Kiểm chứng và bàn giao

10. Kiểm ca tái hiện trên runtime liên quan: input cuối màn, keyboard mở/đóng, cuộn chạm biên, xoay/resize.
    Chọn theme, text scale, screen reader và input kết hợp theo diff; ngưỡng ở `<FW>/06-design-ux/accessibility.md`.
    Hiệu năng native cần build phù hợp để đo; số từ dev mode hoặc desktop không thay bằng chứng thiết bị.
11. Bàn giao nguyên nhân, phạm vi sửa, hành vi còn giữ, môi trường đã kiểm và khoảng trống còn lại.
    Ghi lệnh/runtime, exit code khi có và **Pass / Fail / Not tested / N/A** theo từng tình huống.
    Chưa chạy hardware thì hành vi phụ thuộc thiết bị **Not tested**; không tạo kết luận đo lường từ cảm giác.
