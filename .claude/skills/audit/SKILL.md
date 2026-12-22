---
name: audit
description: Audit toàn diện dự án (hoặc chính repo khung) theo blueprint + 13 nhóm (kiến trúc, bảo mật, chất lượng mã, test, hiệu năng, a11y/UX, phụ thuộc, CI/CD, tài liệu, dữ liệu, cấu hình, thống nhất chéo tính năng, harness agent) với máy đỡ — `xt.py audit plan` dò phạm vi/công cụ/bằng chứng cũ, `xt.py audit check` kiểm sổ; xác minh đối kháng mọi 🔴/🟠; quét lại theo diff; phiên chính tự duyệt kế hoạch sửa (ADR-0008) rồi mới sửa. Dùng khi người dùng muốn rà lỗi toàn diện, kiểm tra toàn bộ, hoàn thiện dự án, nhận dự án có sẵn, trước phát hành, hoặc gõ /audit.
argument-hint: "[full|delta|group:<MÃ>|resume]"
---

# /audit — bằng chứng trước, sửa sau khi duyệt kế hoạch

Phương pháp đầy đủ (nhóm, mức, schema phát hiện, Definition of Complete): `<FW>/00-method/audit.md`.
`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung. `<XT>` = `python3 .xtemplates/scripts/xt.py` (hoặc `python3 scripts/xt.py`).
Sổ máy đọc: `docs/ops/AUDIT-STATUS.md` (mẫu `<FW>/templates/AUDIT-STATUS.md`); báo cáo: `docs/ops/AUDIT-REPORT-<ngày>.md` (mẫu `<FW>/templates/AUDIT-REPORT.md`).

## 0. Chọn chế độ
- Chưa có `AUDIT-STATUS.md` hoặc người dùng nói `full` → quét toàn bộ.
- Có sổ → `delta` mặc định: chỉ nhóm mà `<XT> audit plan` liệt kê ở "Quét lại" (chưa quét / SHA không còn tổ tiên HEAD / có file đổi).
- `group:<MÃ>` → một nhóm (vd `group:SEC`). `resume` → tiếp nhóm đang `chưa quét`.

## 1. Plan — đọc repo thật, không audit "khung trống"
Chạy `<XT> audit plan` (thêm `--json` khi cần xử lý máy). Từ output:
- Ghi nhóm `N/A`/`rút gọn` kèm lý do vào sổ; **không** quét nhóm N/A, không bịa phát hiện cho mã không tồn tại.
- Công cụ **thiếu** của nhóm áp dụng: cài được nhanh (pip/npm/binary chính chủ, phiên bản ghim) thì cài và chạy; không được → bằng chứng nhóm đó là `chưa biết:` + cần gì để đo.
- Mục "Bằng chứng/miễn trừ blueprint trỏ file đã đổi" → mở từng mục, xác minh lại; sai → phát hiện nhóm 13 (HAR).
- Nhóm 13 (harness): chạy `<XT> doctor --json` trước — mỗi lỗi ✗ là một phát hiện có sẵn đường tái hiện (không `--fix` trong lúc audit: sửa sau khi phiên chính duyệt kế hoạch ở §6).
- Repo khung (`REPO KHUNG`): trọng tâm nhóm 9 (quy ước, ID, link, nguồn có ngày, tài liệu lệch mã) và 13 (hook, install, lệnh `xt.py`).

## 2. Blueprint
`<XT> blueprint-status BLUEPRINT.md --json`: MUST mở kiểm được ngay → phát hiện; miễn trừ nghi sai → phát hiện. Không tick blueprint trong lúc audit.

## 3. Quét theo nhóm — lệnh thật, song song khi độc lập
- Chia phần cần quét thành 2–4 cụm độc lập về file **theo module/luồng nghiệp vụ**, không chia chỉ theo tên nhóm. Mỗi file có một owner đọc và áp mọi rubric liên quan; giữ bảng phủ theo từng nhóm áp dụng (kể cả phần giao giữa module). Chỉ tách chuyên gia thêm nếu có câu hỏi rủi ro cụ thể hoặc phần chưa đủ năng lực; không bỏ nhóm hay bỏ kiểm tích hợp để giảm lượt gọi.
- Mỗi cụm giao một subagent **read-only** (`reviewer` cho mọi cụm, kể cả tài liệu; cần đối chiếu nguồn web có ngày → thêm `researcher` cho riêng mục đó), prompt gồm: nhóm, nhà yêu cầu ở bảng §3 của `audit.md`, lệnh/công cụ có sẵn, thư mục scratch để tái hiện, yêu cầu **mỗi phát hiện có file:dòng hoặc lệnh + output**, phân biệt đo được/suy luận/chưa biết, không sửa file.
- Phiên chính vẫn tự chạy cổng chuẩn (`xt.yaml`/`dev-task.sh gate`), coverage, gitleaks toàn lịch sử (nếu cài được), và đo những gì subagent không làm.
- Subagent không lồng subagent. Gộp kết quả, bỏ trùng, đánh ID `AUD-<MÃ>-NNN` (không tái sử dụng số cũ trong sổ).
- **Có tool Workflow** và **người gõ trực tiếp** `/audit` trong phiên tương tác: chạy §3–4 thành **một** workflow (một workflow một lúc; phiên chính chạy gạch 3 và gom phát hiện §1–2 **trước** khi lập workflow, đưa 🔴/🟠 của mình vào pha xác minh của nó; 🔴/🟠 phát sinh sau → một workflow xác minh nữa khi workflow trước xong) — người gõ skill là đã opt-in, không cần bật `ultracode` (ADR-0049); lần chạy đầu ở Auto hỏi duyệt một lần. Mọi lần gọi khác (`/autopilot`, `/complete`) → nhánh subagent. Khuôn (cùng luật với nhánh subagent, chỉ khác cách chạy):
  - chọn agent như nhánh subagent (prompt cụm **không** gồm lệnh gạch 3 dành cho phiên chính — cổng chuẩn, coverage, gitleaks toàn lịch sử): mỗi cụm một `agent()` `agentType: 'reviewer'` (mục cần nguồn web có ngày → thêm `agent()` `'researcher'`; không dùng `Explore` — không có `maxTurns`/luật repo), `schema` mỗi phát hiện: mã nhóm, mức, tóm tắt, file:dòng hoặc lệnh + output, đo được/suy luận/chưa biết, Gate gợi ý cho 🔴/🟠; kèm `ket_luan` (xong/INCONCLUSIVE), `chua_ra`, `bi_chan` (lệnh + ai chặn);
  - mỗi 🔴/🟠 một `agent()` xác minh, người xác minh **đúng như §4** (`agentType: 'reviewer'` khác agent đã tìm, `model` khác nếu được); nhận phát hiện + file, **không** nhận lý luận của người tìm; `schema`: `ket_luan` (tái hiện được / không tái hiện được / INCONCLUSIVE), lệnh + output, `bi_chan`, model đã dùng;
  - chạy theo lô ≤ 5 agent đồng thời (`await parallel()` từng lô, `LOOP-ORCH-008`); người xác minh phải chạy cổng/test/coverage/benchmark/server (lệnh gạch 3, nhóm TEST/PERF/A11Y) chạy **từng cái một** sau các lô (`LOOP-ORCH-006`); **không lọc `null`**, bọc mỗi `agent()` trong try/catch (lỗi tính như `null`) — trả mọi phần tử kèm trạng thái.
  **Không tự chạy lại gì** (`null` có thể do người dừng ở `/workflows`; chạy lại qua tool Agent là đổi tool cho cùng hiệu ứng, `LOOP-STOP-025`): cụm `null`/INCONCLUSIVE → ghi nhóm `chưa quét` (xoá SHA/Ngày, kể cả nhóm đang `đã quét` khi delta); xác minh `null`/INCONCLUSIVE **hoặc bị chặn** → Trạng thái `mở`, giữ mức và Bằng chứng của người tìm, cột Ghi chú `chưa xác minh` (kèm `bị chặn: <lệnh>` nếu có), ghi `chưa xác minh — <lý do>` ở dòng Xác minh đối kháng của báo cáo (§5) và ở dòng trình §6; lệnh bị chặn trong agent cụm → số đo đó `chưa biết:` (🔴 chỉ còn `chưa biết:` → hạ 🟠, như `audit check` đòi), các cụm khác vẫn dùng; phiên chính cũng không tự chạy lệnh trong `bi_chan`. Cả workflow hỏng → mọi nhóm của nó `chưa quét`. Liệt kê cả ba trong báo cáo, báo người — người đang có mặt — và chỉ chạy lại khi người bảo. Người chọn No, `deny`/bộ phân loại chặn lời gọi Workflow → dừng, báo người. Chỉ khi **không có tool Workflow** → nhánh subagent như trên. Workflow chỉ trả dữ liệu: phiên chính gộp, đánh ID, ghi sổ (§5), duyệt (§6), sửa (§7).

## 4. Xác minh đối kháng (bắt buộc với 🔴/🟠)
Gửi danh sách 🔴/🟠 cho một `reviewer` **khác** subagent đã tìm ra (model khác nếu được) để tái hiện độc lập.
Không tái hiện được → hạ thành `suy luận:` (và hạ mức nếu cần) hoặc `bác bỏ` kèm lý do. Ghi người/lần xác minh vào báo cáo.

## 5. Ghi sổ + báo cáo
- Cập nhật `docs/ops/AUDIT-STATUS.md`: nhóm đã quét (SHA = `git rev-parse HEAD` lúc quét, ngày), bảng phát hiện đúng schema.
- Viết `docs/ops/AUDIT-REPORT-<ngày>.md`: tóm tắt đếm, phạm vi (output rút gọn `audit plan`), lệnh đã chạy + exit, chi tiết 🔴/🟠 (tái hiện từng bước), kế hoạch sửa theo đợt, nợ 🟢 có chủ.
- `<XT> audit check docs/ops/AUDIT-STATUS.md` phải exit 0. Commit `docs(audit): …` (không sửa mã trong commit này).

## 6. Duyệt kế hoạch sửa — phiên chính tự duyệt
Trình ≤ 20 dòng: số phát hiện theo mức, 🔴 từng dòng, kế hoạch đợt (mỗi đợt ≤ 1 PR, 🔴 trước, bug có test tái hiện đỏ trước khi sửa). Phiên chính tự duyệt theo tiêu chí chất lượng cuối (ADR-0008, `<XT> loop decide` → D-NNN; `<FW>/11-autonomous-loop/stop-points-and-escalation.md` — có hay không chạy autopilot), báo người tóm tắt rồi làm tiếp; người đổi ý lúc nào cũng được. Phần cần người (điểm dừng về hành động) → `<XT> loop defer`, chỉ `loop block` khi mọi việc còn lại phụ thuộc nó. Không sửa lặng lẽ trước khi có kế hoạch đã ghi.

## 7. Hội tụ (sau duyệt)
Mỗi đợt: test/Gate đỏ → sửa → `/gate` → PR nháp (`LOOP-STOP-031`) → cập nhật phát hiện `đã sửa` (#PR) → `<XT> audit plan` → quét lại nhóm bị chạm.
Lặp tới khi `<XT> audit check docs/ops/AUDIT-STATUS.md --strict` exit 0 (Definition of Complete). Nợ 🟢 giữ lại: `chấp nhận` có `chủ:` + `hạn:`.

## Không bao giờ
Khai "an toàn/đạt" khi công cụ không chạy được · gộp suy luận thành đo được · sửa lặng lẽ trong lúc audit · hạ ngưỡng/nới cấu hình để phát hiện biến mất · xoá dòng phát hiện (bác bỏ thì giữ dòng + lý do).
