---
title: Chọn skill UI/UX theo dự án và đầu ra
kind: index
updated: 2026-12-08
---

# Chọn skill UI/UX theo dự án và đầu ra

Danh mục gồm **24 skill thiết kế/frontend/UX**, trong tổng 58 skill của khung tại thời điểm cập nhật.
Các chuyên môn đều có entrypoint trong repo và được phân phối qua installer hiện có.
Chọn theo việc cần giao, stack và công cụ thực có; thân skill và method chỉ đọc khi nhiệm vụ cần chúng.
Danh mục rộng không có nghĩa mỗi task chạy hết danh mục.

## Mục lục

- [Cách chọn](#cách-chọn)
- [Thiết kế và hệ thống](#thiết-kế-và-hệ-thống)
- [Nền tảng và Figma](#nền-tảng-và-figma)
- [Nghiên cứu và đo lường](#nghiên-cứu-và-đo-lường)
- [Nội dung và truyền đạt](#nội-dung-và-truyền-đạt)
- [Marketing và sản xuất tài sản](#marketing-và-sản-xuất-tài-sản)
- [Công cụ và giới hạn](#công-cụ-và-giới-hạn)
- [Ví dụ tổ hợp theo dự án](#ví-dụ-tổ-hợp-theo-dự-án)

## Cách chọn

1. Xác định **đầu ra chính**: màn/luồng chạy được, hệ thống component, phát hiện nghiên cứu, code từ Figma,
   asset, biểu đồ, slide hay phân tích dữ liệu. Tái dùng brief và kết quả còn hợp lệ.
2. Xác định **stack và môi trường thật**: repo/config, deployment target, browser/device, SDK,
   thiết kế nguồn và quyền công cụ. Không suy stack từ một screenshot.
3. Chọn **một skill chính** phù hợp việc còn thiếu. Thêm chuyên môn phụ khi có đầu ra riêng cần xử lý;
   chuyển kết quả giữa skill qua hồ sơ task hiện có, không mở lại brief hoặc audit đã đủ.
4. Thực thi đến đầu ra trong phạm vi đã giao. Kiểm lớp có thể kiểm, ghi lớp chưa chạy **Not tested**.
   Skill không tự thay quyền, gate, reviewer, schema, milestone hoặc tiêu chí thành công của dự án.

Tên lệnh dưới đây là định danh skill; host có thể khám phá qua description hoặc gọi trực tiếp.
Trong dự án đích, method ở `.xtemplates/framework/06-design-ux/`; không cần checkout upstream.
Lựa chọn còn mơ hồ giữa tạo UI và chỉ kiểm UI: xem đầu ra người dùng yêu cầu, không tự viết lại sản phẩm.

## Thiết kế và hệ thống

| Skill | Chọn khi | Đầu ra và phương pháp |
|---|---|---|
| `/ui-design` | Xây/extend/refresh/redesign màn hoặc prototype chức năng | Brief → hướng → một luồng chạy được; [workflow](interface-design-workflow.md), [tinh chỉnh](visual-refinement.md) |
| `/ui-system` | Trích xuất token, contract, migration, adoption hệ thống hoặc drift | Inventory có nguồn, mapping role/mode, parity và drift; [method](design-system-evolution.md) |
| `/ui-motion` | Transition/gesture/choreography có vòng đời, interruption hoặc jank | Mô hình ý định/tiến độ, cleanup và kiểm theo thời gian; [method](interaction-motion-workflow.md) |
| `/ux-flow` | Người mới lạc đường, thao tác dài, IA hoặc recovery yếu | Bảng control–route–nhánh, walkthrough và ma sát; [method](task-flow-evaluation.md) |
| `/ui-verify` | Cần kiểm bản UI đang chạy hoặc diff đã làm | Bằng chứng hình/tương tác/a11y theo ma trận hiện hành; [chất lượng hình](motion-and-visual-quality.md) |
| `/ui-a11y` | Cần khắc phục semantic/keyboard/focus/AT trong component hoặc luồng | Patch nguyên nhân, kiểm hồi quy theo môi trường và finding có phạm vi; [method](accessibility-remediation-workflow.md) |

`/ui-verify` giữ vai trò kiểm bản chạy. `/ui-a11y` là nhánh sửa rào cản tiếp cận chuyên sâu;
không tự nối cả hai thành hai vòng audit trùng cho mọi đổi chữ.
Hiệu năng frontend dùng `/optimize` và [performance-web-vitals.md](../07-frontend/performance-web-vitals.md)
khi có vấn đề cần đo; không tạo một skill mới chỉ để đổi tên việc đã có nhà.

## Nền tảng và Figma

| Skill | Dự án/tín hiệu | Đầu ra và phương pháp |
|---|---|---|
| `/ui-figma` | Có file/node Figma, mapping Code Connect hoặc sửa component/binding | Node/context → component/property/variable mapping → code/canvas theo scope; [method](figma-design-code-workflow.md) |
| `/ui-swiftui` | SwiftUI và lifecycle/identity/state/navigation native | UI theo deployment target thật, state ownership, adaptive layout và native a11y; [method](swiftui-interface-workflow.md) |
| `/ui-material3` | Sản phẩm chọn Material 3, nhất là Compose | Component theo semantics, semantic roles, adaptive navigation/layout; [method](material3-interface-workflow.md) |
| `/ui-mobile` | Mobile web/PWA hoặc React Native/Expo | Viewport/keyboard/inset/gesture/lifecycle; nhánh riêng theo runtime; [method](mobile-interface-workflow.md) |

Figma source khác code source và khác bản render; kiểm từng lớp cần thiết.
`/ui-mobile` không đổi React Native sang CSS web; `/ui-swiftui` không áp SDK mới nhất lên app target cũ.
Flutter, desktop hoặc game vẫn vào `/ui-design` cùng module nền tảng của blueprint; chọn thêm chuyên môn
như motion, diagram, asset theo đầu ra. Catalog không tuyên bố có integration/native runtime cho mọi stack.

## Nghiên cứu và đo lường

| Skill | Câu hỏi cần trả lời | Đầu ra và phương pháp |
|---|---|---|
| `/ux-research` | Nhu cầu/khả năng dùng cần phỏng vấn hoặc thử người thật | Plan, screener, task/script hoặc synthesis có dấu vết; [method](user-research-workflow.md) |
| `/ux-measure` | Cần event, funnel, adoption, activation, retention hoặc review sau launch | Metric/event contract, implementation qua wrapper, query/readout; [method](product-measurement-workflow.md) |
| `/ux-experiment` | Cần thiết kế hoặc đọc A/B và quyết định theo bất định | Spec randomization/MDE/stop rule, kiểm SRM và effect/guardrails; [method](ux-experiment-workflow.md) |
| `/ui-reference` | Chưa chọn hướng, cần tìm và so nguồn visual/screen/flow | Board có provenance, quan sát và quyết định áp dụng; [method](visual-reference-research.md) |

Walkthrough chuyên gia dùng `/ux-flow`; thử với người thật dùng `/ux-research`.
Số liệu quan sát dùng `/ux-measure`; randomization/causal inference dùng `/ux-experiment`.
Nguồn tham chiếu chọn xong cần dựng khớp nguồn thì sang `/ui-rebuild`; board không tự trở thành design authority.

## Nội dung và truyền đạt

| Skill | Đầu ra chính | Phương pháp |
|---|---|---|
| `/ui-content` | Nhãn, microcopy, error/recovery, terminology, i18n/RTL | Chuỗi theo trạng thái thật và kiểm trong ngữ cảnh; [method](interface-content-workflow.md) |
| `/ui-data-viz` | Chart, KPI, readout, dashboard số liệu | Data model → encoding/scale → alternative/interaction → fixture; [method](data-visualization-workflow.md) |
| `/ui-diagram` | Architecture/sequence/state/flow hoặc chuyển sơ đồ | Semantic contract, node/edge/boundary, fidelity ledger và bản xuất; [method](diagram-design-workflow.md) |
| `/ui-illustration` | Bộ hình, explainer SVG, isometric hoặc scene/3D | Ngôn ngữ hình, model/projection/occlusion, render comparison; [method](interface-illustration-workflow.md) |
| `/brand-identity` | Logo, wordmark, family hoặc kit nhận diện | Concept, optical/small-size checks, source và exports; [method](brand-identity-workflow.md) |
| `/design-presentation` | Deck, design board, case study, slide editable/PDF | Audience/decision → story/evidence → format/export inspection; [method](design-presentation-workflow.md) |

Quan hệ topology dùng diagram; số và trục định lượng dùng data-viz; hình mô tả vật thể/cơ chế dùng illustration.
Presentation tổ chức câu chuyện và tài liệu; không tự biến raster concept thành vector/logo sản xuất.
Khi cần file sửa được, định dạng nguồn và renderer phải được chọn trước khi dựng nhiều trang/hình.

## Marketing và sản xuất tài sản

| Skill | Tín hiệu nhiệm vụ | Đầu ra và phương pháp |
|---|---|---|
| `/ui-marketing` | Trang ra mắt, giá, dịch vụ, sự kiện cần dẫn tới quyết định | Offer/bằng chứng/băn khoăn/CTA → trang chạy được; [method](marketing-interface-workflow.md) |
| `/ui-demo` | Product shot, bento, hero loop, walkthrough hoặc poster | Storyboard, trạng thái minh họa, playback/lifecycle và export; [method](product-demo-workflow.md) |
| `/ui-store-assets` | Screenshot/feature graphic cho store theo device/locale | Profile store/slot, deck chỉnh sửa được, manifest và kiểm file xuất; [method](store-screenshot-workflow.md) |
| `/ui-rebuild` | Dựng khớp ảnh/thiết kế/website được chọn | Route/behavior map, layout thích ứng và cặp so cùng điều kiện; [method](reference-rebuild-workflow.md) |

Demo minh họa giúp giải thích sản phẩm; app/prototype chức năng cần `/ui-design` và kiểm hành vi thật.
Asset store phải theo slot/platform hiện hành; không áp một preset quảng cáo lên mọi thiết bị.
Khả năng xem nguồn không tự cho quyền sử dụng logo, font, ảnh hay dữ liệu của nguồn đó.

## Công cụ và giới hạn

| Có sẵn trong môi trường | Làm được | Phần cần ghi riêng khi thiếu |
|---|---|---|
| Source/config/brief | Contract, plan, sửa mã, test tĩnh/logic có runtime phù hợp | Render, thao tác và hiệu quả người dùng |
| Browser/renderer đúng loại | Ảnh, tương tác, playback/export trong phạm vi đã thử | Thiết bị thật/AT/native SDK nếu chưa chạy |
| Figma connection đúng quyền | Đọc/ghi node và kiểm binding/canvas theo scope | Không có thì làm từ export/source, ghi chưa đọc/ghi live |
| SDK/simulator/device | Build và kiểm native theo target thực | Không suy native pass từ source review |
| Dữ liệu analytics/nghiên cứu được phép | Synthesis/query/readout có nguồn | Không tạo số hoặc participant thay đầu vào thiếu |

Thân skill hướng dẫn fallback hữu ích: hoàn tất phần độc lập thay vì dừng toàn task vì thiếu một công cụ.
Không tự cài provider, xin khóa, gửi lời mời, bật traffic hoặc đưa dữ liệu ra ngoài để hoàn thành checklist.
Hành động đã được user/task cho phép vẫn tiếp tục theo quyền dự án; không thêm vòng xin phép từ upstream.

## Ví dụ tổ hợp theo dự án

| Dự án/yêu cầu | Skill chính | Nhánh thêm khi có việc cụ thể |
|---|---|---|
| Dashboard B2B dày dữ liệu | `/ui-design` | `/ui-data-viz` cho số, `/ui-system` cho contract, `/ui-a11y` cho widget khó |
| Landing ra mắt app | `/ui-marketing` | `/ui-demo` cho loop, `/ui-content` cho copy, `/ui-verify` kiểm CTA |
| App SwiftUI mất draft khi chuyển pane | `/ui-swiftui` | `/ux-flow` nếu đường đi khó hiểu; không tự làm lại nhận diện |
| Handoff Figma vào code hiện có | `/ui-figma` | `/ui-system` nếu có drift/migration, `/ui-verify` cho bản chạy |
| Tính năng ít được dùng | `/ux-measure` | `/ux-research` khi cần hiểu nguyên nhân, `/ux-experiment` nếu cần thử nhân quả |
| Bộ store và deck giới thiệu | `/ui-store-assets` hoặc `/design-presentation` theo đầu ra chính | `/brand-identity`, `/ui-illustration`, `/ui-demo` khi cần tài sản tương ứng |

Đây là gợi ý tổ hợp, không phải pipeline bắt buộc. Method và nguồn trực tiếp nằm trong từng tài liệu
để dự án đích dùng độc lập; báo cáo nghiên cứu và bằng chứng lần bổ sung nằm ở repo X-Templates.
