---
title: Triển khai và đồng bộ Figma với code
kind: method
updated: 2026-12-08
---

# Triển khai và đồng bộ Figma với code

> Phương pháp cho `/ui-figma`: đọc đúng thiết kế, chuyển thành implementation hoặc sửa canvas theo contract,
> rồi kiểm riêng cấu trúc, hình render và hành vi. Dùng khả năng hiện có; không mặc định có Figma account/MCP.

**Mục lục:** [Phạm vi](#1-phạm-vi-và-khả-năng) · [Đọc nguồn](#2-đọc-đúng-node-và-đủ-bằng-chứng) ·
[Contract](#3-map-contract-và-variables) · [Triển khai](#4-thực-hiện-theo-hướng-đã-chọn) ·
[Code Connect](#5-code-connect-theo-cấu-hình-thực) · [Kiểm chứng](#6-kiểm-chứng-và-bàn-giao) ·
[Nguồn](#7-nguồn-chọn-lọc).

## 1. Phạm vi và khả năng

Đọc brief/SPEC, code, thư viện thiết kế, token và hồ sơ hiện có. Xác định vùng đích, hướng đồng bộ,
nguồn có quyền quyết định và đầu ra cần đạt; không suy quyền publish hoặc đổi cả library từ một URL.
Giữ quyền/mốc duyệt đã có theo [giao thức dự án](../11-autonomous-loop/stop-points-and-escalation.md).

| Tác vụ | Đầu ra cụ thể | Bằng chứng đầu vào cần có |
|---|---|---|
| Figma→code | Màn hình/component hoạt động trong stack hiện có | Node/export, ảnh, component và callsite |
| Code→Figma | Component/variables được nối với contract nguồn | API, token/mode, canvas đích và khả năng ghi |
| Sửa finding | Node/cụm trong scope hết lỗi đã nêu | ID, cấu trúc hoặc binding chứng minh lỗi |
| Code Connect | Mapping cho component và props thực | Main component, API code, cấu hình/CLI được hỗ trợ |
| Handoff | Contract, quyết định thích ứng và gaps có nguồn | Phần thiết kế/source thực sự truy cập được |

Kiểm capability của integration đang có trước khi chọn thao tác đọc/ghi. Không cài MCP, yêu cầu token,
tạo session hay gửi feedback theo upstream nếu không cần cho task và công cụ thực tế không yêu cầu.
Thiếu quyền đọc file thì làm phần độc lập từ export/ảnh/code; ghi phần cần source là **Not tested**.

## 2. Đọc đúng node và đủ bằng chứng

Ghi URL/file key, node ID, branch/version nếu có, mode và trạng thái thiết kế. Đọc cây, property và ảnh
của selection; nếu context chỉ trả khung/skeleton thì đọc đúng cây con cần thiết, tránh quét cả file.
Đối chiếu instance với main component và library key; tên giống hoặc ảnh giống chưa chứng minh cùng nguồn.

Phân biệt auto-layout, constraints, hug/fill/fixed, giới hạn nội dung, text styles và variable bindings.
Đọc layout ở cấp container và callsite: giá trị tuyệt đối trên canvas không mặc nhiên là CSS position.
Tách **observed / measured / inferred / unknown** theo [design-system-evolution.md](design-system-evolution.md).
Ảnh chỉ hỗ trợ nhận xét hình nhìn thấy; runtime focus, screen reader, responsive và validation cần kiểm riêng.

Khi audit drift, mỗi finding chỉ ra node/property, nguồn dự kiến và tác động tới propagation/theme/reuse.
Raw value hoặc frame tự dựng chỉ thành finding khi có bằng chứng cần dùng library primitive/token tương ứng.
Không coi bố cục riêng của màn hình là lỗi; replacement phải cùng library và tương thích contract.

## 3. Map contract và variables

Đối chiếu Figma property definitions với props/defaults/slots/callsite code. Phân loại phần cấu thành,
component con được tham chiếu và trang trí; cha chỉ mô tả cấu hình/slot đã dùng, không nhận toàn API của con.
Ví dụ, slot avatar trong thẻ khách hàng nhận một avatar hợp lệ; không biến mọi variant của Avatar thành prop thẻ.

| Mặt cần map | Đối chiếu cụ thể | Bẫy cần tránh |
|---|---|---|
| TEXT/BOOLEAN | Label, visibility, default và các điều kiện đồng thời | Tự hiểu Boolean thiết kế là event nghiệp vụ |
| VARIANT | Giá trị tương ứng API, tổ hợp có thật, state do runtime quyết định | Nhân toàn bộ tích Descartes hoặc coi hover là prop công khai |
| INSTANCE_SWAP/slot | Vai trò, fill được hỗ trợ, kích thước và ownership | Thay icon bằng frame không có liên kết rồi báo đã nối |
| Layout/content | Hug/fill/fixed, min/max, text dài, wrapper và nội dung tùy chọn | Ép HUG mọi node hoặc ép width từ screenshot |
| Variables | Type, semantic role, alias chain, mode, scope và code syntax | Chỉ so name/hex, ép một mode xuống mọi cây con |

Với chênh lệch, phân biệt tên gọi khác nhưng cùng ý nghĩa, thiếu dữ liệu và mâu thuẫn ngữ nghĩa.
Chỉ chuẩn hóa tên khi có mapping xác nhận; gap và conflict phải còn nhìn thấy trong hồ sơ hiện có.
Đừng suy ra runtime semantics hay lời đọc VoiceOver/TalkBack từ layer name; ghi yêu cầu và bằng chứng riêng.

Đồng bộ token theo [design-system-evolution.md](design-system-evolution.md): ownership, mode và baseline/code/design.
Khi đã đủ căn cứ và được giao áp dụng, thứ tự ghi theo dependency: collection/mode → giá trị gốc → alias → binding.
Đọc diff sau thao tác; cùng tên khác type hoặc alias chưa resolve cần xử lý trước khi nối consumer.
Không dựng schema/JSON cache riêng, mặc định code thắng hoặc mở vòng hỏi cho từng giá trị đã có quyết định.

## 4. Thực hiện theo hướng đã chọn

**Figma→code:** tìm component/assets/token hiện có trước. Dùng cấu trúc stack dự án, layout theo container
và nội dung thực; triển khai states, keyboard và dữ liệu theo contract. Code sinh từ canvas là prototype
thị giác; kiểm lại event, validation, navigation và responsive thay vì giữ nguyên tuyệt đối vì giống ảnh.

Giữ asset đúng slot và tỉ lệ; ghi nguồn và đường dẫn bền của asset được phép dùng. URL tạm của công cụ
không trở thành dependency production. Chỉ sửa SVG/ảnh khi nhiệm vụ cần và có bằng chứng; không thay asset
bằng icon gần giống để che vấn đề tải. Font thiếu phải ghi substitution và phần thị giác chưa thể kết luận.

**Code→Figma hoặc sửa canvas:** dùng contract đang có, tạo/sửa một case đại diện trước khi mở rộng trong scope.
Chọn instance/variant, wrapper và token phù hợp; kiểm text/icon/overrides, layout contract và mode inheritance.
Dùng spacing hiện có để biểu đạt quan hệ gần/xa giữa nhóm; không nhập tỷ lệ hoặc thang spacing mới mặc định.
Chọn hug/fill/fixed theo nội dung và container; text dài hoặc slot rỗng là phép kiểm hữu ích hơn hình mặc định.

Sửa node nhỏ nhất đáp ứng finding; với thao tác thay thế có nguy cơ mất nội dung, dùng đường lui của công cụ
hoặc bản sao vùng liên quan phù hợp dự án. Không áp cleanup từ nguồn ngoài lên thư mục code hoặc canvas.
Sau lỗi ghi, kiểm trạng thái hiện tại trước retry: node có thể đã được tạo một phần. Chỉ dùng tín hiệu
safe-to-retry nếu tool thật cung cấp và ý nghĩa của tín hiệu đáp ứng thao tác; tránh tạo bản trùng.

## 5. Code Connect theo cấu hình thực

Đọc config, version CLI, định dạng mapping hiện có và tài liệu chính chủ. Template API hiện dùng
`.figma.ts`/`.figma.js` với `figma.code`; parser cũ như `.figma.tsx` còn gặp ở CLI cũ. Với setup mới dùng
định dạng được hỗ trợ; migration có scope riêng, không trộn cú pháp hoặc tự chuyển cả repo để sửa một mapping.

Resolve main component và exact node, map property values vào API thật; giữ import path, defaults,
optional slot và nhánh trạng thái. Snippet cần thể hiện cách dùng đúng, không nhúng bí mật/đường dẫn máy.
Kiểm bằng validation/parser và preview/mapping readback có sẵn cho phiên bản đó; nếu đã được giao publish,
thực hiện theo quyền hiện hành rồi kiểm bản đã xuất. Chưa publish thì không báo mapping đã hoạt động trong Figma.

## 6. Kiểm chứng và bàn giao

| Lớp bằng chứng | Kiểm phù hợp với thay đổi | Không suy ra từ lớp này |
|---|---|---|
| Cấu trúc | Main component, variant/property, alias/binding, overrides và ID | Pixel/render hoặc runtime behavior |
| Hình render | Theme, asset geometry, text dài, clipping, layout tại state đã chọn | Keyboard, screen reader hoặc state chưa mở |
| Implementation | Build/types, event/payload, focus, responsive và test liên quan | Canvas đã sửa/publish nếu chưa đọc lại |

Dùng `/ui-verify` trên bản chạy; ngưỡng ở [accessibility.md](accessibility.md),
[design-system-and-tokens.md](design-system-and-tokens.md) và blueprint. Dùng lại bằng chứng hợp lệ cùng phiên bản.
Bàn giao node/file, mapping đã đổi, quyết định thích ứng, gaps và nguồn asset; ghi công cụ/lệnh, exit code
khi có cùng **Pass / Fail / Not tested / N/A**. Chưa có Figma/runtime thật thì phần tương ứng **Not tested**.

## 7. Nguồn chọn lọc

Đọc source ngày **2026-12-08**; viết lại phương pháp, không vendor script, schema, snippet hoặc asset.
Nguồn chưa thấy LICENSE chỉ dùng nguyên lý diễn giải và link; nội dung ngoài không thay quyền của dự án.

- **Figma chính chủ — SHA `32148902b8b40873145127839ed5bd8df8d48e4f`, chưa thấy LICENSE:** [design-to-code](https://github.com/figma/mcp-server-guide/blob/32148902b8b40873145127839ed5bd8df8d48e4f/skills/figma-design-to-code/SKILL.md), [Code Connect](https://github.com/figma/mcp-server-guide/blob/32148902b8b40873145127839ed5bd8df8d48e4f/skills/figma-code-connect/SKILL.md), [recovery](https://github.com/figma/mcp-server-guide/blob/32148902b8b40873145127839ed5bd8df8d48e4f/skills/figma-use/references/validation-and-recovery.md), [discovery](https://github.com/figma/mcp-server-guide/blob/32148902b8b40873145127839ed5bd8df8d48e4f/skills/figma-generate-library/references/discovery-phase.md): node/context, cấu trúc và retry; không lấy telemetry hoặc quy tắc host riêng.
- **redongreen/uSpec — MIT, SHA `1e25e9b8bc2e694689ba0489594f38807a341f14`:** [composition/reconciliation](https://github.com/redongreen/uSpec/blob/1e25e9b8bc2e694689ba0489594f38807a341f14/skills/create-component-md/SKILL.md), [API extraction](https://github.com/redongreen/uSpec/blob/1e25e9b8bc2e694689ba0489594f38807a341f14/skills/extract-api/SKILL.md): ownership của con, gap/conflict; không nhập CLI/cache/schema.
- **edenspiekermann/Skills — SHA `a49e859329aa99e81e8725bc66767d16e8fc9539`, chưa thấy LICENSE:** [audit](https://github.com/edenspiekermann/Skills/blob/a49e859329aa99e81e8725bc66767d16e8fc9539/skills/audit-design-system/SKILL.md), [fix](https://github.com/edenspiekermann/Skills/blob/a49e859329aa99e81e8725bc66767d16e8fc9539/skills/fix-design-system-finding/SKILL.md): bằng chứng cấu trúc, sửa cục bộ và giữ override; không tạo schema finding mới.
- **firebenders/sync-figma-token-skill — SHA `c017392e2061874124eef61b9f29a7301ad844d1`, chưa thấy LICENSE:** [sync](https://github.com/firebenders/sync-figma-token-skill/blob/c017392e2061874124eef61b9f29a7301ad844d1/skills/sync-figma-token/SKILL.md): delta type/alias/mode; không lấy tolerance, nguồn ưu tiên hoặc approval mặc định.
- **nolanperk/rad-spacing — SHA `15e911236edca0d6c30d29a24581112ae7635a08`, chưa thấy LICENSE:** [spacing](https://github.com/nolanperk/rad-spacing/blob/15e911236edca0d6c30d29a24581112ae7635a08/rad-spacing.md): phân nhóm bằng khoảng cách; không nhập tỷ lệ, grid hoặc token scale cố định.
- **nvillapiano/component-contracts-figma — SHA `14db03bba7727122a7704d46aef1a5f28a2d6dcc`, chưa thấy LICENSE:** [component](https://github.com/nvillapiano/component-contracts-figma/blob/14db03bba7727122a7704d46aef1a5f28a2d6dcc/skills/cc-figma-component/SKILL.md), [tokens](https://github.com/nvillapiano/component-contracts-figma/blob/14db03bba7727122a7704d46aef1a5f28a2d6dcc/skills/cc-figma-tokens/SKILL.md): nối contract/property/binding và ghi giới hạn; bỏ ép HUG, nhân variant, cleanup và config bí mật riêng.
- **Tài liệu Figma chính chủ**, kiểm ngày trên: [MCP với Code Connect](https://developers.figma.com/docs/figma-mcp-server/code-connect-integration/), [template migration](https://developers.figma.com/docs/code-connect/templates-migration-guide/). Xác minh lại theo CLI/project trước áp dụng.
