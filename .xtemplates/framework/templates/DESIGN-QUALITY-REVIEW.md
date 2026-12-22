---
title: Mẫu ghi nhận chất lượng thiết kế và bằng chứng UI
kind: template
updated: 2026-12-17
---

# Mẫu DESIGN-QUALITY-REVIEW.md

> Agent hoặc người thiết kế dùng sau khi nhìn bản chạy, trước khi trình MVP hoặc ứng viên hoàn thiện.
> Ghi trong task/PR hiện có; file riêng là tùy chọn khi cần nhiều ảnh hoặc nhiều luồng.
> Đây là rubric hỗ trợ quyết định, không phải cổng mới, chứng nhận accessibility hay lời duyệt của khách.
> Dùng cùng [brief](DESIGN-BRIEF.md), [quy trình](../06-design-ux/interface-design-workflow.md)
> và [biên bản thử tác vụ](TASK-TRIAL.md) khi có người dùng thật.

## Cách đọc

- Mỗi kiểm có trạng thái **Pass / Fail / Not tested / N/A**. N/A cần lý do; chưa chạy không phải N/A.
- Tự chấm chỉ để tìm điểm yếu. Không cộng điểm để che lỗi khiến tác vụ, bàn phím hoặc tiêu chí bắt buộc không đạt.
- Thang mô tả tùy chọn: **0** không dùng được; **1** lỗi lớn; **2** dùng được nhưng còn điểm yếu rõ;
  **3** đạt brief với bằng chứng; **4** có chất lượng nổi bật, giải thích được vì sao phù hợp.
  Chỉ chấm phần đã quan sát; không có ảnh/bản chạy thì để trống, ghi Not tested.
- Một font, màu, card hay gradient không tự quyết định chất lượng. Đối chiếu tác vụ, thương hiệu và quan hệ chính/phụ.
- Một ảnh đẹp không chứng minh thao tác đúng; axe xanh không chứng minh WCAG conformance;
  Lighthouse/lab không thay số đo field; self-score không thay thử tác vụ với người dùng.

```markdown
# Chất lượng UI — <tác vụ / phiên bản>

- Brief / acceptance: <đường dẫn hoặc đoạn trong SPEC>
- Phạm vi: <diff, route, component, state, theme; phần ảnh hưởng gián tiếp>
- Bản chạy: <commit hoặc mô tả cây chưa commit; URL dev/preview; ngày>
- Môi trường: <browser/OS, CSS viewport, DPR, font/fixture, theme, reduced-motion/zoom khi đã thử>
- Giới hạn: <điều chưa kiểm; dữ liệu mẫu; phạm vi bằng chứng cũ còn hợp lệ>

## Kết quả quan sát

| Chiều | Câu hỏi cần trả lời | Trạng thái | Điểm tùy chọn | Bằng chứng / vấn đề |
|---|---|---|---|---|
| Tác vụ và cấu trúc | Nhìn ra hành động chính, hiểu thứ tự thông tin và đi đến kết quả? | <...> | <...> | <test / bước / ảnh> |
| Phù hợp và bản sắc | Thiết kế có lý do từ nội dung, người dùng và thương hiệu? Có 1–3 lựa chọn nhận diện có chủ đích? | <...> | <...> | <quyết định trong brief + ảnh> |
| Typography và bố cục | Chữ, nhịp khoảng cách, alignment, mật độ, dữ liệu dài có rõ? | <...> | <...> | <ảnh ở kích thước thật> |
| Tương tác và phục hồi | Loading/empty/error liên quan có hành động tiếp theo; giữ dữ liệu khi lỗi? | <...> | <...> | <luồng + state> |
| Responsive và tiếp cận | Nội dung/thao tác còn đủ khi hẹp, zoom, keyboard và reduced motion? | <...> | <...> | <phép đã chạy; scanner + kiểm tay tách riêng> |
| Chất lượng triển khai | Token/component đúng hệ, không đổi hợp đồng ngoài phạm vi; tải mượt theo budget? | <...> | <...> | <diff, lệnh, trace hoặc Not tested> |

## Phản biện AI Slop

| Tín hiệu nghi vấn | Ngữ cảnh/tác vụ liên quan | Giữ hay sửa? | Rationale và bằng chứng |
|---|---|---|---|
| <pattern; ví dụ card lặp, gradient, hero chung, motion> | <brief criterion + viewport/state> | <giữ / sửa / Not tested> | <lý do theo sản phẩm, ảnh hoặc thao tác> |

- **Genericity test** — <nếu thay tên/logo, UI có thể thuộc bất kỳ sản phẩm nào? phần nào cần cụ thể hóa?>
- **Signature choices** — <1–3 quyết định tạo bản sắc, hoặc lý do không cần trang trí thêm>
- **False-positive check** — <pattern phổ biến nào vẫn phù hợp với tác vụ và vì sao?>

## Sửa theo tác động

| Vấn đề | Vị trí / điều kiện tái hiện | Ảnh hưởng tác vụ | Sửa / bằng chứng kiểm lại |
|---|---|---|---|
| <...> | <...> | <...> | <...> |

## Bằng chứng máy và thao tác

| Kiểm | Lệnh hoặc thao tác | Môi trường / phạm vi | Exit code hoặc kết quả | Artifact |
|---|---|---|---|---|
| <suite hiện có> | <lệnh thật> | <...> | <mã thật / Not tested> | <log> |
| Luồng chính | <bước + assert kết quả nhìn thấy> | <route/state> | <...> | <test/trace> |
| Visual | <ảnh đã xem; thay baseline có lý do> | <viewport/theme> | <...> | <ảnh/diff> |
| A11y tự động | <scanner + rule/tags thật> | <state đã quét> | <...> | <report> |
| Bàn phím/focus | <thao tác thật> | <widget/flow> | <...> | <ghi nhận> |
| Hiệu năng | <lab hoặc field; điều kiện và cỡ mẫu> | <luồng/URL> | <...> | <report> |

- Kết luận theo phạm vi: <đã đạt những tiêu chí nào, lỗi chặn nào còn, điều gì chưa đo>
- Việc tiếp theo: <chỉ việc cần thiết; người quyết milestone nếu đã được quy định>
```
