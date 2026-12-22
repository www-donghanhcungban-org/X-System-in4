---
name: tech-docs
description: Viết tài liệu kỹ thuật theo nhiệm vụ tutorial/how-to/reference/explanation, docs-as-code, executable examples, API/CLI reference và đồng bộ tài liệu với hành vi.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# tech-docs

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Xác định đối tượng, nhu cầu và kiến thức nền; phân biệt hướng dẫn học, thao tác, tra cứu và giải thích. Tìm nguồn thật (code, --help, schema, contract) và docs hiện hữu.
2. Chọn đường dẫn ngắn đến kết quả, prerequisites, bước copy được, kết quả mong đợi và lỗi thường gặp; reference chính xác theo phiên bản. Đừng copy secrets, dữ liệu thật hoặc suy đoán hành vi.
3. Chạy ví dụ trong môi trường an toàn, kiểm link/schema/snippet drift bằng công cụ sẵn có; đánh dấu lệnh chưa chạy và OS/version. Sinh docs từ nguồn duy nhất nếu đã có cơ chế.
4. Liên kết tài liệu với feature/ADR/release; ghi owner/update trigger, dùng /handover khi mục tiêu chuyển giao toàn phiên. Không tạo bộ docs thứ hai hoặc gate mới.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `10-workflow/documentation-workflow.md`
- `18-cross-cutting/docs-for-ai-agents.md`
- `18-cross-cutting/developer-experience.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://diataxis.fr/>.
