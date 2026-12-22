---
name: ui-swiftui
description: Xây hoặc sửa giao diện SwiftUI trên iOS, iPadOS và macOS; xử lý state ownership, identity của List/ForEach, NavigationStack/NavigationSplitView, sheet, Dynamic Type, VoiceOver và bố cục cửa sổ thích ứng. Dùng khi triển khai hoặc rà mã SwiftUI, lỗi UI native Apple hay /ui-swiftui.
argument-hint: "<view hoặc luồng SwiftUI> [build|state|navigation|adapt|accessibility|review]"
---

# /ui-swiftui — giao diện Apple có state và hành vi đúng

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/swiftui-interface-workflow.md` theo view/luồng được giao.
Đọc profile mobile của dự án và module tiếp cận khi áp dụng; giữ ngưỡng tại nhà gốc.

## 1. Đọc dự án và chọn API phù hợp

1. Đọc deployment target, SDK/Xcode/Swift thực tế, cấu hình concurrency và các platform được hỗ trợ.
   Đối chiếu tài liệu chính chủ theo phiên bản trước khi dùng API mới hoặc kết luận deprecated.
   Không tự nâng target/toolchain hay chuyển toàn bộ kiến trúc state để đáp ứng một sửa UI cục bộ.
2. Đọc view, model, navigation, persistence, theme và callsite; xác định kết quả người dùng cần đạt.
   Chọn phần việc và case khó từ diff: chỉnh sửa item, nhiều cửa sổ, sheet hoặc danh sách thay đổi.
   Giữ quyền/mốc duyệt hiện hành; dùng công cụ build/simulator có sẵn, không giả định đã có máy Apple.

## 2. Làm rõ state, identity và lifecycle

3. Tìm owner của từng giá trị; phân biệt dữ liệu nghiệp vụ, state tạm của view và state riêng từng scene.
   Chọn State/Binding/Bindable hoặc ObservableObject family theo model và target đang dùng.
   Không tạo bản sao state để đồng bộ qua nhiều onChange; binding phải giữ thời điểm commit và side effect.
4. Kiểm identity của ForEach/List/Table qua insert, reorder, filter và sửa nội dung.
   Dùng ID ổn định của entity; không tạo UUID trong body hay dùng vị trí làm ID cho tập có thể thay đổi.
   Đừng đổi identity để ép refresh nếu việc đó làm mất focus, selection hoặc state đang nhập.
5. Với tác vụ bất đồng bộ, kiểm loading/error, cancellation, kết quả cũ và khi view xuất hiện lại.
   Giữ UI mutation theo actor isolation của dự án; không chạy việc nặng trong body hoặc lặp mỗi render.

## 3. Navigation, layout và tiếp cận

6. Dùng navigation/presentation có sẵn phù hợp target; để path/selection và item được trình bày có owner rõ.
   Kiểm back/dismiss, deep link, tab độc lập và giữ draft; không vừa dùng Boolean vừa item có thể lệch nhau.
   Một route có một nơi phân giải trong stack; tránh đăng ký destination cạnh tranh cho cùng kiểu dữ liệu.
7. Bố trí theo container/cửa sổ thực, nội dung và Dynamic Type; không suy layout từ tên thiết bị.
   Đọc safe area/keyboard từ nền tảng; tránh cộng inset hai lần hoặc dùng frame cố định làm cắt text.
   Khi đổi số pane, giữ selection, scroll và công việc đang làm theo yêu cầu luồng.
8. Dùng control semantic cho hành động; icon có tên theo mục đích, hình trang trí không đọc thừa.
   Kiểm VoiceOver grouping/order, keyboard khi phù hợp, nội dung dài/RTL và settings tiếp cận liên quan.
   Dùng `/ui-motion` cho mục đích/lifecycle chuyển động; áp reduced motion theo API của target.

## 4. Kiểm chứng đúng môi trường

9. Chạy build và kiểm liên quan bằng scheme/destination của dự án khi môi trường cho phép.
   Preview chứng minh cấu hình preview đó; build xanh không chứng minh navigation, VoiceOver hoặc hiệu năng.
   Dùng simulator/device phù hợp cho lỗi keyboard, rotation, background/foreground và tương tác bị sửa.
10. Chỉ profile sâu khi đã có dấu hiệu chậm; đo view updates, task hoặc list theo tình huống tái hiện.
    Sửa nguyên nhân đã đo; không bọc mọi view bằng cache, AnyView hay mô hình state mới để tối ưu suy đoán.
11. Bàn giao file/behavior đã đổi, target/API đã xác minh và bằng chứng cho case bị ảnh hưởng.
    Ghi lệnh, scheme/destination, exit code và **Pass / Fail / Not tested / N/A**.
    Thiếu toolchain/simulator/device thì phần tương ứng **Not tested**, không báo đã chạy từ source inspection.
