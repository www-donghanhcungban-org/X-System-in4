---
name: doc-intelligence
description: Xử lý tài liệu PDF scan, OCR, layout/table extraction, document intelligence, page provenance, confidence và đối soát dữ liệu trích xuất.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# doc-intelligence

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Xác định format, dữ liệu cần lấy, quyền, ngôn ngữ, layout và chất lượng; kiểm text layer trước OCR. Dùng parser/sandbox hiện có, giới hạn file/page/time, không thực thi macro/script.
2. Giữ page, vị trí, source ID/version, text thô và cấu trúc table/row/cell; tách OCR confidence khỏi đúng nghiệp vụ. Không tự điền ô thiếu, chữ mờ hoặc số tiền không chắc.
3. Chuẩn hóa có quy tắc ngày/đơn vị/locale, validate totals/constraints, đối chiếu hình trang cho bảng khó; ghi vùng không đọc, uncertainty và hàng cần kiểm thủ công.
4. Thử scan nghiêng/mờ, nhiều cột, bảng gộp, trang trống, ngôn ngữ khác và file lỗi bằng fixture được phép. Đo exact field/table match và chi phí; kiểm license model/weights và egress trước khi chọn công cụ.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `08-backend/files-and-media.md`
- `13-ai-engineering/data-and-fine-tuning.md`
- `14-testing-quality/test-data-and-fixtures.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://github.com/microsoft/markitdown>, <https://github.com/PaddlePaddle/PaddleOCR>.
