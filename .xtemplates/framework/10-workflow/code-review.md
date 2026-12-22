---
title: Code review: người + AI, checklist, SLA, ranh giới
kind: module
prefix: WF-REVIEW
applies_to: [all]
updated: 2026-12-06
---

# Code review: người + AI, checklist, SLA, ranh giới

> Review là cổng cuối trước khi mã vào trunk, nơi máy không kiểm được: ý định, thiết kế, ca biên nghiệp vụ, rủi
> ro. AI review là **một claim cần verify**, không phải approval; reviewer AI phải **năng lực cao hơn** implementer (`LOOP-ORCH-005`);
> người giữ quyền merge. SLA 24 giờ, quá hạn leo thang chứ không tự pass.

## Nguyên tắc

1. **Máy trước, người sau (P9).** Lint/format/type/test/scan xanh rồi mới xin review; reviewer không tốn thời
   gian vào thứ máy bắt được.
2. **Review để tìm lỗi, không để chứng nhận.** Mỗi review trả lời: đúng spec? ca biên? bảo mật? đảo ngược được?
   test có chứng minh? — có checklist, có bằng chứng (lệnh đã chạy), không "LGTM" trần.
3. **AI review là claim.** Kết quả của model (kể cả `/review`) phải được người xác nhận hoặc máy chứng minh
   (test tái hiện); AI không có quyền approve; reviewer năng lực cao hơn implementer (bậc model hoặc cùng họ effort cao hơn; khác nhà cung cấp cũng nhận) để tránh tự chứng nhận.
4. **Nhỏ và nhanh.** PR ≤ 400 dòng, review ≤ 60 phút/lượt, phản hồi đầu ≤ 24 giờ; quá hạn → leo thang người
   khác, không bao giờ tự merge vì "hết giờ".
5. **Tôn trọng, cụ thể, có mức.** Nhận xét gắn nhãn `blocker` / `should` / `nit`; blocker phải nêu lý do và
   cách sửa; tác giả không tự resolve blocker của người khác.

## Quyết định

| Tình huống | Chọn | Ghi chú |
|---|---|---|
| Ai review | Người có hiểu biết miền + 1 reviewer AI (năng lực cao hơn implementer) chạy trước để lọc | Reviewer AI không thay người ở vùng nhạy cảm |
| Vùng nhạy cảm (auth, payment, migration, CI/hook/ruleset, secrets, crypto) | **Luôn người review**, ≥ 1 code owner, không fast-lane | Tự động merge chỉ cho thay đổi rủi ro thấp (docs, deps patch có test xanh) |
| Fast-lane (máy merge ghim head khi CI xanh) | Chỉ khi **đủ 5 điều kiện máy kiểm**: diff chỉ trong vùng rủi ro thấp · ≤ N dòng · không chạm schema/CI/auth · có test tăng hoặc giữ coverage · bộ test gồm test viết từ spec (không chỉ test agent sinh từ diff) | Thiếu một điều kiện → làn chuẩn |
| PR lớn không chia được (sinh mã, refactor tự động) | Review theo diff ngữ nghĩa + chạy script sinh lại để so khớp (`git diff` sau regen = rỗng) | Đọc tay 5.000 dòng |
| Bất đồng | Người có thẩm quyền miền quyết; ghi ADR nếu là quyết định kiến trúc | Kéo dài > 2 vòng không có người quyết |
| Review đồng bộ (pairing) hay bất đồng bộ | Bất đồng bộ mặc định; đồng bộ cho thay đổi phức tạp hoặc onboarding | — |

## Checklist

