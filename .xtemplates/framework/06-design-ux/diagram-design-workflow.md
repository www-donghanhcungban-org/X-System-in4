---
title: Thiết kế sơ đồ từ quan hệ và trạng thái có căn cứ
kind: method
updated: 2026-12-08
---

# Thiết kế sơ đồ từ quan hệ và trạng thái có căn cứ

> Phương pháp cho `/ui-diagram`: chuyển kiến trúc, quy trình, state machine hoặc tài liệu có sẵn
> thành sơ đồ đọc được, giữ nghĩa và có nguồn chỉnh sửa. Ngưỡng tiếp cận, kiểm UI và quyền thao tác
> tiếp tục theo module gốc và dự án; phương pháp này không thêm cổng duyệt.

**Mục lục:** [Hợp đồng](#1-hợp-đồng-nội-dung-và-đầu-ra) · [Chọn dạng](#2-chọn-dạng-theo-câu-hỏi) ·
[Mô hình](#3-mô-hình-ngữ-nghĩa-trước-bố-cục) · [Bố cục](#4-bố-cục-và-đường-nối) ·
[Rút gọn](#5-import-rút-gọn-và-bản-chi-tiết) · [Tiếp cận](#6-tiếp-cận-và-xuất-bản) ·
[Kiểm chứng](#7-kiểm-chứng-và-bàn-giao) · [Nguồn](#8-nguồn-chọn-lọc).

## 1. Hợp đồng nội dung và đầu ra

Đọc brief, source diagram và phần SPEC/code/tài liệu có thẩm quyền. Ghi câu hỏi người đọc cần trả lời,
đối tượng đọc, phạm vi hệ thống, thời điểm/phiên bản và phần chưa biết. Phân biệt hệ thống hiện tại,
đề xuất và ví dụ giả định ngay trên caption; không trình bày trạng thái dự kiến như hiện trạng đã chạy.

Chốt định dạng sửa được, kích thước sử dụng, độ chi tiết và nơi xuất trước khi vẽ. Dùng renderer mà
dự án/host hỗ trợ: Mermaid, công cụ diagram, SVG hoặc format nguồn hiện có. Không cài gói hay gọi
dịch vụ mới chỉ để khớp upstream. Sơ đồ nhỏ dùng text/table nếu chúng trả lời câu hỏi rõ hơn.
Biểu đồ số liệu/KPI/trục/series theo [data-visualization.md](data-visualization.md);
minh họa cảm xúc hoặc cơ chế vật thể theo [interface-illustration-workflow.md](interface-illustration-workflow.md).

## 2. Chọn dạng theo câu hỏi

| Điều người đọc cần hiểu | Dạng phù hợp | Chi tiết quyết định ý nghĩa |
|---|---|---|
| Ai gọi ai, thứ tự và phản hồi | Sequence | Participant, thứ tự, đồng bộ/bất đồng bộ, lỗi hoặc timeout |
| Rẽ nhánh theo điều kiện | Flow/process | Điều kiện trên nhánh, điểm hợp, kết thúc và nhánh ngoại lệ |
| Một đối tượng chuyển trạng thái | State machine | State, event, guard, retry/cancel, trạng thái kết thúc |
| Thành phần và ranh giới hệ thống | Architecture | Vai trò, dependency, hướng dữ liệu, trust/deployment boundary |
| Dữ liệu đi qua xử lý nào | Data flow | Input/output, biến đổi, queue/capacity khi có nguồn |
| Quan hệ cha con hoặc tầng kiểm soát | Tree/layer | Kiểu quan hệ, thứ tự tầng và phần giao nhau thực sự |

Chọn theo quan hệ, không chọn theo hình hộp đang có. Hai nhánh so chính sách nên giữ cùng điểm bắt đầu
và chỉ rõ điểm khác đầu tiên. Tách `pass`, `fail`, `skipped`, `not reached` khi tài liệu phân biệt chúng;
không tô chung một màu thành một trạng thái. Không ép timeline thành flow nếu thời lượng là thông tin chính.

## 3. Mô hình ngữ nghĩa trước bố cục

Ghi ngay trong source hoặc hồ sơ hiện có; bảng nhỏ đủ dùng, không sinh schema/registry mới mặc định.

| Thành phần | Điều cần ghi |
|---|---|
| Node/state | ID ổn định, tên, loại, nguồn và điều chưa xác minh |
| Edge/transition | Đầu/cuối, hướng, loại quan hệ, event/điều kiện nếu có |
| Group/boundary | Tiêu chí thuộc nhóm; chứa nhau có thật hay chỉ để bố cục |
| Legend | Màu, nét, mũi tên và ký hiệu mang nghĩa gì |
| Claim | Kết luận sơ đồ cần chứng minh và nguồn hỗ trợ |

Đọc lại một đường từ đầu tới cuối bằng lời. Mỗi arrow phải có nghĩa xác định; vị trí gần nhau không
chứng minh dependency. Không suy diễn quan hệ từ tên file hay screenshot rồi ghi thành sự thật.
Với state machine, so event/guard với spec; phân biệt trạng thái chờ, xử lý, lỗi và kết thúc áp dụng.
Giữ nguyên proper noun/identifier cần đối chiếu; giải nghĩa thuật ngữ cho người đọc hỗn hợp.
Thiếu dữ kiện thì đánh dấu unknown và xử lý phần có căn cứ trong phạm vi đã giao.

## 4. Bố cục và đường nối

Đặt hướng đọc theo ngữ cảnh và giữ nhất quán. Gom vùng theo ranh giới thật, căn khoảng cách để nhận ra
nhóm mà không cần thêm hộp. Ưu tiên đường chính, đặt ngoại lệ gần điểm phát sinh; không chuyển lỗi
ra ngoài canvas chỉ để đường chính đẹp. Chọn connector thẳng, gấp khúc hoặc cong theo khả năng đọc.

- Đặt nhãn sát đối tượng được mô tả; edge label không đè lên arrowhead hoặc thành node.
- Dùng điểm nối tách được ở fan-in/fan-out; giao đường không mang nghĩa nối cần thể hiện rõ.
- Không route xuyên node không liên quan; kiểm đường hồi, self-loop và cặp edge ngược chiều.
- Giữ padding nhãn theo font thực, dấu tiếng Việt, từ dài và kích thước xuất; đo lại sau đổi ngôn ngữ.
- Dùng màu/nét theo vai trò và thêm label/ký hiệu; không dùng màu làm kênh nghĩa duy nhất.
- Chia overview/detail khi quan hệ không còn đọc được ở kích thước đích; tránh thu nhỏ chữ để nhét hết.

Không áp trần node/arrow, palette, font hoặc mật độ của một tác giả cho mọi dự án.
Tính đúng và khả năng truy vết quan hệ quyết định mức chi tiết; số lượng chỉ là tín hiệu để xem lại bố cục.

## 5. Import, rút gọn và bản chi tiết

Đối chiếu source trước khi đổi renderer: ID, label, edge, thứ tự, container, legend và notes mang nghĩa.
Không coi parser chạy thành công là đã giữ toàn bộ thông tin; kiểm phần format đích không biểu đạt được.
Nếu cần rút gọn, bỏ trang trí trước; chỉ gộp bản sao khi vai trò và quan hệ tương đương có căn cứ.
Giữ multiplicity như `Worker ×N` khi N đã biết; không mất exception, guard hoặc trust boundary quan trọng.

Ghi **sổ biến đổi** cạnh artifact: node/edge giữ nguyên, rename, gộp, bỏ, lý do và nơi xem chi tiết.
Ví dụ `6 worker → 1 nhóm; giữ nhãn số lượng; retry riêng vẫn ở bản chi tiết` minh bạch hơn tổng số node.
Không tự bỏ monitoring, security hoặc notes vì chúng có vẻ phụ; chúng có thể là câu hỏi chính của sơ đồ.
Overview và detail dùng cùng ID/tên; thay một nơi thì đối chiếu nơi còn lại, tránh hai mô hình mâu thuẫn.

## 6. Tiếp cận và xuất bản

Theo [accessibility.md](accessibility.md): sơ đồ có thông tin cần tên ngắn và bản mô tả bằng văn bản
đủ truyền đạt quan hệ/trình tự/ngoại lệ; sơ đồ phức tạp không chỉ có câu alt mô tả hình dáng.
Đặt mô tả dài hoặc bảng quan hệ cạnh sơ đồ, có liên kết rõ ràng nếu ở chỗ khác.
Với SVG, dùng tên/description phù hợp cách nhúng, ID không trùng khi có nhiều instance và đọc thử cây
accessibility. Hình chỉ trang trí có thể bị ẩn khỏi assistive technology; không ẩn thông tin thiết yếu.

Nếu tương tác làm lộ thêm nghĩa, cung cấp đường dùng bàn phím, focus và bản đọc không phụ thuộc hover.
Bản PNG/PDF cần chứa nghĩa thiết yếu ở trạng thái tĩnh hoặc kèm mô tả tương đương. Giữ source sửa được;
kiểm font, clipping, viewBox, line wrap và link của chính file xuất. Không tuyên bố vector/searchable hay
accessible PDF chỉ từ việc xuất thành công; kiểm đặc tính thực hoặc ghi chưa kiểm.

## 7. Kiểm chứng và bàn giao

So node/edge/guard với nguồn, đọc thử happy path và ngoại lệ có trong scope. Inspect bản render ở
kích thước dùng thật, cả màn hình hẹp nếu nhúng web; kiểm text, giao đường, arrowhead và legend.
Dùng `/ui-verify` cho diagram tương tác hoặc nhúng UI; dùng renderer/export checks sẵn có cho artifact.
Không chạy script upstream chưa xem hoặc thêm reviewer/gate mặc định. Dùng lại bằng chứng còn hợp lệ.

Bàn giao source, file xuất, mô tả văn bản, sổ biến đổi, phiên bản nguồn và giới hạn đã biết.
Ghi **Pass / Fail / Not tested / N/A**, lệnh/exit code khi có. Source đúng nhưng chưa render thì kiểm
thị giác vẫn **Not tested**; bản xuất chưa mở không được báo đã kiểm. Không đổi baseline để che mất nghĩa.

## 8. Nguồn chọn lọc

Xác minh 2026-12-08; diễn giải phương pháp nguyên gốc, không nhập template, script hoặc asset upstream.

- Cathryn Lavery, `diagram-design`, MIT, © 2025; commit `1bb5245b95b6c61cc66e616e13005cb8ded7ad36`.
  Đọc `skills/diagram-design/SKILL.md`, `references/semantic-patterns.md`, `references/layout-budget.md`,
  `references/output-spec.md` dưới cùng skill và `LICENSE` tại [nguồn ghim](https://github.com/cathrynlavery/diagram-design/tree/1bb5245b95b6c61cc66e616e13005cb8ded7ad36).
  Nhận chọn semantics và sổ biến đổi; bỏ palette/font, trần số lượng, renderer và checkpoint bắt buộc.
- [W3C WAI — Complex Images](https://www.w3.org/WAI/tutorials/images/complex/): mô tả ngắn đi cùng
  bản thay thế đầy đủ cho thông tin phức tạp; đối chiếu cách nhúng theo module tiếp cận của dự án.
