---
title: Mẫu DESIGN-BASELINE (prototype chạy được trình người duyệt)
kind: template
updated: 2026-12-18
---

# Mẫu DESIGN-BASELINE.md

> **Ai viết:** agent cùng người thiết kế, sau khi prototype qua bài kiểm trên nền tảng đích (web: bài kiểm trình duyệt). Khai `Duyệt thiết kế: khách` thì trình khách; khai `không` thì vẫn lập tệp này làm bằng chứng nhưng không trình. Quy trình: [Design-First](../06-design-ux/design-first-prototype-workflow.md) (ADR-0168).
> **Dùng khi nào:** thứ đem trình là prototype chạy được. Thứ đem trình là bản vẽ trong công cụ thiết kế thì dùng [`DESIGN-REVIEW.md`](DESIGN-REVIEW.md). Mỗi dự án chỉ có **một** tệp bằng chứng và đường dẫn của nó cố định từ lần trình đầu.
> **Đường dẫn:** `docs/design/DESIGN-BASELINE.md`. Bản sau sửa nội dung tại chỗ rồi (chỉ khi khai `khách`) trình lại; lịch sử nằm ở git và ở `history` của `docs/autopilot/DESIGN.json`.
> **Cổng dùng (chỉ khi `PROJECT.md` khai `Duyệt thiết kế: khách`):** commit tệp này cùng ảnh và manifest, rồi `xt.py stage design-submit --evidence docs/design/DESIGN-BASELINE.md`, commit và đẩy sổ. Khai `không` thì chỉ commit làm bằng chứng, không trình (lệnh tạo sổ và khoá dòng khai thành `khách`, ADR-0108). Người duyệt chạy ở terminal ngoài phiên agent: `xt.py stage approve --design --sha <bản trình> --note "<kênh + ngày + nhận xét>"`. Kiểm bằng `xt.py stage design-check --json`.
> **Máy khoá gì:** sổ ghi SHA commit và SHA-256 nội dung của **riêng tệp này**. Ảnh và mã nguồn không được băm, nên bảng dưới phải ghi SHA-256 của manifest. Sửa tệp này sau khi trình hoặc duyệt là khoá lại (ADR-0107).
> **Trong PLAN:** task dựng prototype và baseline gắn `(design: prototype)` để chạy được trước khi duyệt; task backend gắn `(design: yes; sau: <ID-task-prototype>)`; task giao diện làm sau duyệt gắn `(ui: yes)`.