- [ ] `WF-REVIEW-001` **MUST** PR chỉ được xin review khi cổng máy đã xanh (lint, format, type, test, scan); reviewer được phép từ chối review PR đỏ. → Kiểm: job `quality` là required check; PR template có mục "CI xanh". · Nguồn: P9
- [ ] `WF-REVIEW-002` **MUST** Mỗi PR có mô tả: mục tiêu, link spec/issue, **cách đã xác minh** (lệnh + kết quả/exit code hoặc link CI), rủi ro và cách rollback; thiếu → chưa đủ điều kiện review. → Kiểm: `pr-policy` job kiểm các mục bắt buộc trong body. · Nguồn: catalog 23 §2.5 (mục bắt buộc Summary/Validation/Risk)
- [ ] `WF-REVIEW-003` **MUST@L** Reviewer dùng checklist review (đúng spec/tiêu chí chấp nhận; ca biên null/rỗng/race/UTC/tiền; bảo mật: input validate, quyền server, không secret; test chứng minh thay đổi; đảo ngược được; không nới cổng); kết luận có bằng chứng, không "LGTM" trần cho PR có code. → Kiểm: comment approve chứa mục checklist hoặc skill `/review` xuất báo cáo; mẫu checklist trong PR template. · Nguồn: [`../14-testing-quality/unit-and-logic-edge-cases.md`](../14-testing-quality/unit-and-logic-edge-cases.md)
- [ ] `WF-REVIEW-004` **MUST@L** AI review dùng reviewer độc lập có năng lực cao hơn tác giả theo `LOOP-ORCH-005`; finding chỉ đóng theo test tái hiện hoặc kết luận có người chịu trách nhiệm. Steward có thể kiểm dấu review và merge khi đủ quyền. Chữ ký code owner mà ruleset yêu cầu vẫn do đúng tài khoản được giao cung cấp. → Kiểm: chạy `xt.py merge-check --pr <N> --json`; đối chiếu HEAD và kết quả review sạch ở SHA đó. Trạng thái review optional hoặc deferred chưa chứng minh đã có review. · Nguồn: catalog 23 §2.3 (reviewer khác model), AGENTS.md mục Skill và subagent
- [ ] `WF-REVIEW-005` **MUST** Finding mức `blocker` phải được sửa hoặc bác bỏ có lý do trước merge; tác giả không tự resolve thread blocker của người khác; `required_review_thread_resolution` bật khi `merge_review: required` hoặc có người review tay trên GitHub — với `merge_review: optional` (mặc định, ADR-0079 của repo khung) cổng thread được thay bằng `pr next` + review 1 lần (🔴 sửa trước merge, ADR-0062) và ruleset để `false`. → Kiểm: `merge_review: required` thì ruleset có `required_review_thread_resolution: true`; review log. · Nguồn: GitHub Rulesets
- [ ] `WF-REVIEW-006` **MUST@L** SLA: phản hồi đầu tiên ≤ 24 giờ làm việc; nhắc ở 12 giờ; quá 24 giờ → leo thang reviewer khác/người quản lý; **không tự merge vì quá hạn**. → Kiểm: job cron đánh dấu PR chờ review > 24h (nhãn `review-overdue` + thông báo); không có cơ chế auto-approve theo thời gian. · Nguồn: catalog 23 §2.6 (gate timeout 24h leo thang, nhắc 12h)
- [ ] `WF-REVIEW-007` **MUST** Vùng nhạy cảm (auth, payment, migration, workflow, hook, ruleset, secrets, crypto, PII) đi làn chuẩn. Code owner duyệt khi ruleset yêu cầu. Với `merge_review: required`, steward chỉ merge đúng HEAD khi `merge_autonomy` ≥ L3 (L4 không đổi quyền merge, ADR-0136), CI xanh và review độc lập ở HEAD sạch; auth/payment/secrets/crypto/PII hoặc đường tự khai còn cần `merge_hard_exceptions: auto`. Với `merge_review: optional` (mặc định của mẫu, ADR-0079), máy merge khi CI xanh mà không đòi review, trừ khi `merge_hard_exceptions: human` hoặc đường dẫn `review_paths` của gói nghiệm thu còn giữ người. Chọn `optional` là quyết định của dự án: ghi lý do ở `xt.yaml`; cần siết thì đặt `merge_review: required` hoặc `merge_hard_exceptions: human`. Dự án giao steward merge `.github/`, hook, ruleset, migration thì ghi `[~] — Miễn:` kèm lý do. → Kiểm: đối chiếu cấu hình nhánh đích, ruleset và kết quả `xt.py merge-check --pr <N> --json` với SHA của PR. · Nguồn: catalog 23 §2.6 (auth/payment/crypto luôn lane kiến trúc)
- [ ] `WF-REVIEW-008` **MUST@L** Tác giả tự review diff trước khi xin review (đọc lại từng hunk, xoá debug/console.log, không file ngoài phạm vi, không thay đổi cấu hình cổng không lý do). → Kiểm: PR template có mục "đã tự review"; `pr-policy` cảnh báo khi diff chạm `eslint.config`/`tsconfig`/coverage threshold/CI mà body không có mục "Thay đổi cổng: lý do". · Nguồn: AGENTS.md mục Luật bất biến
- [ ] `WF-REVIEW-009` **MUST@L** Thay đổi sửa bug có test tái hiện (đỏ trước, xanh sau) được chỉ ra trong PR; reviewer kiểm test thực sự fail khi revert fix. → Kiểm: PR `fix:` link test; CI job "mutation nhẹ": revert fix tạm → test phải đỏ (hoặc reviewer ghi đã kiểm). · Nguồn: `evidence-and-sources.md` §2
- [ ] `WF-REVIEW-010` **MUST@L** Fast-lane/auto-merge chỉ bật khi vị từ máy kiểm đủ 5 điều kiện (vùng rủi ro thấp, kích thước, không chạm schema/CI/auth, coverage, test từ spec); mọi điều kiện không đánh giá được tính là trượt (fail-closed); có đường lùi: một lỗi lọt nghiêm trọng → tắt fast-lane đến khi rà xong. → Kiểm: script `fast-lane-predicate` trong CI xuất `true/false` có lý do; nhật ký bật/tắt. · Nguồn: khung cũ spec §B3.1a (chốt 2026-09-05)
- [ ] `WF-REVIEW-011` **MUST@L** Four-eyes cho vùng nhạy cảm: 2 approval từ 2 người khác tác giả; review bảo mật độc lập theo lịch cho module auth/payment. → Kiểm: ruleset theo path hoặc guard; lịch review trong `docs/ops/`. · Nguồn: lifecycle quy mô L
- [ ] `WF-REVIEW-012` **SHOULD** Nhận xét gắn mức `blocker`/`should`/`nit` và nêu cách sửa; review tập trung đúng/an toàn/đơn giản trước, phong cách để máy (formatter). → Kiểm: hướng dẫn review trong `CONTRIBUTING.md`; mẫu comment.
- [ ] `WF-REVIEW-013` **SHOULD** Luật review máy đọc theo đường dẫn (vd migration phải idempotent, API phải gọi `validateAuth`, đổi prompt phải kèm golden snapshot) nằm trong repo và chạy như reviewer tự động góp ý. → Kiểm: `.opencodereview/rule.json` hoặc Semgrep rule theo glob; CI chỉ góp ý, không chặn. · Nguồn: catalog 23 §4.1, §4.3 (open-code-review, first-match-wins)
- [ ] `WF-REVIEW-014` **SHOULD** Đo và xem lại hàng tháng: thời gian chờ review p50/p95, số PR mở > 24h, tỉ lệ PR qua cổng lần đầu (`first_pass_gate_rate`), số lỗi lọt sau merge; hành động khi p95 > 48h. → Kiểm: báo cáo tháng trong `docs/ops/` hoặc dashboard. · Nguồn: DORA metrics (change lead time)
- [ ] `WF-REVIEW-015` **SHOULD** Reviewer chạy thật: checkout nhánh/preview env và bấm luồng chính cho thay đổi UI/luồng người dùng; ghi lại đã chạy gì. → Kiểm: comment review có "đã chạy: …"; preview URL trong PR ([`environments-and-config.md`](environments-and-config.md)).
- [ ] `WF-REVIEW-016` **SHOULD** Bài học lặp ≥ 2 lần từ review → hàng rào mới (lint rule, test, hook, mục checklist), không chỉ nhắc miệng (P12). → Kiểm: `TRAPS.md`/CHANGELOG ghi hàng rào mới kèm link PR gốc.
- [ ] `WF-REVIEW-017` **MAY** Hai reviewer AI độc lập cùng rubric, cả hai phải pass trước khi người xem (giảm nhiễu); vẫn là claim. → Kiểm: cấu hình pipeline; nhãn kết quả. · Nguồn: catalog 23 §4.3 (`ecc-santa-method`)
- [ ] `WF-REVIEW-018` **MAY** Spot-check: review ngẫu nhiên ≥ 10% PR fast-lane đã merge để hiệu chuẩn vị từ. → Kiểm: nhật ký spot-check hàng tuần. · Nguồn: khung cũ spec L2 (review mẫu ≥ 10%)
- [ ] `WF-REVIEW-019` **SHOULD** PR template có mục bắt buộc **"Hỗ trợ AI"**: phần nào do AI sinh, phần nào người đã tự kiểm và kiểm thế nào, phần nào chỉ AI kiểm; không cần (và theo [`XC-DOCAI-005`](../18-cross-cutting/docs-for-ai-agents.md) không ghi) tên model/phiên. → Kiểm: `pull_request_template.md` có mục; `pr-policy` job kiểm mục không rỗng. · Nguồn: `www-donghanhcungban-org/stored` 13 §6d (PR template của Homebrew/BrewUI)
- [ ] `WF-REVIEW-020` **SHOULD** PR `fix:` có mục **"Rà cùng khuôn"** trong body: lệnh `rg`/Semgrep đã chạy để tìm cùng mẫu lỗi ở nơi khác, số chỗ trùng tìm thấy, cách xử lý từng chỗ (sửa trong PR / issue / không áp dụng kèm lý do); lỗi lặp còn ghi hàng rào mới theo `WF-REVIEW-016`. → Kiểm: `pr-policy` cảnh báo (không chặn) khi PR `fix:` thiếu mục hoặc mục rỗng. · Nguồn: `www-donghanhcungban-org/stored` 23 §4.5 (Sales-Hunter: template `TRAPS.md` cứng có mục "rà cả họ"; đọc 2026-10-16)
- [ ] `WF-REVIEW-021` **SHOULD** Mỗi hunk của diff **truy được về yêu cầu** của PR (tiêu chí chấp nhận, bug, task ghi trong mô tả); dọn dẹp, đổi tên, format, refactor ngoài yêu cầu tách PR riêng; tác giả chỉ dọn phần thừa do chính thay đổi tạo ra (import, biến, hàm hết dùng). Áp như nhau cho diff do agent viết — agent hay "tiện tay" sửa thêm. → Kiểm: reviewer gắn `should` cho hunk không truy được; mô tả PR liệt kê thay đổi ngoài yêu cầu (nếu giữ) kèm lý do. · Nguồn: catalog `www-donghanhcungban-org/stored` 20 §3k.3 (nguyên tắc "Surgical Changes"); Google eng-practices Small CLs (tách refactor)
- [ ] `WF-REVIEW-022` **SHOULD** Công cụ AI ngoài khung có thể tự commit, push, duyệt hay merge (ví dụ `/ship`, PR Steward và Claude Approvals của Claude Ship, agent cloud của nền tảng khác) **không là đường merge**: (1) đọc tài liệu công cụ xem hook và guard của dự án có áp dụng cho `git`/`gh` do nó tự chạy không — nếu không (Claude Ship: tool hooks "don't apply", git chạy với `core.hooksPath=/dev/null`, `/ship` chỉ đếm ngược vài giây trước commit và push) thì tắt hoặc chặn ở cấp tổ chức, không dựa vào hook (`skillOverrides` đặt `ship-local` và `steward` là `off` ở managed settings; **không** chặn bằng `Bash(git push *)` vì nó chặn luôn agent của dự án); (2) hàng rào thật ở nền tảng: ruleset bắt buộc review của người, app của công cụ ngoài danh sách bypass, không bật auto-merge hay merge queue với policy không đòi người duyệt, không `seats: 0`/`seats: 1`/`claude: approves` không kèm rà; (3) review của công cụ chỉ là tín hiệu phụ, không thay dấu review ghim head của khung (`LOOP-STOP-022`, ADR-0062, ADR-0096); (4) đặt trần chi phí trước khi bật (không trần mặc định ở PR Steward; tắt usage credits không dừng agent đang bật), bật ở chế độ chỉ quan sát trước. → Kiểm: export ruleset có `bypass_actors` không chứa app của công cụ ngoài; managed settings có khoá tắt lệnh tự commit; PR vào nhánh chính luôn có review của người hoặc dấu ghim head. · Nguồn: [`research/2026-11-24-claude-ship.md`](../../research/2026-11-24-claude-ship.md) (tài liệu Claude Ship, trích nguyên văn, đọc 2026-11-24); ADR-0100

