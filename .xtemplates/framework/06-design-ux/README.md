---
title: Thiết kế & UI/UX
kind: index
updated: 2026-12-17
---

# 06 — Thiết kế & UI/UX

> Yêu cầu kiểm được cho **mọi hồ sơ có giao diện** (web, mobile, desktop, site tĩnh, game): token và theme, tiếp cận WCAG 2.2 AA
> + hướng dẫn nền tảng mobile, bốn trạng thái UI, microcopy tiếng Việt và chống dark pattern, mobile-first, UX cho tính năng AI,
> chuyển động có cổng máy, chất lượng thị giác có bằng chứng từ bản chạy, biểu đồ/KPI đúng số và đọc được. Mảng này là "nhà" của a11y và của ngưỡng thiết kế; cách test E2E a11y ở
> `14-testing-quality/`, hiệu năng web ở `07-frontend/performance-web-vitals.md`. Đọc theo giai đoạn: G4 (thiết kế) đọc 1–2 +
> 5; G6 (xây) đọc 3–4 + 7; tính năng AI đọc 6 trước khi làm UI.

| File | Nội dung | Đọc khi nào |
|---|---|---|
| [`skill-catalog.md`](skill-catalog.md) | Bảng chọn 24 skill UI/UX theo nhiệm vụ, stack, đầu ra và công cụ thực có | Chưa rõ dùng nhánh chuyên sâu nào; chọn một skill chính và phần phụ cần thiết |
| [`interface-design-workflow.md`](interface-design-workflow.md) | `/ui-design`: chọn chế độ sửa, hướng thị giác theo tác vụ, dựng một luồng, nhìn bản render và sửa theo bằng chứng | Tạo/sửa UI hoặc cần nâng chất lượng thiết kế; chỉ nạp phần liên quan |
| [`design-system-evolution.md`](design-system-evolution.md) | `/ui-system`: provenance, map token theo role/mode, contract từ callsite, migration parity và drift ba chiều | Trích xuất/chuẩn hóa/migrate hệ thống; không cần cho mọi màn hình mới |
| [`interaction-motion-workflow.md`](interaction-motion-workflow.md) | `/ui-motion`: interruption, re-entry, gesture, cleanup, tiến độ chung và bằng chứng theo thời gian | Motion có vòng đời, chuỗi, thao tác nhanh hoặc lỗi giật |
| [`task-flow-evaluation.md`](task-flow-evaluation.md) | `/ux-flow`: bảng control–route–nhánh, cognitive walkthrough, ma sát và hồi phục theo bằng chứng | Người dùng khó đi hết tác vụ, tìm chức năng hoặc cần chuẩn bị thử usability |
| [`design-first-prototype-workflow.md`](design-first-prototype-workflow.md) | Design-First của `/factory`: chọn đường, thẻ PLAN `design: prototype`/`design: yes`, hợp đồng prototype, [baseline](../templates/DESIGN-BASELINE.md), trình và duyệt | Sản phẩm mới có giao diện cần người duyệt prototype trước khi làm backend |
| [`visual-refinement.md`](visual-refinement.md) | Tài liệu sâu của `/ui-design`: hierarchy, spacing, typography, mật độ, critique chống giao diện generic theo ngữ cảnh | Tinh chỉnh vùng đã có định hướng; chọn phần liên quan |
| [`figma-design-code-workflow.md`](figma-design-code-workflow.md) | `/ui-figma`: node/context, property/variable mapping, Code Connect, canvas repair | Handoff hoặc triển khai có Figma source |
| [`swiftui-interface-workflow.md`](swiftui-interface-workflow.md) | `/ui-swiftui`: state ownership, identity, lifecycle, navigation và Dynamic Type | Dự án SwiftUI theo SDK/deployment target thực |
| [`material3-interface-workflow.md`](material3-interface-workflow.md) | `/ui-material3`: semantics, roles, adaptive navigation và canonical layout | Sản phẩm dùng Material 3/Compose |
| [`mobile-interface-workflow.md`](mobile-interface-workflow.md) | `/ui-mobile`: mobile web/PWA hoặc RN/Expo; viewport, keyboard, inset, gesture | UI mobile có lỗi hoặc yêu cầu riêng theo runtime |
| [`user-research-workflow.md`](user-research-workflow.md) | `/ux-research`: interview/usability plan, script và synthesis có dấu vết | Cần học từ người thật hoặc xử lý dữ liệu nghiên cứu được cấp |
| [`product-measurement-workflow.md`](product-measurement-workflow.md) | `/ux-measure`: metric/event contract, instrumentation, adoption và launch readout | Cần đo hành vi hoặc hiểu mức sử dụng tính năng |
| [`ux-experiment-workflow.md`](ux-experiment-workflow.md) | `/ux-experiment`: randomization, MDE, stop rule, SRM và quyết định theo bất định | Thiết kế hoặc phân tích A/B |
| [`accessibility-remediation-workflow.md`](accessibility-remediation-workflow.md) | `/ui-a11y`: sửa semantic, keyboard, focus, AT và kiểm hồi quy | Rào cản tiếp cận cần xử lý sâu |
| [`interface-content-workflow.md`](interface-content-workflow.md) | `/ui-content`: nội dung theo state, error/recovery, terminology và locale | Microcopy, bản địa hóa hoặc nội dung khó hiểu |
| [`data-visualization-workflow.md`](data-visualization-workflow.md) | `/ui-data-viz`: model số, encoding/scale, alternative và fixture đối nghịch | Chart, KPI hoặc dashboard số liệu |
| [`diagram-design-workflow.md`](diagram-design-workflow.md) | `/ui-diagram`: topology/state, semantic contract và fidelity ledger | Sơ đồ kiến trúc, sequence, flow hoặc import/export |
| [`interface-illustration-workflow.md`](interface-illustration-workflow.md) | `/ui-illustration`: ngôn ngữ bộ hình, projection/occlusion, scene/render comparison | Minh họa, explainer, isometric hoặc scene/3D |
| [`brand-identity-workflow.md`](brand-identity-workflow.md) | `/brand-identity`: concept, optical/small-size, family và asset kit | Tạo/refresh/bàn giao nhận diện |
| [`design-presentation-workflow.md`](design-presentation-workflow.md) | `/design-presentation`: audience/decision, story/evidence và kiểm export | Deck, board, case study hoặc slide editable/PDF |
| [`marketing-interface-workflow.md`](marketing-interface-workflow.md) | `/ui-marketing`: offer, bằng chứng, băn khoăn và CTA | Trang ra mắt, giá, dịch vụ hoặc sự kiện |
| [`product-demo-workflow.md`](product-demo-workflow.md) | `/ui-demo`: storyboard, shot/bento/loop, lifecycle và export | Demo trình diễn sản phẩm hoặc hero minh họa |
| [`store-screenshot-workflow.md`](store-screenshot-workflow.md) | `/ui-store-assets`: profile store/slot/device/locale và manifest | Screenshot App Store/Google Play hoặc feature graphic |
| [`reference-rebuild-workflow.md`](reference-rebuild-workflow.md) | `/ui-rebuild`: route/behavior map và so cùng viewport/state | Phục dựng nguồn đã được chọn thành code |
| [`visual-reference-research.md`](visual-reference-research.md) | `/ui-reference`: research board có provenance và quyết định áp dụng | Cần tìm/so hướng thị giác, screen hoặc flow trước khi dựng |
| [`design-system-and-tokens.md`](design-system-and-tokens.md) | Token 3 tầng (DTCG 2025.10), thang spacing/type/radius/elevation, theme sáng/tối không flash, Tailwind `@theme inline`, font tiếng Việt, cổng `check:contrast`/`hex-hardcode` | G4 khi dựng design system; mỗi khi thêm màu/font/theme; áp khung lên dự án có UI sẵn |
| [`accessibility.md`](accessibility.md) | WCAG 2.2 AA (9 SC mới: 2.4.11, 2.5.7, 2.5.8 vùng chạm 24 px, 3.3.7, 3.3.8…), tương phản 4.5:1/3:1, bàn phím, dialog, mobile 44 pt/48 dp, axe/pa11y/Lighthouse | Trước khi code component tương tác; G7 nghiệm thu; khi hồ sơ mobile/web trỏ tới vùng chạm |
| [`ui-states-and-feedback.md`](ui-states-and-feedback.md) | Loading/empty/error/success, skeleton, ngưỡng 0,1/1/10 s, optimistic có rollback, undo thay xác nhận, toast/inline/dialog | Mỗi màn hình hiển thị dữ liệu; khi viết mutation; review PR UI |
| [`content-and-microcopy.md`](content-and-microcopy.md) | Tiếng Việt có dấu, NFC/TCVN 6909, GLOSSARY, giọng, thông điệp lỗi, không dark pattern (DSA Art. 25, FTC, Luật 19/2023/QH15), IME | Viết chuỗi UI; màn hình thanh toán/đồng ý/huỷ; thiết lập i18n |
| [`responsive-and-mobile-first.md`](responsive-and-mobile-first.md) | Reflow 320 px, breakpoint/container query, vùng chạm, safe area, bàn phím ảo, hover, Playwright desktop + mobile, thiết bị thật | G4 wireframe; mỗi màn hình mới; trước release mobile |
| [`ai-ux.md`](ai-ux.md) | Nhãn AI (EU AI Act Art. 50), HAX G1–G18, streaming + Dừng, xác nhận trước side-effect, sửa/hoàn tác, phản hồi, sanitize output | Trước khi thiết kế bất kỳ tính năng dùng mô hình AI; review PR AI |
| [`motion-and-visual-quality.md`](motion-and-visual-quality.md) | `prefers-reduced-motion`, token motion, heuristic thẩm mỹ theo brief, Lighthouse 4 category ≥ 0.9, visual regression; kiểm DPR, reflow và phóng chữ riêng | Thêm animation/chuyển trang; dựng landing/marketing; thiết lập cổng thị giác |
| [`data-visualization.md`](data-visualization.md) | Số trên biểu đồ/KPI từ một hàm dữ liệu có test + fixture "trông hợp lý nhưng sai", bảng/mô tả thay thế, không mã hoá chỉ bằng màu (WCAG 1.1.1, 1.4.1, 1.4.11), trục từ 0, định dạng `vi-VN` | Thêm biểu đồ, thẻ KPI, dashboard, readout; review PR có số liệu hiển thị |

