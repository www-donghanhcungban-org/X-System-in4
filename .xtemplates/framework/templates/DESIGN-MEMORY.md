---
title: Mẫu DESIGN-MEMORY (ghi nhớ thiết kế theo dự án)
kind: template
updated: 2026-12-17
---

# Mẫu DESIGN-MEMORY.md

> **Ai viết:** agent thiết kế giao diện, khi có hàng đủ điều kiện ghi (xem "Quy tắc" dưới). Quy trình: [Design-First §9](../06-design-ux/design-first-prototype-workflow.md#9-ghi-nhớ-thiết-kế-theo-dự-án).
> **Đường dẫn:** `docs/design-memory.md`, một tệp cho cả dự án, đã commit. Không phải sổ duyệt: bản nào đã được duyệt vẫn do `docs/autopilot/DESIGN.json` nói.
> **Đọc:** đầu mỗi task giao diện, chỉ các hàng liên quan tới màn đang làm.

## Quy tắc

- Mỗi hàng có **nguồn**: SHA baseline đã duyệt, mã T-NNN/D-NNN của nhận xét, hoặc mã hàng audit/task. Hàng không có nguồn thì không ghi.
- **Không ghi** dữ liệu người dùng thật, tên, email, số điện thoại, mã khách hàng, khoá, token, ảnh chụp có dữ liệu thật, hay nhận xét nguyên văn có thông tin cá nhân. Dữ liệu mẫu tổng hợp được phép.
- Hàng lỗi thời: ghi "Ngừng dùng <ngày>: <lý do>" vào cột ghi chú, không xoá.
- Lỗi tái diễn chỉ ghi từ lần xuất hiện thứ hai.

## Pattern đã duyệt

| Pattern | Dùng ở | Vì sao hợp | Nguồn |
|---|---|---|---|
| _ví dụ: bảng danh sách có bộ lọc chip và đếm theo nhóm_ | _màn Việc cần làm_ | _đọc nhanh, vừa màn hẹp_ | _SHA baseline `abc1234`_ |

## Pattern đã bác

| Pattern | Vì sao bị bác | Thay bằng | Nguồn |
|---|---|---|---|
| _ví dụ: biểu đồ tròn cho hơn 6 nhóm_ | _khó so sánh, nhãn chồng nhau_ | _thanh ngang xếp theo số_ | _T-0000 hoặc D-000_ |

## Lỗi tái diễn

| Lỗi | Số lần | Cách tránh | Nguồn |
|---|---:|---|---|
| _ví dụ: trạng thái lỗi làm mất khung trang_ | _2_ | _giữ thanh trên và menu, chỉ thay vùng nội dung_ | _AUD-UI-000_ |