## Bẫy thường gặp

- **"LGTM" trong 30 giây cho PR 800 dòng.** Không phải review, là chữ ký. PR nhỏ + checklist + bằng chứng đã chạy.
- **AI viết code, cùng AI đó review, rồi auto-merge.** Tự chứng nhận vòng tròn (khung cũ spec §B10). Reviewer năng lực cao hơn + test viết từ spec + người giữ merge.
- **Review phong cách thay vì logic.** 40 nit về dấu chấm phẩy, bỏ qua race condition. Formatter lo phong cách; người lo đúng/an toàn.
- **Quá hạn thì tự pass.** "Không ai phản đối trong 24h = đồng ý" biến SLA thành lỗ hổng. Leo thang người.
- **Tác giả resolve blocker của reviewer.** Thread biến mất, lỗi vào trunk. Chỉ người nêu (hoặc code owner) resolve.
- **Làm cổng xanh bằng cách nới cấu hình trong cùng PR.** Hạ coverage threshold, `skip` test, `continue-on-error`. Hook hỏi + reviewer từ chối nếu không có lý do (`protect-config`, catalog 23 §4.3).
- **Review không chạy code.** Diff đọc "đúng" nhưng app crash khi mở. Preview env + bấm luồng chính.
- **Bài học chỉ nói trong comment.** Lỗi lặp lại tháng sau. Mỗi lỗi lặp → một hàng rào máy.
- **Mâu thuẫn nguồn:** SmartBear khuyến nghị ≤ 60 phút/lượt và ≤ 500 LOC/giờ; nhiều đội coi review 5 phút là đủ cho PR nhỏ — không mâu thuẫn: ngưỡng là *trần*, PR nhỏ review nhanh là mục tiêu.
- **Sửa đúng một chỗ.** Cùng khuôn lỗi còn ở N chỗ khác và tái diễn vài tuần sau. Mục "Rà cùng khuôn" (`WF-REVIEW-020`): lệnh `rg`/Semgrep + số chỗ trùng + cách xử lý.

