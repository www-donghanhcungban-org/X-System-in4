---
title: Chọn skill chuyên môn theo nhiệm vụ toàn khung
kind: index
updated: 2026-12-08
---

# Catalog skill toàn khung

Tổng 58 entrypoint, gồm 24 thiết kế/frontend/UX (xem [catalog UI/UX](06-design-ux/skill-catalog.md)), 16 skill nền và 18 chuyên môn bổ sung. Các skill nền giữ nguyên vai trò: /factory, /autopilot, /blueprint, /complete, /research, /adr, /debug, /tdd, /gate, /review, /audit, /upgrade, /migrate-db, /optimize, /incident, /handover.

- Chọn theo mục tiêu, loại dự án, hệ thống thật và đầu ra; bắt đầu bằng skill chính, nạp thêm chỉ khi cần một năng lực riêng.
- Thân skill là workflow ngắn; đọc module liên quan khi cần. Không chèn toàn catalog vào context mọi lần, không tự cài tool/SDK, không tạo pipeline bắt buộc hoặc đổi reviewer/gate.
- Khi thiếu năng lực hoặc tool không có, nghiên cứu nguồn sống và xác minh công cụ/quyền trước khi dùng. Không coi catalog là bảo chứng chất lượng hay tuân thủ.
- /research tìm nguồn/quyết định công nghệ; /adr ghi quyết định có ảnh hưởng kiến trúc; /debug xử lý lỗi có tái hiện; /tdd giữ vòng đỏ-xanh; /gate và chính sách PR giữ kiểm chứng/phát hành. Specialist không thay thế các skill nền này.

## Sản phẩm và kiến trúc

| Skill | Dùng khi | Module đọc thêm |
|---|---|---|
| `/product-spec` | Đặc tả nghiệp vụ, phạm vi MVP, quy tắc domain, glossary, acceptance criteria, phân rã use case và ưu tiên yêu cầu mâu thuẫn; tạo spec kiểm chứng được. | [specification](17-product-project/specification.md), [discovery-and-requirements](17-product-project/discovery-and-requirements.md), [risk-and-assumptions](17-product-project/risk-and-assumptions.md) |
| `/architecture-design` | Thiết kế ranh giới module/service, bounded context, dependency direction, kiến trúc modular monolith, coupling, phân tích trade-off và failure domain; giảm phức tạp cấu trúc. | [architecture-styles](05-architecture/architecture-styles.md), [boundaries-and-modularity](05-architecture/boundaries-and-modularity.md), [resilience-and-scalability](05-architecture/resilience-and-scalability.md) |

## Backend và dữ liệu

| Skill | Dùng khi | Module đọc thêm |
|---|---|---|
| `/api-contract` | Hợp đồng HTTP/gRPC/event, OpenAPI, schema request response, consumer/provider compatibility, versioning, lỗi có cấu trúc và contract testing; thiết kế hoặc thay đổi interface tích hợp. | [api-design](08-backend/api-design.md), [integration-and-contract](14-testing-quality/integration-and-contract.md), [integration-patterns](05-architecture/integration-patterns.md) |
| `/identity-access` | Xác thực danh tính OAuth/OIDC, session, RBAC/ABAC/ReBAC, tenant isolation, ma trận quyền đối tượng và kiểm truy cập ngang/dọc. | [authn-authz](08-backend/authn-authz.md), [appsec-web](12-security/appsec-web.md), [sensitive-data-and-access](09-database/sensitive-data-and-access.md) |
| `/durable-workflow` | Xử lý durable execution, background job, queue, webhook, outbox, idempotency key, retry/backoff, replay và compensation khi tiến trình chết hoặc nhận sự kiện trùng. | [background-jobs-and-queues](08-backend/background-jobs-and-queues.md), [integrations-and-webhooks](08-backend/integrations-and-webhooks.md), [transactions-and-consistency](09-database/transactions-and-consistency.md) |
| `/data-integrity` | Ràng buộc dữ liệu, transaction isolation, race condition, optimistic locking, unique constraint, invariant nhất quán, đồng thời cập nhật tiền/số lượng. | [transactions-and-consistency](09-database/transactions-and-consistency.md), [data-modeling](09-database/data-modeling.md), [units-time-and-money](18-cross-cutting/units-time-and-money.md) |
| `/data-pipeline` | Xây ETL/ELT, CDC, ingestion batch/stream, incremental checkpoint, schema drift, lineage, backfill, reconciliation và chất lượng dữ liệu nguồn đích. | [data-modeling](09-database/data-modeling.md), [data-and-fine-tuning](13-ai-engineering/data-and-fine-tuning.md), [test-data-and-fixtures](14-testing-quality/test-data-and-fixtures.md) |

## Bảo mật và chất lượng

