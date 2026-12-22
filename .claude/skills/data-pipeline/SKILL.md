---
name: data-pipeline
description: Xây ETL/ELT, CDC, ingestion batch/stream, incremental checkpoint, schema drift, lineage, backfill, reconciliation và chất lượng dữ liệu nguồn đích.
argument-hint: "<phạm vi hoặc đầu ra cần làm>"
---

# data-pipeline

Dùng cho nhiệm vụ khớp mô tả. Đọc AGENTS.md và yêu cầu blueprint đang áp dụng trước; không tự tạo pha, reviewer hoặc cổng mới.

## Làm việc

1. Chốt source/sink, schema/version, primary key, watermark, event time và quyền đọc. Định nghĩa freshness, completeness, correctness, privacy và SLO theo nhu cầu.
2. Thiết kế staging, incremental cursor/checkpoint chỉ advance sau khi sink bền; upsert/dedup, late/out-of-order event, delete/tombstone, schema drift và retry. Tách backfill có giới hạn, chạy lại không nhân dữ liệu.
3. Quarantine bản ghi lỗi có reason và provenance, không âm thầm bỏ; ghi lineage theo source/version/run, tránh PII trong log. So số lượng, checksum/tổng nghiệp vụ, duplicate/null/range.
4. Thử dữ liệu trễ, trùng, mất kết nối, schema thay đổi và restart giữa batch. Chứng minh reconciliation và replay bằng fixture; chỉ thêm orchestrator/kho dữ liệu khi workload cần.

## Kết quả

Giao thay đổi hoặc tài liệu cần thiết cho task, bằng chứng kiểm chứng (lệnh, output, fixture, phiên bản), giả định/rủi ro còn lại và điều kiện tiếp tục. Chỉ nói hoàn thành trong phạm vi đã kiểm; không chạy lại toàn bộ nghiên cứu hay audit nếu không cần.

## Đọc đúng phần cần

Trong repo khung dùng `framework/`; tại dự án cài khung dùng `.xtemplates/framework/`:

- `09-database/data-modeling.md`
- `13-ai-engineering/data-and-fine-tuning.md`
- `14-testing-quality/test-data-and-fixtures.md`

Nguồn tham khảo phương pháp (không mặc định cài công cụ): <https://github.com/debezium/debezium>, <https://github.com/dlt-hub/dlt>.