## Cổng tự động

| Công cụ | Lệnh / cấu hình | Đặt ở | Ngưỡng |
|---|---|---|---|
| pr-policy | script kiểm body có mục Summary/Spec/Validation/Risk-rollback/DoD; `feat` link spec; cảnh báo khi chạm cấu hình cổng không lý do | CI | Đỏ khi thiếu mục |
| Thread resolution | ruleset `required_review_thread_resolution: true` khi `merge_review: required`; `false` khi `optional` (`pr next` + review 1 lần thay thế) | GitHub | Chặn merge khi bật |
| Reviewer AI | skill `/review` hoặc action review với năng lực cao hơn implementer; output gắn nhãn claim | CI (góp ý) | Không chặn, không approve |
| Luật theo đường dẫn | alibaba/open-code-review (Apache-2.0) `ocr delegate`; Semgrep rule theo glob | CI (góp ý) | — |
| SLA | cron: `gh pr list --json createdAt,reviews` → nhãn `review-overdue` > 24h, nhắc 12h | CI schedule | Thông báo + leo thang |
| Fast-lane predicate | script xuất `fast_lane: true/false` + lý do; auto-merge chỉ khi true | CI | Fail-closed |
| Metric | script tháng: p50/p95 thời gian chờ review, `first_pass_gate_rate` | CI schedule | Báo cáo |
| Rà cùng khuôn | `pr-policy`: PR `fix:` có mục "Rà cùng khuôn" không rỗng | CI | Cảnh báo (không chặn) |

