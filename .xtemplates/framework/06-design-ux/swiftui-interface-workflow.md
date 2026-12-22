---
title: Giao diện SwiftUI theo state, identity và nền tảng
kind: method
updated: 2026-12-08
---

# Giao diện SwiftUI theo state, identity và nền tảng

> Phương pháp cho `/ui-swiftui`: xây hoặc sửa UI Apple với ownership rõ, navigation nhất quán và layout
> thích ứng. Dùng toolchain/target của dự án; không coi API mới hoặc screenshot preview là bằng chứng hoàn tất.

**Mục lục:** [Target](#1-đọc-target-và-phạm-vi) · [State](#2-state-ownership-và-binding) ·
[Identity](#3-identity-và-tác-vụ-bất-đồng-bộ) · [Navigation](#4-navigation-và-presentation) ·
[Layout](#5-layout-nội-dung-và-tiếp-cận) · [Kiểm chứng](#6-kiểm-chứng-theo-rủi-ro-thực) ·
[Nguồn](#7-nguồn-chọn-lọc).

## 1. Đọc target và phạm vi

Đọc project/package, deployment target từng platform, SDK/Xcode/Swift thực tế, scheme và cấu hình
concurrency. Đọc view/model/navigation, persistence và callsite trong scope; ghi hành vi cần giữ/đổi.
Xác minh availability bằng tài liệu Apple và SDK đang dùng. Runtime availability check không khiến
compiler cũ hiểu declaration chưa tồn tại trong SDK đó; không nâng target/toolchain ngoài nhiệm vụ.

Giữ kiến trúc và dependency đang đáp ứng dự án; chỉ đổi khi vấn đề cụ thể đòi hỏi. Không ép Observation,
không loại UIKit/AppKit bridge hợp lệ hoặc đổi toàn bộ file structure trong một tác vụ UI nhỏ.
Giữ quyền/mốc duyệt hiện hành; thiếu Xcode/simulator/device thì tiếp tục sửa phần source có căn cứ,
ghi **Not tested** cho build/runtime và nêu chính xác bước còn cần môi trường đó.

## 2. State ownership và binding

Vẽ đường dữ liệu ngắn ngay trong hồ sơ tính năng hiện có: ai tạo, ai đọc/ghi, lưu bao lâu và điều gì
làm reset. Phân biệt entity/persistence, draft giao dịch, state tạm của view và state riêng từng scene.
[Apple model data](https://developer.apple.com/documentation/swiftui/model-data) là nguồn chọn wrapper;
không chọn theo tên mới/cũ khi chưa biết model và target.

| Tình huống | Cách quyết định | Ca kiểm hữu ích |
|---|---|---|
| View sở hữu giá trị tạm | State ở ancestor thấp nhất cần chia sẻ | Đổi một control cập nhật đúng consumer |
| Con chỉnh giá trị của owner | Binding vào nguồn thật hoặc draft có chủ đích | Commit/cancel và validation giữ semantics |
| Model dùng Observation | Ownership và Bindable/Environment theo API được hỗ trợ | Đúng dependency thay đổi thì view cập nhật |
| Model dùng ObservableObject | Giữ StateObject/ObservedObject family đúng ownership | View dựng lại không tạo owner mới ngoài ý định |
| Navigation riêng mỗi cửa sổ | State theo scene, persistence khi yêu cầu | Hai cửa sổ không kéo selection/path của nhau |
| Dữ liệu phải tồn tại lâu | Persistence của dự án, không chỉ State của view | View bị tạo lại không làm mất dữ liệu đã commit |

Tránh sao chép một giá trị vào hai owner rồi nối bằng onChange hai chiều. Draft để người dùng hủy là
một bản sao có mục đích: nêu rõ thời điểm tạo, validate, commit và xử lý dữ liệu nguồn thay đổi.
Binding setter và onChange không tương đương: kiểm side effect của write bằng giá trị cũ, thay đổi
programmatic và debounce trước khi refactor. Đừng tự chuyển save-on-write thành save-on-change.

## 3. Identity và tác vụ bất đồng bộ

Identity của row cần theo entity qua insert/delete/reorder/filter. Dùng ID ổn định đã lưu trong model;
không dùng offset/index cho danh sách thay đổi, không tạo UUID mới mỗi lần body và không lấy field đang
sửa làm ID. Tập hằng cố định có thể dùng vị trí nếu contract bảo đảm không đổi; tránh quy tắc cấm vô điều kiện.

Thử case cụ thể: focus vào ô của item B, chèn item A phía trước, rồi sửa B. Text, selection và callback
vẫn trỏ B; việc row nhìn giống trước chưa chứng minh identity đúng. Kiểm tương tự sau filter hoặc reorder.
Không lạm dụng `.id(...)` để ép refresh: xem đó là thay đổi lifecycle có thể xóa state, không là bản vá chung.

Với task theo view hoặc `task(id:)`, xác định khi bắt đầu/hủy và kết quả nào còn hợp lệ. Kiểm navigation
ra rồi quay lại, đổi ID khi request cũ chưa xong và lỗi cần retry; kết quả cũ không ghi đè state mới.
Mutate UI theo actor isolation của dự án; không blanket thêm annotation hoặc cho rằng Task tự chuyển
công việc CPU sang nền. Body giữ nhẹ; việc lặp/IO cần lifecycle/owner phù hợp và đường hủy khi cần.

## 4. Navigation và presentation

Chọn stack/split view theo hierarchy, target và luồng. Đặt path/selection ở owner phù hợp, route có
identity ổn định và nơi resolve rõ; nhiều tab/scene có thể giữ stack riêng. Tránh destination registrations
cạnh tranh cho cùng kiểu trong một stack hoặc state path bị ghi từ nhiều nơi không có quy tắc.

| Tình huống | Quyết định cần làm rõ | Kiểm sau thay đổi |
|---|---|---|
| Push/detail | Record/route nào là nguồn, Back về đâu | Deep link, Back, item bị xóa khi detail đang mở |
| List-detail gộp/tách pane | Selection nào giữ và pane nào xuất hiện | Resize vẫn giữ task, không mở detail rỗng ngoài ý định |
| Sheet theo một item | Item và trạng thái trình bày có thống nhất | Đổi item, dismiss rồi mở lại, commit/cancel draft |
| Alert/action xác nhận | Dữ liệu hành động và điểm đặt presentation còn sống | Action chạy đúng item, callback không mất khi trigger biến mất |
| Nhiều cửa sổ/tab | Dữ liệu chia sẻ khác navigation riêng | Chuyển cửa sổ không đổi route ngoài ý định |

Khi presentation gắn với optional item, cân nhắc API item-based được target hỗ trợ để tránh Boolean
và item lệch nhau. Đừng đổi overload chỉ vì upstream dùng toolchain mới; build bằng project thật.
Đọc [ui-states-and-feedback.md](ui-states-and-feedback.md) cho loading/error/recovery của luồng.

## 5. Layout, nội dung và tiếp cận

Layout dựa trên container/window, nội dung và input, không tên mẫu thiết bị. Dùng cơ chế layout phù hợp
target và đo điểm nội dung không còn vừa; safe area, keyboard và chrome do platform/navigation cung cấp.
Xác định ai đang áp inset trước khi thêm padding; không dùng frame cố định để che lỗi layout rồi cắt text.

Đổi số pane vẫn giữ selection/draft theo task. Dynamic Type cần đổi cách sắp xếp nếu chữ lớn không còn vừa,
không chỉ thu nhỏ font. Dùng semantic text styles hoặc cơ chế scale font custom của target; kiểm bản dịch
dài/RTL và locale-sensitive format theo code dự án. Chỉ thay typography có chủ đích, không reset theme chung.

Dùng Button/Toggle/Picker hoặc control semantic cho hành vi tương ứng. Gesture custom có lý do như
tọa độ/count thì bổ sung semantics và lối thao tác thay thế; thêm trait không tự cung cấp mọi hành vi control.
Icon có accessible name theo hành động; ảnh trang trí không tạo điểm dừng thừa. Kiểm grouping/reading order
với VoiceOver, keyboard/Voice Control khi liên quan và giá trị/state được công bố đúng.

Kiểm Reduce Motion, contrast/differentiate-without-color và text settings phù hợp diff; không chỉ đổi
màu hay animation mà bỏ thông tin trạng thái. Đọc [interaction-motion-workflow.md](interaction-motion-workflow.md)
cho mục đích/interruption; ngưỡng và yêu cầu ở [accessibility.md](accessibility.md),
[accessibility-standards.md](../04-standards/accessibility-standards.md) và blueprint hiện hành.

## 6. Kiểm chứng theo rủi ro thực

Chọn ca từ diff và lỗi tái hiện; dùng build/test commands và scheme/destination sẵn có. Chạy preview
cho case layout hữu ích, sau đó runtime cho tương tác cần chứng minh. Preview không thay VoiceOver,
keyboard/device behavior; compile không chứng minh cancellation, navigation hay hiệu năng.

| Thay đổi | Bằng chứng phù hợp |
|---|---|
| State/identity | Thao tác insert/reorder/edit và commit/cancel đúng entity |
| Navigation/presentation | Back/deep link/dismiss, scene và resize có liên quan |
| Layout/type | Container hẹp/rộng, text scale và locale bị ảnh hưởng |
| Accessibility | Control name/value/traits, focus/reading order trên runtime đã ghi |
| Performance | Scenario tái hiện, cấu hình build/device, trace trước/sau nếu có vấn đề thực |

Chỉ profile sâu khi có triệu chứng hoặc yêu cầu hiệu năng; xem view updates, dependency scope, list,
image/IO hoặc công việc CPU bằng công cụ hiện có. Không thêm cache/AnyView/architecture đổi lớn khi chưa
biết bottleneck; giữ thay đổi nhỏ chứng minh được. Không suy FPS hay latency từ screenshot/cảm nhận.

Bàn giao file/behavior, target/API đã xác minh, case đã chạy và phần còn mở; ghi command, scheme,
destination, exit code và **Pass / Fail / Not tested / N/A**. Thiếu toolchain hoặc thiết bị thì nêu
đúng lớp **Not tested**, không thay bằng lời khẳng định đã kiểm từ việc đọc code.

## 7. Nguồn chọn lọc

Đọc và đối chiếu ngày **2026-12-08**; phương pháp viết lại, không vendor code hoặc nhập mặc định phiên bản.

- **twostraws/SwiftUI-Agent-Skill — MIT, SHA `f2920b63995263f57b3e198674e89a602efba6d2`:** [skill](https://github.com/twostraws/SwiftUI-Agent-Skill/blob/f2920b63995263f57b3e198674e89a602efba6d2/swiftui-pro/SKILL.md), [data](https://github.com/twostraws/SwiftUI-Agent-Skill/blob/f2920b63995263f57b3e198674e89a602efba6d2/swiftui-pro/references/data.md), [navigation](https://github.com/twostraws/SwiftUI-Agent-Skill/blob/f2920b63995263f57b3e198674e89a602efba6d2/swiftui-pro/references/navigation.md), [accessibility](https://github.com/twostraws/SwiftUI-Agent-Skill/blob/f2920b63995263f57b3e198674e89a602efba6d2/swiftui-pro/references/accessibility.md): ownership, identity, presentation và native semantics. Bỏ target/toolchain/thiết bị mặc định, migration API không liên quan và cấm bridge tuyệt đối.
- **ehmo/platform-design-skills — MIT, SHA `38dad6e1e3c7f0c430a87903b3237f52922e0f4c`:** [iOS](https://github.com/ehmo/platform-design-skills/blob/38dad6e1e3c7f0c430a87903b3237f52922e0f4c/skills/ios/SKILL.md): state khi điều hướng, text scaling, safe area và alternative input; không nhập grid, số trang onboarding, kích thước hoặc luật navigation tuyệt đối.
- **Apple chính chủ:** [model data](https://developer.apple.com/documentation/swiftui/model-data), [Observation](https://developer.apple.com/documentation/swiftui/managing-model-data-in-your-app), [UI state](https://developer.apple.com/documentation/swiftui/managing-user-interface-state), [task lifecycle](https://developer.apple.com/documentation/swiftui/view/task%28id%3Aname%3Apriority%3Afile%3Aline%3A_%3A%29), [VoiceOver](https://developer.apple.com/design/human-interface-guidelines/voiceover), [typography](https://developer.apple.com/design/human-interface-guidelines/typography), [HIG accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility). Đọc đúng SDK/deployment target trước khi chọn API.
