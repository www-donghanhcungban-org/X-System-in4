---
name: ui-design
description: Thiết kế và thực thi giao diện có chủ đích từ brief đến một luồng chạy được. Dùng khi xây màn hình mới, mở rộng thiết kế đang có, làm lại bố cục/typography, nâng chất lượng frontend hoặc người dùng nói "thiết kế UI/UX", "giao diện có bản sắc", "landing page có bản sắc", "redesign", "làm dashboard dễ dùng" hay /ui-design. Chọn hướng thị giác theo sản phẩm, giữ design system hiện hữu, xây một lát hoàn chỉnh rồi kiểm bản render.
argument-hint: "<màn hình hoặc luồng> [extend|refresh|redesign]"
---

# /ui-design — thiết kế có chủ đích, thực thi tới bằng chứng

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Với màn hình/luồng mới, đổi định hướng hoặc chưa rõ cách chọn thiết kế, đọc
`<FW>/06-design-ux/interface-design-workflow.md`. Với sửa nhỏ đã rõ phạm vi, dùng các bước dưới đây;
chỉ đọc phần phương pháp và reference cần để giải quyết điều còn thiếu.
Đây là kỹ năng thực thi trong giai đoạn hiện tại; quyền, cổng và mốc duyệt vẫn theo dự án.
Yêu cầu chỉ kiểm giao diện web đã chạy dùng `/ui-verify`.
Với đầu ra chuyên biệt, đọc `<FW>/06-design-ux/skill-catalog.md` để chọn theo nhiệm vụ, stack và công cụ:
Figma/native, nghiên cứu/đo lường, nội dung, chart/diagram, minh họa, brand, marketing/demo/store hoặc presentation.
Prototype chức năng vẫn thuộc `/ui-design`; không nạp cả catalog method vào mỗi task.

## 1. Hiểu bề mặt và phạm vi

1. Đọc brief/SPEC, mã UI, token, component và ảnh/bản chạy đang có của vùng cần làm.
   Có `DESIGN.md` thì đối chiếu với mã; thiếu file này không có nghĩa được thiết kế lại.
2. Chốt trong hồ sơ tính năng: mục đích màn hình, một tác vụ chính, thiết bị, tiêu chí thành công,
   và phạm vi **extend** (mở rộng), **refresh** (tinh chỉnh) hay **redesign** (đổi định hướng đã được giao).
   Dùng `<FW>/templates/DESIGN-BRIEF.md`; cập nhật brief hiện có, không tạo bản sao.
3. Tự quyết chi tiết chuyên môn trong phạm vi đã giao; ghi giả định còn thiếu và căn cứ chọn.
   Giữ các mốc chốt ý tưởng, sửa đổi hoặc duyệt thiết kế của người khi dự án yêu cầu.

## 2. Chọn hướng trước khi mở rộng mã

4. Với UI mới hoặc thay định hướng: phác **2–3 phương án nhẹ** theo
   `<FW>/templates/DESIGN-OPTIONS.md`, dùng cùng tác vụ, nội dung và trạng thái.
   So sánh cấu trúc thông tin/bố cục/cách thao tác; không dựng nhiều app hoàn chỉnh chỉ để chọn màu.
   Chọn một hướng bằng tiêu chí brief. Sửa nhỏ chỉ cần ghi lựa chọn tại vùng đổi.
5. Làm rõ thứ bậc chữ, nhịp khoảng cách, mật độ, điểm nhấn và vai trò hình ảnh bằng nội dung thật.
   Màn vận hành ưu tiên thao tác và khả năng quét; trang đọc ưu tiên hiểu; marketing ưu tiên quyết định.
   Giữ hệ token và component của dự án; thay đổi hệ thống chỉ trong phạm vi được giao.

## 3. Xây một lát hoàn chỉnh