```markdown
# DESIGN-BASELINE — <Tên dự án> · phiên bản <n>

## 1. Bản được trình

| Trường | Giá trị |
|---|---|
| Cách mở | <lệnh chạy và địa chỉ, ví dụ `pnpm prototype` → http://127.0.0.1:4173/> |
| Ai xem được | <chỉ máy này / bản xem có xác thực; không để công khai> |
| Commit của prototype | <SHA đầy đủ> |
| Manifest ảnh và tệp nguồn | <đường dẫn `manifest.json`> · SHA-256 <64 hex> |
| Dữ liệu | Tổng hợp. Lưu ở <đâu>, đặt lại bằng <cách> |
| Đề bài và hợp đồng | <DESIGN-BRIEF, SPEC, hợp đồng API: đường dẫn + commit> |

## 2. Hướng thiết kế đã chọn

- Phù hợp với ai và việc gì: <...>
- Một đến ba lựa chọn tạo bản sắc: <...>
- Phương án đã cân nhắc và lý do bỏ: <DESIGN-OPTIONS hoặc tóm tắt>

## 3. Luồng và trạng thái mời duyệt

| Luồng hoặc trạng thái | Địa chỉ hoặc các bước | Ảnh (hẹp · rộng) | Kết quả kiểm |
|---|---|---|---|
| <đăng nhập → tạo → xem lại> | <...> | <tệp ảnh> | <Đạt / Không đạt / Not tested> |
| <rỗng> | <?scenario=empty> | <tệp ảnh> | <...> |
| <lỗi rồi thử lại> | <?scenario=error> | <tệp ảnh> | <...> |
| <đang tải> | <?scenario=slow> | <tệp ảnh> | <...> |

## 4. Đã kiểm gì

| Phép kiểm | Kết quả | Lệnh hoặc bằng chứng |
|---|---|---|
| Biên nhận native nếu đã chạy | <đường dẫn và SHA-256 của manifest native riêng từng OS> | <lệnh check, SHA bản dựng, mã thoát> |
| Luồng chính trên bản native nếu có | <OS, bản dựng, thiết bị thật hoặc giả lập, kích thước> | <lệnh, exit code và ảnh> |
| Thử lại sau gián đoạn | <bước gián đoạn, trạng thái trước và sau> | <bằng chứng theo từng đích> |
| Luồng chính trên trình duyệt | <...> | <lệnh + exit code> |
| Bề rộng hẹp và rộng, không tràn ngang | <...> | <...> |
| Bàn phím và focus | <...> | <...> |
| Tiếp cận (quét tự động và kiểm tay ghi riêng) | <...> | <...> |
| Phản biện tính đại trà | <...> | <DESIGN-QUALITY-REVIEW> |
| Giả lập khớp hợp đồng API | <...> | <lệnh test> |

Phép chưa chạy ghi `Not tested` kèm lý do.

## 5. Prototype chưa chứng minh điều gì

- Giả lập: <đường API nào, ở tầng nào>.
- Chưa có: <backend, xác thực, phân quyền, lưu trữ bền, tải, bảo mật của bản thật>.
- Không dùng khoá, cơ sở dữ liệu, thanh toán, email hay dữ liệu người dùng thật: <xác nhận>.

## 6. Thay đổi so với bản trước

- <mục — lý do — theo nhận xét nào>

## 7. Điểm cần người duyệt quyết

- <...>

## 8. Nhận xét của người duyệt và cách xử lý

Sổ không có trạng thái "từ chối" (chỉ `none`, `awaiting_approval`, `approved`). Người duyệt yêu cầu sửa bằng cách **không** chạy lệnh duyệt và gửi nhận xét qua kênh đã ghi ở `--note`. Mỗi nhận xét thành một hàng dưới đây, nguyên văn, và có đúng một đầu ra có mã. Nhận xét chưa có hàng hoặc hàng còn `Mở` thì không trình lại.

| # | Nhận xét (nguyên văn) | Kênh · ngày · người | Trạng thái | Đầu ra có mã | Ghi chú |
|---|---|---|---|---|---|
| 1 | <...> | <kênh · YYYY-MM-DD · tên> | <Yêu cầu sửa / Đã sửa / Quyết không làm / Hỏi lại> | <T-NNN hoặc D-NNN> | <bản trình sau đã sửa ở đâu> |

- **Yêu cầu sửa:** mở task giao diện `(design: prototype; sau: <ID-task-prototype>)` trong PLAN, ghi mã `T-NNN` vào cột đầu ra. Chạy `stage design-reopen --reason "<tóm tắt>"` nếu sổ còn `awaiting_approval`, sửa, kiểm lại trên nền tảng đích, cập nhật mục 6 rồi trình lại (khai `khách`; khai `không` thì chỉ commit).
- **Quyết không làm hoặc đổi phạm vi:** ghi `xt.py loop decide …` để có `D-NNN` (kèm dữ kiện và phương án đường lùi), ghi mã vào cột đầu ra. Không bỏ nhận xét chỉ vì khó làm.
- **Hỏi lại:** nhận xét mơ hồ thì ghi câu hỏi vào cột ghi chú và gửi lại người duyệt; không đoán ý rồi trình lại.
- **Im lặng, mở địa chỉ, biểu tượng cảm xúc:** không phải duyệt và không phải nhận xét; không tạo hàng.
- Sửa mục này sau khi trình hoặc duyệt cũng là đổi tệp bằng chứng: máy khoá lại và phải trình lại (ADR-0107).
```

Ảnh và bản ghi thao tác chỉ chứa dữ liệu tổng hợp: không thông tin cá nhân, bí mật hay mã phiên. Tệp nằm ngoài Git thì ghi nơi lưu, SHA-256 và hạn giữ; không ghi thông tin đăng nhập vào đây.