**Prefix ID:** `UX-DS` · `UX-A11Y` · `UX-STATE` · `UX-CONTENT` · `UX-RESP` · `UX-AI` · `UX-VISUAL` · `UX-VIZ`. Ghép vào blueprint qua
`modules: [06-design-ux/*]` của hồ sơ; hồ sơ không có UI (API, CLI, thư viện) không ghép mảng này.

## Thiết kế và kiểm một luồng

1. Dùng `/ui-design` và [brief](../templates/DESIGN-BRIEF.md) để xác định tác vụ, phạm vi sửa, hệ thiết kế đang có và tiêu chí thành công.
2. Hướng mới hoặc quyết định còn bất định: phác thảo [2–3 phương án](../templates/DESIGN-OPTIONS.md), chọn một hướng trước khi dựng. Sửa nhỏ giữ pattern có sẵn.
3. Dùng `/ui-verify` để rà hình ảnh toàn luồng trên bản chạy. Lưu ảnh các bước và trạng thái để người khác kiểm lại.
4. Dùng [biên bản thử tác vụ](../templates/TASK-TRIAL.md) để ghi số người hoàn thành, thời gian, lỗi thao tác và chỗ cần trợ giúp.
5. Khi cần ghi chất lượng hình ảnh và phạm vi kiểm, dùng [rubric](../templates/DESIGN-QUALITY-REVIEW.md) ngay trong task; không thêm cổng duyệt hoặc lượt reviewer mặc định.

Chọn nhánh từ [catalog](skill-catalog.md) theo đầu ra và môi trường; không nối cả danh mục vào mỗi
lượt `/ui-design` hay `/ui-verify`. Prototype chức năng ở `/ui-design`, performance ở `/optimize`;
skill chuyên biệt không tạo gate, schema, quyền hoặc reviewer mới.
