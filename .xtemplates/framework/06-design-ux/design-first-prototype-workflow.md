---
title: Design-First — prototype giao diện và duyệt thiết kế trước backend
kind: method
updated: 2026-12-18
---

# Design-First: prototype giao diện và duyệt thiết kế trước backend

> Phương pháp cho `/factory` và `/ui-design` khi sản phẩm mới có giao diện: dựng prototype chạy được bằng dữ liệu mẫu,
> để người có thẩm quyền duyệt đúng bản đó, rồi mới làm backend. Dùng cổng duyệt thiết kế có sẵn (ADR-0106…0108) và
> hai thẻ PLAN của ADR-0168; không thêm sổ hay trạng thái mới. G0–G8 vẫn là vòng đời của dự án
> ([lifecycle](../00-method/lifecycle.md)); đây là cách đi qua G4–G6 cho phần có giao diện.

**Mục lục:** [Chọn đường](#1-chọn-đường) · [Trình tự](#2-trình-tự) · [PLAN](#3-khai-trong-plan) ·
[Prototype](#4-hợp-đồng-của-prototype) · [Trình và duyệt](#5-baseline-trình-và-duyệt) ·
[Sau duyệt](#6-sau-khi-duyệt) · [Bằng chứng](#7-bốn-loại-bằng-chứng) · [Giới hạn](#8-giới-hạn-đã-biết) ·
[Ghi nhớ](#9-ghi-nhớ-thiết-kế-theo-dự-án) · [Chế độ gọn](#10-chế-độ-gọn-và-chặn-mở-rộng-phạm-vi) ·
[Nguồn](#nguồn).

## 1. Chọn đường

Chọn một đường cho mục tiêu đang làm và ghi lý do vào PLAN hoặc một quyết định D-NNN. Không chạy trọn quy trình cho
mọi thay đổi.

| Đường | Khi dùng | Cách đi |
|---|---|---|
| `design_first` | **Mặc định cho mọi việc có giao diện không tầm thường:** sản phẩm mới, tính năng thêm màn hoặc luồng, MVP, làm lại lớn, hoặc hợp đồng đòi duyệt thiết kế | Trọn tài liệu này |
| `existing_design_system` | Biến thể gọn của `design_first`: thêm màn hoặc luồng vào sản phẩm đã có hệ thiết kế, không quá hai API mới và một luồng | Chế độ gọn ([§10](#10-chế-độ-gọn-và-chặn-mở-rộng-phạm-vi)): kiểm kê và dùng lại token, component; brief gọn; prototype chạy được; kiểm |
| `fast_ui_change` | Sửa lỗi, nhãn, khoảng cách đã rõ phạm vi | Sửa trực tiếp; kiểm hồi quy vùng ảnh hưởng |
| `non_ui` | API, CLI, thư viện, đường ống dữ liệu | SPEC và hợp đồng; không dựng prototype |
| `uncertain` | Chưa đủ dữ kiện để biết có giao diện hay không | Ghi giả định; tìm hiểu ngắn hoặc hỏi một câu thiết yếu |

Với `design_first`, dòng `Duyệt thiết kế` trong `PROJECT.md` mặc định là `không` cho dự án tự dùng và là `khách` khi
có khách hoặc hợp đồng đòi duyệt (D-870, ADR-0169). Người duyệt, khi có, là chủ dự án hoặc khách hàng. Khi sổ
`docs/autopilot/DESIGN.json` đã có, dòng khai không nới được nữa (ADR-0108).

## 2. Trình tự

Chọn [lát đại diện theo hồ sơ](../02-profiles/README.md) trước khi mở rộng. Các chỉ dẫn về trình duyệt,
origin và viewport áp dụng cho giao diện web. Với mobile native và desktop native, chạy UI sản phẩm trên đích
đã chọn, cách ly mạng qua transport kiểm thử ngoài bản phát hành, chặn kết nối ngoài dự kiến và dùng bài kiểm UI
của nền tảng. Ghi OS, thiết bị và cấu hình cửa sổ vào baseline. Giữ cổng duyệt, kiểm riêng phần web nếu có.
Site tĩnh dùng chính trang dựng từ nội dung mẫu. Chỉ lập hợp đồng và giả lập cho API thực sự cần.

1. **Chốt đề bài.** Người dùng, tác vụ chính, phạm vi MVP, kịch bản nghiệm thu, dữ liệu mẫu, các trạng thái rỗng, lỗi
   và đang tải. Ghi vào [DESIGN-BRIEF](../templates/DESIGN-BRIEF.md) và SPEC.
2. **Chọn hướng.** Theo [quy trình thiết kế giao diện](interface-design-workflow.md). Hướng mới hoặc còn bất định thì
   so 2–3 phương án nhẹ bằng [DESIGN-OPTIONS](../templates/DESIGN-OPTIONS.md) trên cùng tác vụ và dữ liệu.
3. **Viết hợp đồng API nháp** cho đúng những gì màn hình cần (ví dụ OpenAPI). Prototype và backend cùng bám hợp đồng này.
4. **Dựng prototype** theo [§4](#4-hợp-đồng-của-prototype).
5. **Kiểm bằng trình duyệt.** Luồng chính, từng trạng thái, bề rộng hẹp và rộng, bàn phím; dùng `/ui-verify`. Phản
   biện tính đại trà theo [tinh chỉnh thị giác §6](visual-refinement.md#6-phản-biện-giao-diện-generic). Phép nào chưa
   chạy thì ghi `Not tested`, không ghi đạt.
6. **Lập baseline** theo [§5](#5-baseline-trình-và-duyệt); **trình chỉ khi khai `khách`**. Khai `không` thì commit
   baseline làm bằng chứng, không chạy `stage design-submit` (lệnh đó tạo sổ và khoá dòng khai thành `khách`, ADR-0108).
7. **Người duyệt quyết định** (chỉ khi khai `khách`). Trong lúc chờ, agent làm việc không phụ thuộc thiết kế. Khai
   `không`: tự xem prototype ở hai bề rộng, ghi điều đã xem vào baseline rồi làm tiếp.
8. **Làm backend và nối thật** theo [§6](#6-sau-khi-duyệt).

## 3. Khai trong PLAN

Máy chỉ giữ task khi `PROJECT.md` khai `khách` hoặc sổ `DESIGN.json` đã có. Khi không khai và chưa có sổ, các thẻ dưới
đây không có tác dụng, nên các đường khác ở §1 không bị ảnh hưởng.

| Thẻ trong ngoặc của dòng task | Dùng cho | Máy làm gì |
|---|---|---|
| `design: prototype` | Task dựng thứ đem trình: prototype, ảnh, baseline | Cho chạy trước khi duyệt, kể cả khi kèm `ui: yes` |
| `ui: yes` | Task giao diện làm sau khi duyệt | Giữ tới khi người duyệt |
| `design: yes` | Task backend, API, dữ liệu, hạ tầng phụ thuộc thiết kế | Giữ tới khi người duyệt |
| `design: no` hoặc không thẻ | Việc không phụ thuộc thiết kế | Không giữ |

```markdown
- [ ] `T-001` Prototype luồng ghi chú bằng dữ liệu mẫu (ui: yes; design: prototype; files: prototype/, src/notes-ui/) — Gate: `pnpm test:prototype`
- [ ] `T-002` Nghiệm thu trình duyệt và baseline (design: prototype; sau: T-001; files: docs/design/) — Gate: `python tests_e2e/pack_prototype.py`
- [ ] `T-003` API ghi chú theo hợp đồng (design: yes; sau: T-002; files: src/server.ts, test/) — Gate: `pnpm test`
- [ ] `T-004` Nối giao diện với API thật (ui: yes; sau: T-003; files: tests_e2e/) — Gate: `bash tests_e2e/preview.sh`
```

- Phụ thuộc viết bằng khoá `sau:`. Không viết `after: T-NNN`: bộ đọc PLAN báo đó là liên kết hỏng và chặn task
  (D-866, T-5729). Task backend vẫn phải mang `design: yes`; thẻ này giữ task mà không cần phụ thuộc nào đọc được.
- `design: prototype` phải đúng chữ. Giá trị khác `no` đều tính là giữ; khai lẫn `design: prototype` với
  `design: yes` cũng là giữ.
- Task bị giữ không vào `loop next` và `plan waves`; `loop record` cho nó trả exit 2. Task `sau:` một task đang bị
  giữ cũng chờ theo.
- Việc khác trong lúc chờ: `xt.py loop defer --task <ID> --reason …`. Khi chỉ còn task chờ duyệt, vòng lặp kết thúc
  ở `done-pending-human`.

## 4. Hợp đồng của prototype

1. **Chạy đúng mã giao diện của sản phẩm.** Giả lập đặt ở biên mạng (thay `fetch`, service worker hoặc server giả),
   không rẽ nhánh kiểu `if (prototype)` trong mã sản phẩm. Nhờ vậy bản được duyệt cũng là bản sẽ chạy với backend thật.
2. **Giả lập bám hợp đồng API và có test đối chiếu:** cùng đường, cùng mã phản hồi, cùng dạng dữ liệu. Thêm đường
   vào hợp đồng mà quên giả lập thì test đỏ.
3. **Chỉ dữ liệu tổng hợp.** Tài khoản demo dùng tên dành riêng như `example.test` (RFC 6761); ô mật khẩu không nhận
   mật khẩu thật. Không khoá thật, cơ sở dữ liệu thật, thanh toán, email, SMS hay công cụ phân tích.
4. **Tự nói mình là prototype.** Thanh báo luôn hiển thị, nêu dữ liệu lưu ở đâu và cách đặt lại.
5. **Mỗi trạng thái cần duyệt mở được bằng một địa chỉ:** có dữ liệu, rỗng, lỗi rồi thử lại, đang tải.
6. **Mã giả lập nằm ngoài cây nguồn phát hành và ngoài bản dựng.** Bản phát hành không có công tắc nào bật giả lập.
7. **Server xem thử chỉ nghe trên loopback và kiểm header `Host`.** Thiếu bước kiểm này, một trang web lạ có thể đọc
   nội dung qua DNS rebinding. Muốn cho người ngoài máy xem thì đặt sau một lớp xác thực.
8. **Chạy được khi chưa có backend,** kèm một bài nghiệm thu trình duyệt chặn mọi request ra ngoài origin.

Ví dụ chạy được: [gói `web-api-ts`](../templates/packs/web-api-ts/README.md) (`pnpm prototype`). Dự án không có gói dùng
[bộ giả lập biên mạng dùng lại](../templates/prototype-kit/README.md) thay vì tự viết lớp giả lập: năm kịch bản
(`default`, `empty`, `error`, `slow`, `flaky`) bằng `?scenario=`, giả lập ở `fetch` ngoài `src/`, khung bảng hợp đồng
sinh từ chính các tuyến giả lập, và bộ test chạy bằng `node --test`.

Prototype **không** chứng minh xác thực, phân quyền, cô lập tenant, độ bền dữ liệu, hiệu năng hay bảo mật của bản thật.

## 5. Baseline, trình và duyệt

Tệp bằng chứng là **một tệp đã commit**, lập theo [DESIGN-BASELINE](../templates/DESIGN-BASELINE.md). Máy ghi SHA
commit và SHA-256 nội dung của đúng tệp này vào `docs/autopilot/DESIGN.json`. Hai hệ quả:

- **Đường dẫn cố định từ lần trình đầu.** Các bản sau sửa nội dung tại chỗ; lịch sử nằm ở git và ở `history` của sổ.
- **Máy không băm ảnh hay mã nguồn.** Baseline phải ghi SHA-256 của manifest ảnh và của các tệp giao diện, để người
  duyệt lần ngược được: sổ → baseline → manifest → ảnh và tệp nguồn.

| Bước | Ai | Lệnh | Ghi chú |
|---|---|---|---|
| Trình (chỉ khi khai `khách`) | Agent | `xt.py stage design-submit --evidence <tệp>` | Cây sạch, tệp đã commit, không symlink. Sau đó commit và đẩy sổ. Khai `không` thì không chạy: lệnh tạo sổ và khoá dòng khai thành `khách` |
| Sửa khi đang chờ | Agent | `xt.py stage design-reopen --reason …`, sửa, commit, trình lại | Chỉ dùng được khi đang chờ duyệt |
| Duyệt | Người, ngoài phiên agent | `xt.py stage approve --design --sha <SHA> --note …` | Máy từ chối trong phiên agent, kể cả khi `stage_approval: agent` |
| Kiểm | Ai cũng được | `xt.py stage design-check [--json]` | Exit 0 đã mở, 1 đang khoá, 2 sổ hỏng |
| Đổi thiết kế sau khi duyệt (dự án `khách`) | Agent | Sửa tệp bằng chứng, commit, `stage design-submit` lại | Khoá lại ngay tới khi người duyệt bản mới |

Sổ chỉ có ba trạng thái: `none`, `awaiting_approval`, `approved`. Không có trạng thái "từ chối": khi người duyệt yêu
cầu sửa, họ không chạy lệnh duyệt và ghi nhận xét; agent mở lại, sửa rồi trình lại. Mở URL, bấm biểu tượng cảm xúc
hay im lặng đều không phải là duyệt. Tệp bằng chứng đổi dù một ký tự sau khi trình hoặc duyệt thì máy khoá lại.

## 6. Sau khi duyệt

- Backend làm theo hợp đồng API. Kiến trúc, mô hình đe doạ, migration có đường lùi và các cổng G5–G7 giữ nguyên:
  duyệt thiết kế không thay cổng kỹ thuật nào.
- Thay giả lập nghĩa là chạy server thật; mã giao diện không cần đổi. Kiểm lại luồng trên bản dev thật trước khi trình MVP.
- Lớp giả lập của prototype không đi vào bản thật. Trước khi hợp nhất vào sản phẩm đang chạy: xoá nó, hoặc chỉ bật bằng
  cờ tường minh và tắt ở production, và ghi D-NNN nêu lựa chọn. Phép thử trên hai sản phẩm thật (mỗi sản phẩm một cặp)
  cho thấy cả hai để lại lớp giả lập trong mã sản phẩm (xboss 255 dòng; dhcb một tệp `_prototype/mockApi.ts`) khi không
  có quy tắc này.
- Thay đổi không chạm thiết kế đã duyệt (sửa lỗi, nối API) không cần trình lại. Thay đổi bố cục, luồng hay nội dung
  chính thì cập nhật baseline và, **chỉ ở dự án khai `khách`**, trình lại (dự án khai `không` chỉ cập nhật baseline và
  commit, không chạy `stage design-submit`, vì lệnh tạo sổ và khoá dòng khai thành `khách`, ADR-0108). Ca nằm giữa hai
  loại: ghi D-NNN nêu vì sao không trình lại.

## 7. Bốn loại bằng chứng

| Loại | Chứng minh | Không chứng minh |
|---|---|---|
| Prototype: bài trình duyệt, ảnh, manifest | Luồng và trạng thái chạy được ở các bề rộng đã thử | Backend, bảo mật, dữ liệu thật |
| Duyệt thiết kế: sổ `DESIGN.json` | Một người có tên đã chấp nhận đúng bản đã trình | Người dùng cuối dùng được |
| Bản thật: CI, nghiệm thu, receipt triển khai | Hệ thống chạy đúng với dữ liệu và quyền thật | Thiết kế đúng nhu cầu |
| Thử với người dùng: kịch bản, kết quả từng người | Người thật làm được việc, mắc ở đâu | Chất lượng mã |

Không loại nào thay loại khác. Bộ quét tiếp cận tự động chỉ bắt được một phần lỗi; phần còn lại cần kiểm tay. Điểm
tự chấm của agent và ảnh chụp không phải là bằng chứng người dùng dùng được.

## 8. Giới hạn đã biết

- Máy khoá theo một tệp bằng chứng. Mã giao diện lệch khỏi bản đã duyệt mà baseline không đổi thì máy không tự thấy;
  so `sources` trong manifest với cây hiện tại là việc phải chủ động làm.
- Số đo so sánh có đối chứng với lát dọc UI/API cũ **chưa chứng minh hiệu quả** (báo cáo `docs/ops/DESIGN-FIRST-BENCH.md` của repo khung).
  Vòng 1 (phiên bản mô tả bằng lời giao): sáu cặp chấm mù cho Design-First hơn 3,5/50 điểm sử dụng (p = 0,28), hai cặp trên
  hai sản phẩm thật cùng chiều (+8, +4), chi phí bản dựng cao hơn 43–71 %. Vòng 2 (nhánh B′ dùng phương pháp, bộ giả lập và chế độ gọn của khung nhưng lời giao có hai chỉ dẫn lệch so với
  đường của khung, xem báo cáo mục 10 hạn chế 6; sáu cặp, tiêu chí chốt trước): hơn 0,67/50 điểm sử dụng và 1,33/25
  điểm thị giác, không có ý nghĩa thống kê (p = 0,81 và 0,41); chi phí bản dựng gấp **1,95 lần**, lượt đổi gấp 1,54
  lần; chức năng như nhau, số dòng mã như nhau (×1,03) nhưng B′ dùng 5–7 tệp so với 4 tệp của lát dọc. Không
  nói đường này cho thiết kế tốt hơn hay rẻ hơn. Phép đo không có người duyệt thiết kế nên không đo được lợi ích
  chính của cổng duyệt. Việc đặt làm mặc định là quyết định của chủ khung, không dựa trên số đo hiệu quả.
- Phản biện tính đại trà là heuristic và có thể báo nhầm; nó đặt câu hỏi, không tự đánh trượt.

## 9. Ghi nhớ thiết kế theo dự án

Để lần thiết kế sau không làm lại điều đã được duyệt, bị bác hay hỏng lặp lại, mỗi dự án có **một tệp đã commit**
`docs/design-memory.md`, tạo từ [DESIGN-MEMORY](../templates/DESIGN-MEMORY.md). Đây là trí nhớ của dự án, không phải sổ
duyệt: sổ `DESIGN.json` vẫn là nơi duy nhất nói bản nào đã được duyệt.

| Loại | Ghi gì | Nguồn bắt buộc |
|---|---|---|
| Pattern đã duyệt | Tên, nơi dùng, vì sao hợp | SHA bản baseline đã duyệt hoặc D-NNN |
| Pattern đã bác | Tên, vì sao bị bác, thay bằng gì | Mã nhận xét T-NNN/D-NNN của người duyệt |
| Lỗi tái diễn | Mô tả ngắn, số lần gặp, cách tránh | Mã hàng audit hoặc task đã sửa |

- **Đọc:** đầu mỗi task giao diện, chỉ nạp các hàng liên quan tới màn đang làm, không nạp cả tệp.
- **Ghi:** khi baseline được duyệt (pattern đã duyệt), khi một nhận xét của người duyệt thành T/D (pattern đã bác), và khi
  cùng một lỗi xuất hiện từ lần thứ hai (lỗi tái diễn). Hàng không có nguồn thì không ghi.
- **Không ghi:** dữ liệu người dùng thật, tên, email, số điện thoại, mã khách hàng, khoá, token, ảnh chụp màn hình có
  dữ liệu thật, hay nội dung nhận xét nguyên văn có thông tin cá nhân. Dữ liệu mẫu tổng hợp của prototype được phép.
- **Bỏ hàng:** hàng đã lỗi thời thì gạch bằng "Ngừng dùng" kèm ngày và lý do, không xoá, để lịch sử còn trong git.

## 10. Chế độ gọn và chặn mở rộng phạm vi

Phép đo vòng 1 (phiên bản mô tả bằng lời giao, chưa phải đường của khung) thấy Design-First tốn thêm 43–71 % chi phí và
để dấu chân lớn hơn trên sản phẩm thật (xboss 8 tệp +1416 dòng so với 7 tệp +912; dhcb 14 tệp +1312 so với 8 tệp +886);
quan sát cho thấy agent sửa lại trang cũ và dựng API không ai yêu cầu, nhưng phần nào của chi phí do đó thì chưa đo. Chế độ
gọn cắt đúng các khoản đó mà **không bỏ** prototype chạy được, các trạng thái, kiểm bằng trình duyệt và cổng duyệt.

**Dùng chế độ gọn khi** tính năng thêm vào sản phẩm đã có, cần **không quá hai API mới** và **một luồng** (một màn
chính cùng các màn con của nó). Ngoài ngưỡng đó, hoặc sản phẩm mới, đi đường đầy đủ ở §2. Ghi `lite` vào PLAN hoặc D-NNN.

| Khoản | Đường đầy đủ | Chế độ gọn |
|---|---|---|
| Hợp đồng API | Tài liệu riêng (ví dụ OpenAPI) | Một bảng ở đầu brief; sinh khung từ tuyến giả lập bằng [bộ giả lập](../templates/prototype-kit/README.md) (`contractTable`) |
| Phương án thiết kế | 2–3 phương án khi hướng còn bất định | Một hướng, dùng token và component sản phẩm đã có |
| Brief | [DESIGN-BRIEF](../templates/DESIGN-BRIEF.md) đủ mục | Người dùng, tác vụ chính, dữ liệu dài/rỗng, tiêu chí thành công; tối đa một trang |
| Kiểm | Mọi trạng thái, hai bề rộng, bàn phím | Như cũ: **không cắt khoản này** |

**Chặn mở rộng phạm vi (áp cho cả hai đường):**

1. **Đọc trước khi dựng.** Mở hai trang anh em gần nhất của sản phẩm, ghi lại bố cục, component và cách gọi API đang
   dùng. Cái gì sản phẩm đã có thì dùng lại, không dựng bản mới song song.
2. **Không refactor trang cũ trong lát prototype.** Chỉ được sửa tệp cũ ở đúng chỗ gắn lối vào (đường dẫn, mục menu,
   một dòng đăng ký). Muốn dọn trang cũ thì làm task khác, sau khi duyệt, có Gate riêng.
3. **Ngân sách dấu chân khai trước.** Brief ghi số tệp và số dòng thêm dự kiến; giá trị khởi điểm đề xuất là mức của lát
   dọc đo ở vòng 1, khoảng 7–8 tệp và dưới 900 dòng cho một tính năng hai API (con số khởi điểm, chưa được kiểm ở dự án
   của bạn). Vượt 15 % thì dừng, nêu lý do trong D-NNN rồi mới đi tiếp.
4. **Không dựng thứ chưa được giao.** API, màn hoặc trường không có trong brief thì không làm, kể cả khi "tiện tay".
5. **Một kịch bản kiểm duy nhất** cho giả lập và bản thật (xem README của bộ giả lập), đừng viết hai.
6. **Dừng sớm khi gần trần lượt.** Đến khoảng 80 % trần lượt của agent mà luồng chính chưa chạy, ghi phần còn thiếu vào
   PROGRESS và chuyển task, không nén bước kiểm để kịp.

Chế độ gọn chưa được đo riêng. Vòng 2 đo nhánh B′ có dùng chế độ gọn (lời giao có lệch, một cặp dùng nó ở đề có 6 API) và thấy
chi phí vẫn cao hơn lát dọc (bản dựng 1,95 lần, lượt đổi 1,54 lần), nên không khai chế độ gọn là đủ để hạ chi phí về
mức lát dọc.

## Nguồn

Mọi nguồn dưới đây đọc ngày 2026-12-17.

- GOV.UK Service Manual, [Making prototypes](https://www.gov.uk/service-manual/design/making-prototypes) (cập nhật
  2016-10-18): bảo vệ prototype bằng mật khẩu; không chép mã prototype thành dịch vụ thật.
- Mock Service Worker, [tài liệu](https://mswjs.io/docs/): thư viện giả lập API chặn request "on the network level".
  Đây là tiền lệ cho việc đặt giả lập ở biên mạng; kết luận "mã sản phẩm không cần nhánh riêng" là của khung.
- Vite, [GHSA-vg6x-rcgg-rjx6](https://osv.dev/vulnerability/GHSA-vg6x-rcgg-rjx6) (CVE-2025-24010): server phát triển
  thiếu kiểm `Host` bị đọc trộm qua DNS rebinding.
- IETF, [RFC 6761](https://www.rfc-editor.org/rfc/rfc6761.html) (02/2013) §6.2 và §6.5: `test.` và `example.` là tên
  dành riêng.
- Playwright, [Accessibility testing](https://playwright.dev/docs/accessibility-testing): kiểm tự động chỉ phát hiện
  một phần vấn đề tiếp cận.
- W3C, [WCAG 2.2](https://www.w3.org/TR/2024/REC-WCAG22-20241212/) (Recommendation, bản 2024-12-12).
