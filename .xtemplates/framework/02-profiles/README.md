---
title: Hồ sơ loại phần mềm
kind: index
updated: 2026-12-18
---

# 02 — Hồ sơ loại phần mềm

> Chọn **đúng một** hồ sơ chính khi `compose`. Hồ sơ = kiến trúc tham chiếu + stack mặc định + checklist đặc thù + cổng tương đương.

| Slug | Hồ sơ | Dùng khi |
|---|---|---|
| `web-app` | [Ứng dụng web](web-app.md) | Có UI trong trình duyệt **và** trạng thái phía server (tài khoản, CRUD, thanh toán, realtime nhẹ). Mặc định khi phân vân. |
| `mobile-app` | [Ứng dụng di động (iOS/Android, native & cross-platform)](mobile-app.md) | Phát hành qua App Store/Play; cần push, offline sâu, camera/sensor nền, biometrics; ký store, OTA có ký, a11y theo nền tảng. |
| `desktop-app` | [Ứng dụng desktop (Electron/Tauri/native)](desktop-app.md) | Cài trên Windows/macOS/Linux, truy cập tệp/phần cứng/OS; cần ký mã (Authenticode/notarize), auto-update có ký, sandbox IPC. |
| `static-site` | [Site nội dung tĩnh / tài liệu / landing](static-site.md) | Nội dung theo chu kỳ biên tập, người đọc không đăng nhập (biên tập viên dùng CMS vẫn thuộc đây, `PRF-STATIC-018`); build ra file tĩnh lên CDN; cổng là link check, CWV, SEO, CSP qua header hosting. |
| `api-service` | [Backend / API / dịch vụ](api-service.md) | REST/GraphQL/gRPC, job nền, microservice, BFF — không UI hoặc UI tách riêng; cổng = OpenAPI + RFC 9457 + p95 + contract test + container |
| `cli-tool` | [Công cụ dòng lệnh](cli-tool.md) | Chạy trong terminal bởi người, script, CI hay AI agent; hợp đồng là argv/stdin/stdout/exit code; cài qua checksum/chữ ký. |
| `library-sdk` | [Thư viện / SDK / package](library-sdk.md) | Mã được người khác `import` (npm/PyPI/crates/nội bộ); sản phẩm là API surface + types + semver; publish qua OIDC có provenance. |
| `data-ml` | [Data pipeline / ML system](data-ml.md) | Pipeline ETL/ELT, kho dữ liệu, feature, huấn luyện/serving/giám sát mô hình ML; LLM app → `ai-agent`, ghép thêm khi có fine-tuning |
| `ai-agent` | [AI agent (một agent, có tool, có người giám sát)](ai-agent.md) | Một agent LLM dùng tool, phiên ngắn, phạm vi hẹp, người dùng/operator giám sát; ánh xạ OWASP ASI01–10 |
| `agentic-system` | [Hệ agentic (đa agent, tự trị có giới hạn, chạy dài)](agentic-system.md) | ≥ 2 agent gọi nhau, chạy dài qua restart, trigger không người, side effect đối ngoại — cần durable execution, outbox, HITL theo tier, kill switch; ghép thêm `ai-agent` |
| `game` | [Game (client, server, live-ops)](game.md) | Game 2D/3D mọi nền tảng (client + server + live-ops); frame-time budget, server authoritative, store/rating, trẻ em; backend → ghép `api-service` |
| `blockchain` | [Blockchain / smart contract / dApp](blockchain.md) | Smart contract/dApp/ví giữ giá trị (EVM/Solana); audit + fuzz + key management bắt buộc; **chỉ dự án hợp pháp** — VN: crypto không phải phương tiện thanh toán |
| `embedded-iot` | [Nhúng / IoT / firmware](embedded-iot.md) | Firmware MCU/RTOS/Linux nhúng, thiết bị IoT có kết nối; secure boot, OTA rollback, MISRA/CERT, HIL, ETSI 303 645/CRA; cloud → ghép `api-service` |
| `monorepo` | [Monorepo nhiều thành phần (web + mobile + API)](monorepo.md) | ≥ 2 thành phần triển khai riêng chia sẻ code trong một repo; thêm ranh giới package, build graph/cache, Changesets, CODEOWNERS, CI affected — mỗi app vẫn ghép hồ sơ riêng. |

## Chọn lát đại diện và kiểm kết quả

Chọn một hàng cho mỗi đơn vị bị tác động. Ghi ngay vào SPEC hoặc brief hiện có, bỏ ca không liên quan.
Dùng cùng dữ liệu tổng hợp và kết quả nghiệp vụ cho các client. Giữ kiểm thử bắt buộc của từng hồ sơ.

| Hồ sơ | Lát đầu tiên | Ca kiểm trước khi nhân rộng |
|---|---|---|
| `static-site` | Từ trang vào tới nội dung hoặc hành động chính. Chọn điểm nhấn theo thương hiệu và tài sản có quyền dùng | Mở liên kết trực tiếp, kiểm tiêu đề dài, ảnh thiếu, trang chưa có tin và đường đọc khi tắt JavaScript |
| `web-app` | Tìm một bản ghi, sửa, lưu, mở lại | Quay lại từ chi tiết vẫn giữ bộ lọc và trang. Thử mạng chậm, phản hồi đảo thứ tự, gửi lặp và lỗi khi lưu. Giữ bản nháp khi có thể phục hồi |
| `mobile-app` | Tác vụ một tay trên màn nhỏ với bàn phím mở | Trên iOS thử quay lại bằng vuốt khi có điều hướng tương ứng, trên Android thử Back. Đưa app xuống nền rồi trở lại khi đang nhập. Kiểm chữ lớn, vùng an toàn và thao tác khi từ chối quyền |
| `desktop-app` | Hoàn tất tác vụ chỉ bằng bàn phím trong cửa sổ co hẹp | Kiểm Tab, phím tắt theo OS, Esc và trả focus. Đổi kích thước hoặc màn hình có tỉ lệ khác. Huỷ chọn tệp và đóng cửa sổ đang sửa phải giữ được dữ liệu theo lựa chọn người dùng |
| `api-service` | Dùng một client gọi hợp đồng và đọc lại kết quả | Theo [hợp đồng API](../08-backend/api-design.md), kiểm ca từ chối, lỗi giữa chừng và tác động của việc gửi lại. Đối chiếu cả dữ liệu đã ghi |

Với native, ghi bản dựng, OS, thiết bị hoặc giả lập, bước tái hiện và kết quả. Dùng kiểm thử UI của stack
trên từng đích đã cam kết. Ảnh viewport mobile trong trình duyệt chỉ chứng minh phần web.