| Skill | Dùng khi | Module đọc thêm |
|---|---|---|
| `/threat-model` | Lập threat model theo tài sản, data flow, trust boundary, STRIDE, abuse case, risk mitigation và kiểm chứng phòng vệ của tính năng. | [threat-modeling](12-security/threat-modeling.md), [appsec-web](12-security/appsec-web.md), [privacy-by-design](16-compliance-privacy/privacy-by-design.md) |
| `/supply-chain` | Bảo mật chuỗi cung ứng phần mềm, SBOM, SLSA provenance, dependency CVE/VEX, chữ ký artifact, ghim GitHub Actions, secret scanning và xác minh nguồn gói. | [supply-chain](12-security/supply-chain.md), [secrets-management](12-security/secrets-management.md), [ci-cd-pipeline](10-workflow/ci-cd-pipeline.md) |
| `/test-design` | Thiết kế bộ ca kiểm thử theo invariant, property-based testing, boundary values, equivalence partition, stateful/model-based, mutation và fixture đối kháng. | [test-strategy](14-testing-quality/test-strategy.md), [unit-and-logic-edge-cases](14-testing-quality/unit-and-logic-edge-cases.md), [coverage-and-mutation](14-testing-quality/coverage-and-mutation.md) |
| `/privacy-data` | Quyền riêng tư dữ liệu, data inventory, purpose limitation, consent, retention/deletion, subject access, PII redaction và kiểm vòng đời dữ liệu cá nhân. | [privacy-by-design](16-compliance-privacy/privacy-by-design.md), [consent-and-user-rights](16-compliance-privacy/consent-and-user-rights.md), [vietnam-data-law](16-compliance-privacy/vietnam-data-law.md) |

## AI và tích hợp

| Skill | Dùng khi | Module đọc thêm |
|---|---|---|
| `/rag-engineering` | Xây RAG, retrieval, chunking, embedding, hybrid search, reranker, grounding/citation, ACL tài liệu, retrieval recall và abstention khi thiếu bằng chứng. | [rag-and-knowledge](13-ai-engineering/rag-and-knowledge.md), [search-and-vector](09-database/search-and-vector.md), [evaluation](13-ai-engineering/evaluation.md) |
| `/agent-eval` | Đánh giá LLM/agent bằng bộ eval holdout, task success, tool-call trajectory, seed/repetition, prompt injection test, judge calibration, latency và token cost. | [evaluation](13-ai-engineering/evaluation.md), [eval-report-contract](00-method/eval-report-contract.md), [observability-and-cost](13-ai-engineering/observability-and-cost.md) |
| `/mcp-tools` | Tích hợp MCP server/client, tool schema, capability negotiation, transport, auth scope, resource/prompt, MCP Inspector và kiểm biên tin cậy. | [protocols-mcp-a2a](13-ai-engineering/protocols-mcp-a2a.md), [agents-and-tools](13-ai-engineering/agents-and-tools.md), [ai-security](12-security/ai-security.md) |
| `/doc-intelligence` | Xử lý tài liệu PDF scan, OCR, layout/table extraction, document intelligence, page provenance, confidence và đối soát dữ liệu trích xuất. | [files-and-media](08-backend/files-and-media.md), [data-and-fine-tuning](13-ai-engineering/data-and-fine-tuning.md), [test-data-and-fixtures](14-testing-quality/test-data-and-fixtures.md) |

## Delivery và vận hành

| Skill | Dùng khi | Module đọc thêm |
|---|---|---|
| `/platform-delivery` | Thiết kế đường giao hàng môi trường, IaC plan, container image digest, rollout canary/blue-green, smoke check, rollback và promotion artifact. | [infrastructure-as-code](15-operations/infrastructure-as-code.md), [deployment-strategies](15-operations/deployment-strategies.md), [release-and-versioning](10-workflow/release-and-versioning.md) |
| `/service-observability` | Thiết kế telemetry logs metrics traces, OpenTelemetry, SLI/SLO, error budget, burn-rate alert, cardinality và correlation để quan sát dịch vụ. | [observability](15-operations/observability.md), [slo-and-alerting](15-operations/slo-and-alerting.md), [observability-and-cost](13-ai-engineering/observability-and-cost.md) |
| `/tech-docs` | Viết tài liệu kỹ thuật theo nhiệm vụ tutorial/how-to/reference/explanation, docs-as-code, executable examples, API/CLI reference và đồng bộ tài liệu với hành vi. | [documentation-workflow](10-workflow/documentation-workflow.md), [docs-for-ai-agents](18-cross-cutting/docs-for-ai-agents.md), [developer-experience](18-cross-cutting/developer-experience.md) |

## Ví dụ phối hợp

- MVP có thanh toán: /product-spec rồi /api-contract, /identity-access hoặc /data-integrity theo phần việc; dùng /tdd cho ca nghiệp vụ, /gate theo repo.
- Agent tìm tài liệu: /rag-engineering; /mcp-tools nếu có server/client MCP; /agent-eval nếu cần đo chất lượng. Không tự thêm framework agent.
- Sửa job mất dữ liệu khi retry: /debug tái hiện, /durable-workflow hoặc /data-integrity kiểm invariant, /test-design nếu oracle chưa đủ.
- Đưa dịch vụ đang chạy lên môi trường mới: /platform-delivery; /service-observability khi cần đo SLO; /incident dành cho sự cố thật.

Chuyên ngành CAD/BIM, mô phỏng, sản xuất, voice/video, mobile runtime, ML training và các ngôn ngữ chưa có skill riêng: chọn profile/module ngành hiện hữu, nghiên cứu theo task; chỉ mở specialist mới khi có workload, nguồn và ca kiểm thực tế.
