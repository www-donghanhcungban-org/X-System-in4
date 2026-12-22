---
name: supply-chain
description: Bảo mật chuỗi cung ứng phần mềm, SBOM, SLSA provenance, dependency CVE/VEX, chữ ký artifact, ghim GitHub Actions, secret scanning và xác minh nguồn gói.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# supply-chain

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Kiểm kê lockfile, transitive deps, image, actions, script cài và artifact; đọc provenance, publisher, license theo thành phần và dữ liệu tải ra. Không thực thi mã ngoại lai chưa kiểm.
2. Chọn scanner/SBOM/signature hiện có; ghim theo digest/SHA khi phù hợp, cập nhật có kiểm soát. Xác minh chữ ký gắn identity, issuer và digest; SBOM không chứng minh không có CVE.
3. Phân loại finding theo version bị ảnh hưởng, reachability, exploitability, fix và exception có hạn/owner; không bỏ qua chỉ vì điểm thấp. Không in secrets; nếu lộ, ưu tiên revoke/rotate theo quy trình.
4. Test scanner/gate bằng fixture có finding và lỗi công cụ để tránh false green. Ghi công cụ/version/database timestamp, artifact digest và output; không thay gate/reviewer hay tự nâng deps ngoài scope.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `12-security/supply-chain.md`
- `12-security/secrets-management.md`
- `10-workflow/ci-cd-pipeline.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://slsa.dev/spec/v1.2/>.