Với hướng mới, chọn một màn đại diện theo `<FW>/02-profiles/README.md`. Dựng trực tiếp trong UI sản phẩm bằng
điều khiển sẵn có. Xem bản chạy với nội dung ngắn và dài trước khi nhân rộng. Trên khung hẹp, chọn lại thứ tự
thông tin và vị trí hành động theo tác vụ. So hai phương án trên cùng dữ liệu nếu chưa rõ hướng nào tốt hơn.
Sửa vấn đề lớn nhất quan sát được rồi kiểm lại đúng trạng thái đó. Ghi lựa chọn vào brief hiện có.
Chia sẻ vai trò token và hợp đồng dữ liệu giữa các client, giữ điều hướng, nhập liệu và vòng đời theo nền tảng.
Ưu tiên HTML/CSS hoặc control native trước khi thêm thư viện. Chỉ tách phần dùng lại khi có hành vi chung cụ thể.

6. Thực thi một luồng từ điểm vào tới kết quả với các trạng thái/ca biên áp dụng; dùng lại thành phần sẵn có.
   Xử lý dữ liệu dài/rỗng, phản hồi lỗi và nội dung tiếng Việt trước khi nhân rộng sang màn khác.
7. Đọc theo tín hiệu, không nạp cả bộ:

| Tín hiệu | Nhà tham chiếu dưới `<FW>` |
|---|---|
| Màu/chữ/component/theme | `06-design-ux/design-system-and-tokens.md` |
| Trích xuất/map token, contract, migration hoặc drift hệ thống | `/ui-system`; `06-design-ux/design-system-evolution.md` |
| Tinh chỉnh hierarchy, spacing, typography hoặc chi tiết thị giác | `06-design-ux/visual-refinement.md` |
| Đường đi khó hiểu, thao tác dài, recovery hoặc IA | `/ux-flow`; `06-design-ux/task-flow-evaluation.md` |
| Dữ liệu, mutation, form | `06-design-ux/ui-states-and-feedback.md`, `07-frontend/forms-and-validation.md` |
| Bàn phím, focus, responsive | `06-design-ux/accessibility.md`, `06-design-ux/responsive-and-mobile-first.md` |
| Tiếng Việt và nhãn/lỗi | `06-design-ux/content-and-microcopy.md` |
| Motion bị ngắt, gesture hoặc phối hợp nhiều phần tử | `/ui-motion`; `06-design-ux/interaction-motion-workflow.md` |
| Biểu đồ hoặc AI | Đúng module tương ứng trong `06-design-ux/README.md` |
| Tải chậm, bundle, render | `07-frontend/performance-web-vitals.md`, đo trước khi tối ưu |

Không tự thêm dependency/hiệu ứng chỉ để thể hiện kỹ thuật. Với React/Next, kiểm phiên bản và cấu hình
trước khi chọn pattern; không rải memo hóa hay đổi stack khi chưa có căn cứ.
Chỉ dùng skill chuyên sâu khớp việc còn thiếu; không chạy cả danh mục cho mọi task UI hoặc hỏi lại brief đã đủ.

## 4. Nhìn, sửa và chứng minh

8. Dùng `/ui-verify` cho web, công cụ UI của nền tảng cho native trên bản chạy và ma trận kiểm hiện hành. Đối chiếu ảnh, thao tác và trạng thái
   với brief bằng `<FW>/templates/DESIGN-QUALITY-REVIEW.md`; ghi vấn đề theo vùng và bằng chứng.
9. Sửa các vấn đề cùng nguyên nhân theo lô, chạy lại kiểm liên quan, nhìn lại vùng và luồng chịu ảnh hưởng.
   Lặp tới tiêu chí đã chốt; nếu bị chặn, ghi rõ phần còn thiếu và xử lý theo giao thức dự án.
   Không thêm `review`/`review-alt` mặc định, không thay hoặc hạ cổng bằng điểm tự chấm.
10. Bàn giao hướng đã chọn, thay đổi, ảnh/luồng, lệnh và exit code, cùng phần chưa đạt/chưa kiểm.
    Dùng **Pass / Fail / Not tested / N/A** đúng bằng chứng; UI chưa render là **Not tested** về thị giác.
    Dùng lại bằng chứng hợp lệ của cùng phiên bản, không chạy thêm audit trùng chỉ để đủ bước.