## Nguồn

- Google Engineering Practices — Code Review Developer Guide / Small CLs: <https://google.github.io/eng-practices/review/developer/small-cls.html> — xác minh 2026-10-13
- SmartBear — Best Practices for Peer Code Review (Cisco study): <https://smartbear.com/learn/code-review/best-practices-for-peer-code-review/> — xác minh 2026-10-13
- GitHub — About protected branches / rulesets (`required_review_thread_resolution`, code owner review, dismiss stale): <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches> · <https://docs.github.com/en/rest/repos/rules> — xác minh 2026-10-13
- GitHub — Managing auto-merge: <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-auto-merge-for-pull-requests-in-your-repository> — xác minh 2026-10-13
- DORA — Metrics (change lead time, change fail rate, rework rate): <https://dora.dev/guides/dora-metrics-four-keys/> — xác minh 2026-10-13
- Khung cũ X-stored commit `1b80fe4`: `docs/specs/AI-HARNESS-AND-COMPANY-SPEC.md` §B3.1a (vị từ làn nhanh 5 điều kiện, fail-closed), §B10 (auto-merge tự chứng nhận vòng tròn), ASC-FR-14 (gate 24h leo thang).
- `research/2026-10-13-stored-catalog-extraction.md` §2.11 (reviewer khác model; human gate 24h leo thang; `/hoc` thang mức bền), §4; catalog `23-own-repos-lessons` §2.3, §2.5, §2.6, §4.1, §4.3; `13-dev-stack-devops` §6 (AI code review, open-code-review).
- Catalog `www-donghanhcungban-org/stored` 13 §6d (Homebrew/BrewUI: PR template có mục bắt buộc "AI assistance", tách phần người kiểm và phần AI kiểm) — đọc 2026-10-15.
- Catalog `www-donghanhcungban-org/stored` 23 §4.5 (Sales-Hunter: `TRAPS.md` có template triệu chứng / nguyên nhân / bằng chứng đỏ-xanh / rà cả họ / lần sau) — đọc 2026-10-16.
- Catalog `www-donghanhcungban-org/stored` 20 §3k.3 (`multica-ai/andrej-karpathy-skills`: "mọi dòng thay đổi phải truy được về yêu cầu", chỉ dọn rác do chính mình tạo) — đọc 2026-10-30.
