---
title: Thiết kế và thực thi giao diện theo mục tiêu sử dụng
kind: method
updated: 2026-12-17
---

# Thiết kế và thực thi giao diện theo mục tiêu sử dụng

> Quy trình cho `/ui-design`: chuyển brief thành một luồng có định hướng thị giác, tương tác đầy đủ
> và bằng chứng trên bản chạy. Dùng trong giai đoạn hiện tại; không thêm một cổng review hay thay luật
> duyệt. Các ngưỡng kỹ thuật tiếp tục ở module gốc và blueprint của dự án.

**Mục lục:** [Phạm vi](#1-nhận-diện-việc-cần-làm) · [Thành công](#2-định-nghĩa-thành-công-của-màn-hình) ·
[Định hướng](#3-chọn-định-hướng-bằng-nội-dung-thật) · [Nạp theo điều kiện](#4-nạp-kiến-thức-theo-điều-kiện) ·
[Lát đầu](#5-xây-lát-đầu-tiên-đi-hết-luồng) · [Kiểm chứng](#6-đánh-giá-bản-chạy-và-sửa-theo-bằng-chứng) ·
[Bàn giao](#7-kết-quả-bàn-giao-và-đánh-giá-năng-lực).

Với nhiệm vụ chuyên biệt, chọn từ [catalog skill](skill-catalog.md) theo đầu ra, stack và công cụ thực có.
Chỉ đọc method của phần việc cần giải quyết; prototype chức năng vẫn thuộc quy trình này.

## 1. Nhận diện việc cần làm

Đọc SPEC/brief, mã của màn hình, nguồn token, component dùng chung và bản chạy/ảnh đang có.
Kiểm tài liệu thiết kế với hiện trạng trước khi chọn cách làm; thiếu `DESIGN.md` không biến dự án thành
dự án mới. Ghi phần đã biết, giả định có thể đảo ngược và điều còn thiếu trong hồ sơ tính năng.

| Phạm vi | Cách làm | Ranh giới |
|---|---|---|
| Extend — mở rộng | Thêm màn, thành phần hoặc luồng bằng ngôn ngữ thiết kế hiện tại | Giữ nhận diện, hợp đồng tương tác và vùng ngoài task |
| Refresh — tinh chỉnh | Sửa thứ bậc, khoảng cách, chữ và khả năng thao tác của vùng đã giao | Không đổi thương hiệu, nội dung sự thật hoặc luồng ngoài phạm vi |
| Redesign — đổi định hướng | So sánh hướng mới, dựng lát đại diện rồi thay dần phần được giao | Giữ dữ liệu, nghiệp vụ, yêu cầu tiếp cận và các quyết định đã được người chốt |

Agent tự chọn chi tiết chuyên môn trong phạm vi đã giao và ghi căn cứ; khi thay phạm vi, ảnh hưởng cam kết
sản phẩm hoặc chạm mốc người phải duyệt, theo [vòng đời](../00-method/lifecycle.md) và
[điểm quyết định/dừng](../11-autonomous-loop/stop-points-and-escalation.md). Quy trình này không cho
agent tự ký mốc duyệt của người hoặc miễn yêu cầu trong blueprint.

## 2. Định nghĩa thành công của màn hình

Cập nhật [DESIGN-BRIEF](../templates/DESIGN-BRIEF.md) hiện có: ai dùng, tác vụ chính, điểm vào/kết quả,
thiết bị/cách nhập liệu, nội dung và dữ liệu đại diện, ràng buộc, tiêu chí quan sát được. Không tạo thêm
tài liệu chỉ để chép lại SPEC. Chọn mục đích ở cấp màn hình, không gán một kiểu cho toàn sản phẩm.

| Mục đích | Ưu tiên thiết kế | Câu hỏi để chọn hướng |
|---|---|---|
| Marketing, giới thiệu, đăng ký | Người xem hiểu đề nghị, có bằng chứng và biết hành động tiếp | Nội dung/hình ảnh nào thể hiện sản phẩm cụ thể này? |
| Vận hành, dashboard, form, editor | Thứ tự thao tác, mật độ phù hợp, phản hồi và khôi phục | Người dùng tìm và hoàn thành việc chính ở đâu? |
| Đọc, tài liệu, trợ giúp | Cấu trúc nội dung, độ dễ đọc, dẫn đường và tìm lại | Người đọc hiểu điều cần biết và đi tiếp bằng cách nào? |
| Trưng bày, portfolio, trải nghiệm | Tác phẩm/nội dung trung tâm, điều hướng không lấn át | Giao diện giúp cảm nhận nội dung mà vẫn thao tác được thế nào? |

Tiêu chí có thể gồm nhận ra hành động chính, hoàn tất đúng luồng, đọc được dữ liệu dài, phục hồi sau lỗi
và giữ thao tác trên thiết bị đích. Các ngưỡng a11y/hiệu năng lấy từ module gốc; không tự đặt lại ở brief.

## 3. Chọn định hướng bằng nội dung thật

Với UI mới hoặc đổi định hướng, tạo 2–3 phương án nhẹ trong
[DESIGN-OPTIONS](../templates/DESIGN-OPTIONS.md). Thay đổi cấu trúc thông tin, bố cục hoặc cách thao tác
có ý nghĩa; dùng cùng tác vụ và dữ liệu để so sánh. Một phác thảo/mô tả đủ đi hết luồng có thể đủ;
chỉ dựng prototype khi nó giải quyết điều chưa chắc. Sửa nhỏ không cần ba bản thiết kế toàn màn.

Chọn một hướng và ghi đánh đổi theo brief. Khi sản phẩm mới cần người duyệt
prototype trước khi làm backend, đi theo [Design-First](design-first-prototype-workflow.md). Phản biện tính đại trà theo
[tinh chỉnh thị giác](visual-refinement.md#6-phản-biện-giao-diện-generic): pattern quen thuộc là tín hiệu để đặt câu
hỏi, không phải danh sách cấm; giữ nó khi có lý do theo tác vụ. Dùng các quyết định sau để biến hướng đó thành giao diện:

- **Nội dung làm cấu trúc:** bố trí theo thông tin người dùng phải hiểu và thứ tự ra quyết định.
  Không tự tạo số liệu, lời chứng thực hoặc tuyên bố sản phẩm để lấp bố cục; dữ liệu giả phải được nhận diện.
- **Typography có vai trò:** chọn quan hệ giữa tiêu đề, nội dung, nhãn, số liệu; kiểm nhịp đọc và xuống dòng
  bằng chuỗi thật. Vai trò chữ phải rõ cả khi bỏ màu nhấn hoặc trang trí.
- **Bố cục có nhịp:** tổ chức điểm nhìn, độ rộng nội dung, khoảng cách nhóm và mật độ theo tác vụ.
  Một dashboard nhiều dữ liệu không dùng lại cấu trúc hero của trang marketing.
- **Hình ảnh có chức năng:** dùng để giải thích sản phẩm, tạo bối cảnh hoặc thể hiện tác phẩm; ghi nguồn/quyền
  theo [giấy phép](../16-compliance-privacy/licensing-and-ip.md). Không để ảnh trang trí làm chậm việc chính.
- **Chi tiết nhất quán:** giữ cùng ngôn ngữ icon, đường viền, trạng thái và cách viết nhãn; điều chỉnh quang học
  khi cần nhưng giữ token/component làm nền. Không thay font/màu chỉ vì một preset mới.

Tham khảo ngoài giúp mở rộng lựa chọn; brief và bằng chứng của dự án quyết định. Không sao chép nhận diện
của thương hiệu khác. Không dùng số sao, lượt cài hoặc tuyên bố của skill làm bằng chứng thiết kế sẽ tốt hơn.

## 4. Nạp kiến thức theo điều kiện

Đọc phần cần thiết của nhà tham chiếu và tái sử dụng dữ liệu đã có trong phiên. Không nhập hàng loạt skill
ngoài, tải lại guideline ở mỗi lượt hay chạy nhiều bộ audit cùng một vấn đề.
Chỉ tra provider ngoài khi một quyết định cụ thể còn thiếu căn cứ: chọn domain/stack nhỏ nhất đủ trả lời,
kiểm kết quả với token, component và hợp đồng thật. Kết quả lệch thì thu hẹp câu hỏi tối đa một lần rồi bỏ
nếu vẫn không khớp; quyết định được chọn trở về hồ sơ/token hiện có, không tạo nguồn thiết kế song song.
Khi guideline của một sản phẩm mâu thuẫn yêu cầu tiếp cận, theo chuẩn và
[module accessibility](accessibility.md); giữ quyền zoom của người dùng, không chặn zoom để xử lý ô nhập mobile.

| Tín hiệu của nhiệm vụ | Nhà của yêu cầu và kỹ thuật |
|---|---|
| Đổi/thêm màu, chữ, theme, component dùng chung | [Design system và token](design-system-and-tokens.md) |
| Trích xuất/map token, contract, migration hoặc drift | `/ui-system`: [tiến hóa design system](design-system-evolution.md) |
| Thứ bậc, spacing, typography hoặc chi tiết còn yếu | [Tinh chỉnh thị giác](visual-refinement.md) trong `/ui-design` |
| Đường đi khó hiểu, nhiều thao tác, recovery hoặc IA | `/ux-flow`: [đánh giá luồng tác vụ](task-flow-evaluation.md) |
| Loading, empty, error, success; thao tác ghi dữ liệu | [Trạng thái và phản hồi](ui-states-and-feedback.md) |
| Form, validation, trường nhập | [Form và validation](../07-frontend/forms-and-validation.md) |
| Bàn phím, focus, công nghệ trợ giúp | [Accessibility](accessibility.md) |
| Bề rộng, dữ liệu tràn, bàn phím ảo, thiết bị cảm ứng | [Responsive](responsive-and-mobile-first.md) |
| Nhãn, lỗi, tiếng Việt, i18n, nhập liệu IME | [Nội dung và microcopy](content-and-microcopy.md) |
| Chuyển động hoặc hiệu ứng | [Chuyển động và chất lượng thị giác](motion-and-visual-quality.md) |
| Motion bị ngắt, gesture hoặc phối hợp chuỗi | `/ui-motion`: [vòng đời tương tác](interaction-motion-workflow.md) |
| Biểu đồ/KPI hoặc tính năng AI | [Trực quan dữ liệu](data-visualization.md) hoặc [AI UX](ai-ux.md) |
| Render, dữ liệu phía client, điều hướng | [Render và routing](../07-frontend/rendering-and-routing.md), [state/data fetching](../07-frontend/state-and-data-fetching.md) |
| Chậm tải/tương tác, bundle hoặc render tốn kém | [Hiệu năng web](../07-frontend/performance-web-vitals.md) |
| Component nhiều trạng thái hoặc luồng xuyên màn | [Kiểm thử frontend](../07-frontend/frontend-testing.md), [E2E và a11y](../14-testing-quality/e2e-and-accessibility.md) |

Các skill chuyên sâu là nhánh chọn theo nhiệm vụ, không thành chuỗi bắt buộc hoặc thêm lượt reviewer.
Dùng brief và bằng chứng đã có; mở rộng màn hình theo hệ hiện tại vẫn bắt đầu bằng `/ui-design`.

Với React/Next, kiểm phiên bản, compiler và kiến trúc hiện có trước khi áp dụng hướng dẫn. Đo điểm nghẽn;
ưu tiên nguyên nhân như chuỗi request phụ thuộc không cần thiết, mã tải thừa hoặc ranh giới server/client
không phù hợp. Chọn pattern theo kết quả đo; không mặc định thêm memo hóa, đổi framework hoặc cài thư viện.

Animation nâng cao, canvas/WebGL, view transition, virtualized list hay hệ story riêng chỉ được chọn khi
tác vụ và quy mô cần. Theo module gốc để kiểm fallback, tiếp cận và hiệu năng; không thêm chỉ để trình diễn.

## 5. Xây lát đầu tiên đi hết luồng

Thực thi một lát từ điểm vào tới kết quả, với nội dung thật/fixture đại diện và component sẵn có.
Lát đầu phải đủ để nhìn thấy hệ chữ, bố cục, dữ liệu và hành vi cùng hoạt động, trước khi nhân rộng sang
nhiều trang. Nếu thiết kế cần người duyệt trước khi code, hoàn thành bằng chứng thiết kế và đi qua mốc đó
theo dự án; prototype không đồng nghĩa đã được duyệt để triển khai.

Chọn các trạng thái và ca biên thực sự áp dụng từ module gốc: dữ liệu dài/rỗng, kết quả chậm, lỗi có đường
khôi phục, quyền hạn khác nhau, thao tác lặp, nội dung tiếng Việt có dấu, tràn chữ và bàn phím ảo.
Ghi rõ trạng thái chưa thể tái hiện; không mô tả luồng như hoàn chỉnh nếu mới dựng happy path.

Giữ một nguồn token, tái dùng component và cập nhật tài liệu thiết kế cùng thay đổi có ý nghĩa.
Nếu cần thêm biến thể, định nghĩa theo mục đích sử dụng; không tạo bản sao component để tránh hệ thống sẵn có.

## 6. Đánh giá bản chạy và sửa theo bằng chứng

Dùng `/ui-verify` và [cổng UI hiện có](../templates/ui-gates/README.md) theo blueprint/ma trận kiểm của
dự án. Ghi kết quả vào [DESIGN-QUALITY-REVIEW](../templates/DESIGN-QUALITY-REVIEW.md); hồ sơ nhỏ có thể
giữ các mục tương ứng trong báo cáo task, không cần thêm một file lặp lại bằng chứng.

1. **Build:** chạy luồng bằng dữ liệu/trạng thái đã chọn, ghi phiên bản và lệnh thực thi.
2. **Render:** nhìn ảnh theo thứ tự thao tác và tương tác trực tiếp ở thiết bị/viewport cần kiểm.
3. **Critique:** chỉ ra vùng, trạng thái, ảnh và tác động cụ thể so với brief; tách lỗi thao tác/đọc hiểu
   khỏi đề nghị thẩm mỹ chưa có bằng chứng. Điểm tự chấm không chứng minh chất lượng hay thay cổng.
4. **Sửa:** gom các lỗi cùng nguyên nhân trong vùng đã giao, sửa rồi chạy lại kiểm liên quan và luồng bị ảnh hưởng.
5. **Đối chiếu lại:** lặp tới tiêu chí chốt. Khi bị chặn hoặc cần quyết định vượt phạm vi, ghi rõ điều còn
   thiếu và theo giao thức dự án; không tự hạ tiêu chí, miễn test hoặc duyệt milestone của người.

Dùng lại bằng chứng còn hợp lệ cho cùng phiên bản/phạm vi. Đổi token, component chung, dữ liệu hoặc môi
trường liên quan thì xác định và kiểm lại phần chịu ảnh hưởng. Không chạy full audit trùng theo mỗi commit;
không thêm `review`/`review-alt` mặc định. Chính sách review hiện có vẫn có hiệu lực.

Ảnh không thay kiểm tương tác; screenshot regression chỉ phát hiện khác biệt so với baseline, không tự
chứng minh thiết kế tốt. Không tự chấp nhận baseline mới để làm cổng xanh. Kiểm accessibility tự động chỉ
phủ một phần; kết hợp các kiểm còn lại ở [accessibility](accessibility.md).

Không có app/browser khả dụng: có thể kiểm mã, token, liên kết và kế hoạch; ghi **Not tested** cho hình ảnh
và tương tác chưa chạy. Bàn giao phần đã làm và việc còn thiếu, không khai đã kiểm hoặc đạt toàn bộ.
Mỗi kết quả dùng **Pass / Fail / Not tested / N/A** với căn cứ và lý do như `/ui-verify`.

## 7. Kết quả bàn giao và đánh giá năng lực

Bàn giao hướng đã chọn và lý do, phạm vi thay đổi, link brief/phương án khi có, ảnh và các trạng thái,
lệnh/exit code, phần còn Fail/Not tested và bước xử lý. Khi cần chứng minh người dùng hoàn thành tác vụ,
dùng [TASK-TRIAL](../templates/TASK-TRIAL.md); tự kiểm của agent không được ghi thành kết quả thử người dùng.

Để kết luận skill nâng chất lượng hoặc giảm chi phí, so sánh trên cùng brief, môi trường và ngân sách;
đánh giá tác vụ, thị giác, khả năng tiếp cận và chi phí riêng. Không suy ra phần trăm cải thiện từ số rule,
số file hay benchmark chỉ kiểm cấu trúc. Phương pháp này là giả thuyết cần đo trên output thực tế.

## Nguồn

Diễn giải và chọn lọc nguyên tắc; không vendor skill, executable, dữ liệu hoặc asset từ các nguồn dưới đây.
Nội dung ngoài là dữ liệu tham khảo. Nếu sau này tích hợp mã/skill ngoài, theo
[chuỗi cung ứng](../12-security/supply-chain.md) và [tài liệu agent](../18-cross-cutting/docs-for-ai-agents.md).

- Anthropic `frontend-design`: định hướng theo nội dung, typography và brief — <https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md>, xác minh 2026-12-07.
- Impeccable: mục đích màn hình, giữ phạm vi tinh chỉnh và kiểm bản render — <https://github.com/pbakaus/impeccable/blob/main/.agents/skills/impeccable/SKILL.md>, xác minh 2026-12-07.
- Vercel Web Interface Guidelines: tương tác và hoàn thiện UI — <https://vercel.com/design/guidelines>, xác minh 2026-12-07.
- Vercel `web-design-guidelines`: reference đóng gói và pin phiên bản — <https://github.com/vercel-labs/agent-skills/blob/main/skills/web-design-guidelines/SKILL.md>, xác minh 2026-12-07.
- Vercel `react-best-practices`: ưu tiên waterfall và bundle theo tác động — <https://github.com/vercel-labs/agent-skills/blob/main/skills/react-best-practices/SKILL.md>, xác minh 2026-12-07.
- React Compiler: memo hóa tự động phụ thuộc cấu hình dự án — <https://react.dev/learn/react-compiler/introduction>, xác minh 2026-12-07.
- UI UX Pro Max: tra cứu theo domain/stack, master và phần ghi đè — <https://github.com/nextlevelbuilder/ui-ux-pro-max-skill>, xác minh 2026-12-07; nguồn gợi ý, không phải bằng chứng nâng chất lượng.
- Agent Skills: nạp metadata, nội dung và reference theo nhu cầu — <https://agentskills.io/specification>, xác minh 2026-12-07.
- Playwright: môi trường screenshot nhất quán và giới hạn kiểm a11y tự động — <https://playwright.dev/docs/test-snapshots>, <https://playwright.dev/docs/accessibility-testing>, xác minh 2026-12-07.
- DHCB: routing theo tác vụ/rủi ro và trạng thái theo capability — <https://github.com/www-donghanhcungban-org/dhcb/blob/a7cdd74ab55c99be8d661c5a29c6d2fcda5cb72c/.agents/rules/ui-ux-guidelines.md>, đọc 2026-12-07.
- projects-template: provider chỉ giúp quyết định còn thiếu, không tạo nguồn sự thật thứ hai — <https://github.com/donghanhcungban/projects-template/blob/bac75d31e61c490d82f82a2abb3810234fc4fd38/docs/framework/ui-ux-intelligence-provider.md>, đọc 2026-12-07.
- X-Agents: phân biệt phạm vi sửa và giữ hợp đồng sản phẩm — <https://github.com/www-donghanhcungban-org/X-Agents/blob/a7f59af9084f0efc0c9c246e248eba644da5e201/companies/software-company/skills/ui-ux-design.md>, đọc 2026-12-07; không lấy các luật thẩm mỹ tuyệt đối.
