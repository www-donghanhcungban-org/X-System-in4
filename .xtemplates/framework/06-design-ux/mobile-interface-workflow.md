---
title: Tương tác mobile web và React Native theo môi trường
kind: method
updated: 2026-12-08
---

# Tương tác mobile web và React Native theo môi trường

> Phương pháp cho `/ui-mobile`: xử lý viewport, keyboard, safe area, input, scroll và lifecycle bằng
> kỹ thuật của runtime thực. Chọn nhánh web/PWA hoặc React Native/Expo; bằng chứng desktop không thay thiết bị.

**Mục lục:** [Tái hiện](#1-tái-hiện-và-phân-loại) · [Viewport web](#2-mobile-web-viewport-keyboard-và-safe-area) ·
[Input web](#3-mobile-web-pointer-scroll-và-form) · [Native](#4-react-native-và-expo) ·
[Motion](#5-motion-gesture-và-hiệu-năng-native) · [Kiểm chứng](#6-ma-trận-kiểm-theo-rủi-ro) ·
[Nguồn](#7-nguồn-chọn-lọc).

## 1. Tái hiện và phân loại

Đọc manifest, router, app shell, input/scroll/gesture implementation và support matrix. Ghi bước tái hiện,
OS/browser hoặc SDK/native runtime, browser/PWA standalone, viewport/window, keyboard và input đang dùng.
Xác định lỗi thuộc layout viewport, focus/keyboard, gesture ownership, navigation/lifecycle hay performance.
Đừng thêm animation khi vấn đề là vùng bấm bị che hoặc sự kiện commit phát sai thời điểm.

Kiểm công cụ/thiết bị thực sự có; dùng ảnh/video/source người dùng cung cấp để thu hẹp giả thuyết.
Thiếu hardware thì vẫn sửa và kiểm phần có thể làm, ghi **Not tested** cho hành vi phụ thuộc hardware.
Giữ quyền/mốc duyệt của dự án; không cài native SDK, MCP hoặc dependency chỉ để thỏa checklist của nguồn ngoài.
Với SwiftUI dùng [swiftui-interface-workflow.md](swiftui-interface-workflow.md); với M3 dùng
[material3-interface-workflow.md](material3-interface-workflow.md) khi cần kỹ thuật riêng của stack đó.

## 2. Mobile web: viewport, keyboard và safe area

Phân biệt layout viewport với visual viewport đang nhìn thấy. Browser chrome, zoom và keyboard có thể
tác động khác nhau tùy trình duyệt/cấu hình. Chọn `svh` cho vùng cần ổn định theo viewport nhỏ, `dvh` cho
vùng cần theo viewport động khi phù hợp; giữ fallback theo support matrix. `dvh` không tự chứng minh
keyboard đã resize layout, và fixed footer có thể vẫn bị che. Kiểm browser thực, không sửa theo tên thiết bị.

| Triệu chứng | Đọc/đo trước | Cách sửa theo nguyên nhân |
|---|---|---|
| CTA dưới browser chrome | Computed height, scroll owner và viewport units | Chọn unit/flow phù hợp, giữ content overflow dùng được |
| Keyboard che input/submit | Visual/layout viewport, focus và scroll container | Để vùng nhập cuộn tới được; xử lý keyboard API khi browser hỗ trợ |
| Footer nhảy khi kéo trang | Resize từ chrome, position và vùng chứa | Chọn phần cần ổn định hoặc theo viewport động có chủ đích |
| Content dưới notch/system edge | Meta viewport, env inset và padding hiện tại | Áp inset đúng cạnh/owner, không cộng lặp |
| Mở input khiến zoom bất ngờ | Font render thực, browser và scale | Sửa typography/input theo nguyên nhân, giữ quyền zoom của người dùng |

`viewport-fit=cover` và `env(safe-area-inset-*)` chỉ dùng khi layout cần vẽ tới cạnh và support phù hợp.
Phân biệt vùng nền edge-to-edge với vùng nội dung cần tránh; không rải cùng inset lên root, screen và footer.
Nếu dùng VisualViewport/VirtualKeyboard/interactive-widget, kiểm hỗ trợ, fallback và listener cleanup;
không coi keyboard inset env là có mặt trên mọi browser hoặc cộng cả inset và offset của cùng keyboard.

Kiểm lúc focus input gần đáy, đổi orientation, mở/đóng keyboard và trở lại trang. Vị trí cuộn, focus và
submit vẫn tới được; input zoom không giải bằng `maximum-scale=1` hoặc `user-scalable=no`.

## 3. Mobile web: pointer, scroll và form

Input capabilities có thể kết hợp: điện thoại có chuột, tablet có trackpad, laptop có touch. Dùng media
query hover/pointer theo tính năng cần chỉnh, giữ focus-visible và đường keyboard. Không dùng user-agent
hoặc width để suy thiết bị có/không hover; primary pointer cũng không mô tả mọi input gắn thêm.

Feedback nhấn có thể bắt đầu ở pointer-down; action nghiệp vụ của button/link vẫn theo semantics click
và đường keyboard. Người dùng kéo ra ngoài hoặc gesture bị cancel không vô tình commit. Không thay click
bằng pointerdown cho mọi hành động chỉ để tạo cảm giác nhanh. Tắt tap highlight chỉ khi feedback thay thế
đã hoạt động; `user-select: none` chỉ cho vùng điều khiển cần thiết, không áp lên nội dung đọc/copy.

Xác định scroll owner, vùng bắt gesture và browser behavior cần giữ. `touch-action` khai ý định trước
khi gesture bắt đầu; browser có thể phát pointercancel khi nhận thao tác. Ví dụ, custom horizontal drag
trong trang cuộn dọc cần giữ vertical pan và pinch zoom phù hợp; carousel cuộn native có thể không cần
custom gesture. Chọn giá trị từ contract, không chép một `pan-*` cho mọi carousel.

`overscroll-behavior` giới hạn scroll chaining khi lỗi đúng ở boundary; cân nhắc pull-to-refresh và cách
thoát sheet trước khi áp root. Không chặn touchmove toàn trang để chữa xung đột. Dọn pointer capture,
listener và state sau cancel/lost capture/unmount; quy trình gesture sâu ở
[interaction-motion-workflow.md](interaction-motion-workflow.md).

Với form, chọn type/inputmode/autocomplete/enterkeyhint theo dữ liệu, keyboard và privacy hiện hành.
Keyboard số không thay validation; decimal, dấu âm, locale và IME cần contract dữ liệu đúng. Kiểm focus
sau lỗi/submit và text đang composition; không submit sớm hoặc cắt input để vừa layout. Giữ luật ở
[forms-and-validation.md](../07-frontend/forms-and-validation.md) và [accessibility.md](accessibility.md).

## 4. React Native và Expo

Đọc SDK/RN version, architecture, navigation/router, gesture/motion, provider và native configuration.
Chọn API theo tài liệu đúng version; component native không nhận CSS/DOM fix. Khi cần dependency cho
tác vụ đã giao, theo quy trình và version resolver của dự án; không tự thêm cả bộ thư viện từ một recipe.

| Mặt platform | Điều cần đọc | Quyết định/kiểm cụ thể |
|---|---|---|
| Safe area | Navigator, provider, screen và edges đã xử lý | Một owner mỗi inset; không bọc thêm provider/padding mù quáng |
| Keyboard | Resize/pan config, avoidance component, scroll/input hierarchy | Input cuối và CTA còn dùng được, không offset hai lần |
| Navigation/Back | Stack/tab/sheet và platform behavior hiện có | Dismiss/back/deep link giữ task và không duplicate route |
| App lifecycle | Background/foreground, subscription/request và draft owner | Không resume request cũ thành ghi đè hoặc mất việc đang làm |
| Text/input | Font scaling, native semantics, IME và accessibility props | Label/value/role đúng, text lớn không cắt mất hành động |

Ưu tiên control, native navigation/sheet/refresh có sẵn khi đáp ứng contract. Việc dựng lại chỉ hợp lý
khi nhu cầu cụ thể vượt khả năng hiện có và có cách kiểm tương đương. Haptics là phản hồi bổ sung;
không là dấu hiệu duy nhất và không giả định runtime/thiết bị nào cũng hỗ trợ hoặc luôn phát được.

Với Expo chạy cả web và native, xử lý inset/keyboard riêng theo support của từng target. Docs mới có thể
đổi cách router/provider làm việc; đọc implementation/version đang dùng trước khi thêm provider hoặc API.
Tránh dùng screenshot web của app Expo để khẳng định keyboard, safe area hay accessibility native đã đạt.

## 5. Motion, gesture và hiệu năng native

Dùng [interaction-motion-workflow.md](interaction-motion-workflow.md) cho mục đích, lifecycle, velocity,
interruption và reduced motion; tại đây chọn cơ chế runtime. Dùng animation API/driver/worklet đã có
theo thuộc tính và gesture cần xử lý. Core Animated, native navigation và Reanimated có phạm vi khác nhau;
không mặc định thêm Reanimated hoặc cho rằng transform/opacity hoàn toàn miễn phí.

Không đẩy giá trị gesture liên tục qua React state mỗi frame khi cơ chế hiện có giữ được ở runtime phù hợp.
Chỉ bridge event có ý nghĩa như kết thúc gesture/commit; hủy gesture hoặc unmount phải bỏ completion cũ.
Kiểm JS/UI thread khi có triệu chứng: request/render nặng, list hoặc image decode có thể ảnh hưởng khác nhau.
Đừng kết luận mọi animation phải chạy một thread hoặc mọi layout property đều không thể animate.

Đo native performance trên cấu hình build phù hợp; dev mode thêm overhead. Ghi device/OS/build và scenario,
so trước/sau bằng công cụ sẵn có, dùng budget hiện tại ở [performance-engineering.md](../18-cross-cutting/performance-engineering.md).
Không nhập duration/spring/FPS mặc định từ nguồn ngoài; không tuyên bố release performance bằng kết quả dev.

## 6. Ma trận kiểm theo rủi ro

| Diff hoặc lỗi | Ca cần thử | Bằng chứng cần ghi |
|---|---|---|
| Keyboard/input | Focus ô cuối, IME, submit/error, mở/đóng keyboard | Runtime, focus, vùng nhìn thấy và payload |
| Scroll/sheet | Chạm đầu/cuối, kéo ra ngoài, cancel, nested scroll | Scroll owner và state sau interruption |
| Insets/viewport | Browser/PWA, chrome đổi, rotation/resize, edge thực | Layout/content không che và không double padding |
| Navigation/lifecycle | Back/dismiss, background rồi quay lại, deep link | Route/draft/state sau chuyển tiếp |
| Semantics/performance | Text scale/screen reader hoặc scenario bị giật | Công cụ, cấu hình build và kết quả đã đo |

Chọn hàng phù hợp diff, không chạy mọi thiết bị hoặc mở test mới vô cớ. Ngưỡng và yêu cầu ở blueprint,
[accessibility.md](accessibility.md) và [responsive-and-mobile-first.md](responsive-and-mobile-first.md).
Ghi rõ source inspection, desktop emulation, simulator và hardware là các lớp bằng chứng khác nhau.

Bàn giao nguyên nhân, phạm vi sửa, behavior giữ/đổi có chủ đích, lệnh/runtime/exit code khi có và
**Pass / Fail / Not tested / N/A** theo tình huống. Thiếu device/build phù hợp thì phần phụ thuộc nó
**Not tested**; đề xuất phép kiểm cụ thể còn thiếu thay vì khẳng định trải nghiệm native đã hoàn tất.

## 7. Nguồn chọn lọc

Đọc và đối chiếu ngày **2026-12-08**; viết lại phương pháp, không vendor recipe, preset hoặc thêm dependency.

- **emilkowalski/skills — MIT, SHA `f2a50de0df80919bea4a498af1c7d2b38bce5ebf`:** [mobile-native](https://github.com/emilkowalski/skills/blob/f2a50de0df80919bea4a498af1c7d2b38bce5ebf/skills/mobile-native/SKILL.md), [animate-expo](https://github.com/emilkowalski/skills/blob/f2a50de0df80919bea4a498af1c7d2b38bce5ebf/skills/animate-expo/SKILL.md): chẩn đoán theo symptom, safe area/keyboard, runtime và thiết bị. Bỏ greeting chặn việc, CSS global, giả định không hover, timing cố định và Reanimated bắt buộc.
- **MDN:** [viewport](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/CSSOM_view/Viewport_concepts), [touch-action](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/touch-action), [environment variables](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Environment_variables/Using). Đối chiếu support matrix trước chọn API/fallback.
- **Expo chính chủ:** [safe areas](https://docs.expo.dev/develop/user-interface/safe-areas/), [safe-area context](https://docs.expo.dev/versions/latest/sdk/safe-area-context/). Dùng docs đúng SDK để xác định navigator/provider và nhánh web/native.
- **React Native chính chủ:** [performance](https://reactnative.dev/docs/performance), [threading model](https://reactnative.dev/architecture/threading-model). Phân biệt đường JS/UI và cấu hình đo; không suy hiệu năng từ API được chọn.
