---
title: Giao diện Material 3 theo component và cửa sổ
kind: method
updated: 2026-12-08
---

# Giao diện Material 3 theo component và cửa sổ

> Phương pháp cho `/ui-material3`: chọn control theo tác vụ, dùng semantic theme và thích ứng với cửa sổ
> trên implementation M3 của dự án. Áp dụng khi đã chọn Material 3; không biến thành phong cách mặc định toàn khung.

**Mục lục:** [Phạm vi](#1-xác-định-implementation-và-tác-vụ) · [Component](#2-chọn-component-theo-hành-vi) ·
[Theme](#3-theme-theo-vai-trò) · [Adaptive](#4-cấu-trúc-thích-ứng-và-navigation) ·
[State](#5-trạng-thái-tiếp-cận-và-motion) · [Kiểm chứng](#6-kiểm-chứng-và-bàn-giao) ·
[Nguồn](#7-nguồn-chọn-lọc).

## 1. Xác định implementation và tác vụ

Đọc brief, platform, thư viện/version, theme/tokens, navigation và component đã dùng. Phân biệt Compose
Material3, thư viện web hoặc thiết kế chuẩn bị handoff; tên Material không bảo đảm các API/behavior giống nhau.
Kiểm experimental opt-in, availability và migration bằng docs chính chủ đúng phiên bản. Không nâng library,
đổi toàn brand hoặc chuyển Material2→3 ngoài phạm vi đã được giao.

Xác định mục tiêu chính, nội dung, destination, loại input, dữ liệu và các state có tác động thật.
Chọn component sau khi rõ hành vi. Với vấn đề hành trình, dùng [task-flow-evaluation.md](task-flow-evaluation.md);
với token/migration, dùng [design-system-evolution.md](design-system-evolution.md). Giữ hồ sơ và quyền hiện có,
không tạo thêm điểm chấm readiness hoặc cổng approval cho riêng phong cách Material.

## 2. Chọn component theo hành vi

Với mỗi control quan trọng, ghi vai trò, value/selection, thời điểm commit, khả năng hủy và feedback.
Dùng primitive từ implementation đã chọn khi đáp ứng contract; chọn variant theo mức nhấn và bối cảnh.

| Mục đích | Component/pattern có thể phù hợp | Điều phải phân giải trước khi dùng |
|---|---|---|
| Thực hiện hành động | Button; FAB cho hành động nổi bật phù hợp màn hình | Action, busy, khả năng lặp và destructive semantics |
| Chuyển destination | Navigation bar/rail/drawer hoặc tab theo cấu trúc thông tin | Top-level destination khác thao tác hoặc filter |
| Bật/tắt thiết lập | Switch khi trạng thái có hiệu lực ngay | Nếu chờ Save, phản ánh rõ giao dịch và giá trị draft |
| Chọn một/nhiều giá trị | Radio/checkbox hoặc chip đúng loại | Số lựa chọn, quan hệ nhóm, unselect và payload |
| Nhập dữ liệu | Text field/picker thích hợp với domain | Label, hỗ trợ nhập, error, validation và commit |
| Phản hồi hoặc việc phụ | Inline feedback, snackbar, dialog hoặc sheet | Có chặn tác vụ không, cần quyết định gì, khôi phục thế nào |

Chip chỉ dùng đúng nghĩa của loại chip; card không mặc nhiên là button bao mọi hành động. Container có
nhiều control cần focus/semantic hierarchy rõ, không tạo vùng bấm lồng nhau gây action không đoán được.
Dialog/sheet được chọn theo tác vụ và cách thoát, không chỉ theo kích thước nội dung. Snackbar không là
nơi duy nhất giữ lỗi cần người dùng quay lại sửa. Dùng [forms-and-validation.md](../07-frontend/forms-and-validation.md)
và [ui-states-and-feedback.md](ui-states-and-feedback.md) cho luật form/feedback đang áp dụng.

Trước thay control, kiểm display value, committed value, event/payload, focus và hành vi hủy. Một switch
đẹp hơn nhưng commit khác thời điểm là thay đổi nghiệp vụ, cần được nhận diện trong scope thay đổi.
Ghi rõ component/variant lựa chọn và lý do trong hồ sơ tính năng; không cần tạo catalog song song.

## 3. Theme theo vai trò

Đọc color scheme, typography, shape, elevation và component override hiện có. Với Compose, dùng theme
của implementation; trên web map vai trò qua token/style API của thư viện thực, không chép tên prop Kotlin.
Không giả định design token, CSS variable và Android resource là cùng một representation.

| Mặt theme | Cách áp dụng | Kiểm cụ thể |
|---|---|---|
| Color roles | Cặp content/container theo vai trò: primary/onPrimary, surface/onSurface khi phù hợp | Background thực, state overlay và content color sau override |
| Light/dark | Giá trị/alias theo mode hiện có | Screen/overlay không sót literal làm sai mode |
| Dynamic color | Dùng khi platform/API hỗ trợ và phù hợp quyết định thương hiệu | Có fallback khi không có dynamic scheme; trạng thái không mất nghĩa |
| Typography | Scale/role theo mức nội dung | Font scale, line wrap, locale và mật độ đọc |
| Shape/elevation | Phân lớp, tương tác và hệ phân cấp | Surface/overlay vẫn phân biệt trong theme thực |

Màu sinh từ seed hoặc thư viện không tự chứng minh contrast đạt khi ghép với asset/override/state khác.
Đo trên cặp thực tế theo [accessibility.md](accessibility.md). Đừng chọn foreground bằng cảm giác hoặc
thay mọi surface bằng primary vì cùng brand. Màu trạng thái có thêm dấu hiệu phù hợp khi cần phân biệt.

Giữ [design-system-and-tokens.md](design-system-and-tokens.md) là nhà token và ngưỡng của khung.
Khi map hoặc migrate theme, dùng phương pháp design-system hiện có; không dựng scale, tolerance hoặc
validator riêng. Material role bổ sung ý nghĩa platform, không ghi đè semantics nghiệp vụ của dự án.

## 4. Cấu trúc thích ứng và navigation

Chọn cấu trúc theo kích thước cửa sổ khả dụng, nội dung và input. Trên Android đọc window size class
bằng API hỗ trợ trong phiên bản dự án; trên web dùng responsive/container rules tương ứng. Không đồng nhất
dp/sp với CSS px hoặc dùng tên phone/tablet làm nguồn kích thước. Giữ ngưỡng tại module/blueprint và docs platform.

| Nội dung | Pattern có thể phù hợp | Trạng thái phải giữ khi đổi bố cục |
|---|---|---|
| Danh sách và một record | List-detail, một hoặc nhiều pane tùy cửa sổ | Selected ID, Back stack, scroll, draft detail |
| Nội dung chính có ngữ cảnh phụ | Supporting pane khi phần phụ giúp tác vụ | Nội dung chính, trạng thái pane và focus hợp lý |
| Nhiều mục độc lập | Feed/grid thích ứng theo nội dung | Vị trí đọc, thứ tự có nghĩa và item identity |
| Destination ngang cấp | Navigation bar/rail/drawer theo không gian và semantics | Destination đang chọn, route và focus |

Rộng hơn cần tăng ngữ cảnh hoặc năng suất; không chỉ kéo giãn một cột. Hẹp hơn cần giữ đường tới thao tác,
không chỉ ẩn pane. Khi gộp/tách list-detail, thử đang ở detail, item bị xóa, đang chỉnh draft và Back.
Với Compose dùng navigation/adaptive state của stack đang có; không dựng hai router độc lập theo width.

Kiểm chiều cao hạn chế, keyboard, split-screen, resize và vùng bị che/hinge nếu dự án hỗ trợ foldable.
Insets có owner rõ giữa scaffold, navigation và screen; tránh double padding hoặc CTA sau system bars.
Predictive/system Back theo implementation hiện có và API target, không mô phỏng bằng gesture custom
nếu platform đã đáp ứng. Đọc [responsive-and-mobile-first.md](responsive-and-mobile-first.md) cho nhà responsive.

## 5. Trạng thái, tiếp cận và motion

Chọn state từ contract thật: selected/pressed/focus/disabled/busy/loading/empty/error và recovery khi áp dụng.
Trạng thái thể hiện được bằng semantic control và feedback; disabled hoặc selected không chỉ đổi màu.
Với web kiểm name/role/value và keyboard; Android kiểm semantics/TalkBack, focus traversal và text scale.
Control có sẵn cần được kiểm lại khi wrapper/override đổi hit area, label, content hoặc event.

Dùng [accessibility.md](accessibility.md) và blueprint cho ngưỡng, không chép target-size/contrast mới vào đây.
Nhánh native và web dùng đơn vị/công cụ tương ứng; kết quả axe trên web không chứng minh TalkBack native.

M3 Expressive chỉ bổ sung ở nơi giúp nhận biết, phản hồi hoặc phân cấp. Giữ sự rõ ràng với nội dung dày,
form và công việc lặp; không áp shape/motion lớn chỉ vì thư viện cung cấp. Dùng API được phiên bản hỗ trợ;
không opt-in experimental toàn repo để làm một điểm nhấn. Lifecycle, interruption và reduced motion theo
[interaction-motion-workflow.md](interaction-motion-workflow.md), timing theo hệ của dự án/platform.

## 6. Kiểm chứng và bàn giao

Chạy lint/build/test liên quan sẵn có và phép kiểm theo diff; dùng cùng dữ liệu/theme/state trước/sau.
Kiểm component contract và ranh giới đổi layout, kèm nội dung dài, text scale hoặc keyboard nếu bị ảnh hưởng.
Với Android ghi device/emulator/build; với web ghi browser/viewport; dùng `/ui-verify` cho bằng chứng phù hợp.

Bàn giao component/role/layout đã chọn, hành vi giữ/đổi có chủ đích và gaps còn lại. Ghi command, exit code,
runtime và **Pass / Fail / Not tested / N/A**; không dùng tên library hoặc screenshot để kết luận đã đạt M3,
tiếp cận hay adaptive. Chưa chạy native/browser thì các phần runtime đó **Not tested**.

## 7. Nguồn chọn lọc

Đọc và đối chiếu ngày **2026-12-08**; viết lại phương pháp, không vendor preset hoặc ép stack vào mọi dự án.

- **skydashnet/material-design-3-ui-skill — MIT, SHA `82783f76de4a5b08a60421cae935cf8de7ca1ee8`:** [skill](https://github.com/skydashnet/material-design-3-ui-skill/blob/82783f76de4a5b08a60421cae935cf8de7ca1ee8/SKILL.md), [component selection](https://github.com/skydashnet/material-design-3-ui-skill/blob/82783f76de4a5b08a60421cae935cf8de7ca1ee8/references/component-selection.md), [adaptive](https://github.com/skydashnet/material-design-3-ui-skill/blob/82783f76de4a5b08a60421cae935cf8de7ca1ee8/references/adaptive-design.md): component theo semantics, canonical layout và expressive có mục đích; không nhập score/approval hoặc ngưỡng riêng.
- **ehmo/platform-design-skills — MIT, SHA `38dad6e1e3c7f0c430a87903b3237f52922e0f4c`:** [Android](https://github.com/ehmo/platform-design-skills/blob/38dad6e1e3c7f0c430a87903b3237f52922e0f4c/skills/android/SKILL.md): semantic roles, Back, edge-to-edge và input native; không sao chép mốc kích thước hoặc lựa chọn navigation cố định.
- **Android Developers chính chủ:** [Material3 trong Compose](https://developer.android.com/develop/ui/compose/designsystems/material3), [adaptive do/don't](https://developer.android.com/develop/adaptive-apps/guides/adaptive-dos-and-donts), [canonical layouts](https://developer.android.com/develop/adaptive-apps/guides/canonical-layouts), [predictive Back](https://developer.android.com/guide/navigation/custom-back/predictive-back-gesture). Xác minh lại API/size class theo version của dự án; không lấy snippet mới làm yêu cầu nâng stack.
