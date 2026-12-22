---
title: Gói web-api-ts — API nhiều tenant trên Node 24 + Postgres
kind: index
updated: 2026-12-22
---

# Gói `web-api-ts`

> Stack lấy từ dự án đích hotel-manager (`www-donghanhcungban-org/hotel-manager@30492c9`, đọc 2026-11-05): Node 24, pnpm,
> TypeScript, `pg` + `kysely`, `vitest`, `biome` và PostgreSQL. Giao diện ghi chú cho phép đăng nhập, ghi và xem lại theo tenant.
> Hạn hỗ trợ nằm ở `support_until` trong `pack.json`.

Phiên bản pnpm và các gói npm nằm trong `starter/package.json` ở cây nguồn của gói. Sau khi cài starter, xem
`package.json` ở gốc dự án. Image PostgreSQL của CI nghiệm thu được ghim theo digest trong
`managed/.github/workflows/pack-acceptance.yml` ở cây nguồn và `.github/workflows/pack-acceptance.yml` khi dự án nhận workflow.

## Có gì (starter)

| Phần | File | Bảo đảm (test) |
|---|---|---|
| Cô lập tenant | `src/db.ts` `withTenant`, migration `0001`–`0003`, `0006` | vai trò `app_rw` + `SET LOCAL app.tenant_id`; RLS `ENABLE` + `FORCE`; thiếu ngữ cảnh → lỗi (`slice.test.ts`) |
| Đăng nhập | `src/auth.ts` | scrypt N=2^17 r=8 p=1 (tham số ghi trong hash — tăng cost không phá hash cũ), token 32 byte chỉ lưu sha256, sai mật khẩu và email không tồn tại trả giống nhau; tối đa `LOGIN_CONCURRENCY` (mặc định 2) lần chạy scrypt cùng lúc, đầy → 503 `busy` + `retry-after`; phiên hết hạn của user dọn khi đăng nhập, `purgeExpiredSessions` dọn theo lịch (`slice.test.ts`) |
| API | `src/server.ts`, `contract/openapi.json` | phản hồi khớp contract; không đổi không tương thích so với `contract/baseline.json` (`contract.test.ts`); mọi phản hồi có `x-content-type-options: nosniff` |
| Kết nối DB | `src/db.ts` `createDb` | chờ kết nối (mở mới hoặc pool cạn) tối đa `PG_CONNECT_TIMEOUT_MS` (5 s), `statement_timeout` của phiên `PG_STATEMENT_TIMEOUT_MS` (15 s) — DB treo thì request lỗi nhanh (`db.test.ts`) |
| Migration | `src/migrate.ts` (`up`/`down`/`reset`) | lùi hết rồi tiến lại; lùi từng bước; ảnh cũ hơn DB bị từ chối tới khi migration mới được lùi (`slice.test.ts`) |
| Gửi lại ghi chú | `src/server.ts` `createNote`, migration `0006` | một khoá một ghi chú khi gửi lại, gửi đồng thời và ở mức cô lập cao hơn; khoá không dùng chéo người gửi hay tenant (`note-requests.test.ts`) |
| Sao lưu/khôi phục | `pg_dump`/`pg_restore` (hoặc `PG_TOOLS_CONTAINER`) | dữ liệu, đăng nhập, RLS còn đúng sau khôi phục (`restore.test.ts`) |
| Worker | `src/worker.ts` | khoá ý định chống trùng, lease hết hạn → lấy lại, mỗi lần claim một `lease_token` (lần chạy cũ — kể cả cùng workerId — không hoàn tất/reset được lần chạy mới), crash giữa chừng → bản ghi `job_effects` đúng một lần (tác dụng phụ ra ngoài DB là at-least-once — handler phải lũy đẳng phía nhận), chết ở lần thử cuối → `failed` (không kẹt `running`), `reconcile` (`worker.test.ts`) |
| Artifact | `scripts/build.ts` → `dist/app.tgz` + `.sha256` | cùng commit → cùng digest; `release_artifacts` của `xt.yaml` → hàng `artifacts` của `release-check` |

Khi chạy cục bộ, đặt `DATABASE_URL=postgres://…/postgres` rồi chạy `pnpm test`. Tài khoản cần quyền
`CREATE DATABASE` vì mỗi file test dùng một cơ sở dữ liệu riêng. Trên GitHub Actions, dự án mới tự cài Node và pnpm
theo phiên bản đã ghim, cài phụ thuộc theo lockfile và dùng PostgreSQL 17. Nếu dự án chưa cấp `DATABASE_URL`,
bộ test tạo container tạm trên loopback rồi xóa khi kết thúc, kể cả khi test đỏ.

## Sửa và thử trong lúc viết mã

Từ repo sản phẩm, đặt `DATABASE_URL` tới PostgreSQL dành cho phát triển. Chạy `pnpm install --frozen-lockfile` lần đầu và `pnpm migrate up` khi có migration mới. Mở hai terminal trong cùng môi trường:

- `pnpm dev` phục vụ cây đang sửa ở <http://127.0.0.1:3000/> (đổi bằng `PORT`). Lưu TypeScript thì Node khởi động lại. Lưu HTML, CSS hoặc JavaScript của giao diện ghi chú rồi tải lại trang để thấy thay đổi.
- `pnpm test:watch` chạy bộ test lần đầu rồi chạy lại các test chịu ảnh hưởng theo đồ thị import. Dùng `pnpm test:watch test/slice.test.ts` để tập trung vào một file. Khi đổi migration hoặc tài sản đọc từ đĩa, chạy `pnpm test` trước khi trình.

Dùng tài khoản ứng dụng đã tạo trong DB phát triển để thử đăng nhập. Nếu DB mới, tạo riêng database `xt_preview` trên localhost, đặt `DATABASE_URL` tới đó và chạy migration. Đặt hai mật khẩu demo khác nhau (tối thiểu 20 ký tự) qua `XT_DEMO_OWNER_PASSWORD` và `XT_DEMO_GUEST_PASSWORD`, rồi chạy `XT_PREVIEW_BUILD=1 node ops/dev/seed.mjs`. Đăng nhập bằng `owner@example.test`. Khi trình MVP, dùng bản dev đã đóng gói và nghiệm thu dưới đây.

## Prototype giao diện trước khi có backend

Để duyệt bố cục và luồng trước khi dựng PostgreSQL và API:

```bash
pnpm prototype
```

Mở <http://127.0.0.1:4173/> (đổi cổng bằng `PORT`). Lệnh không cần `DATABASE_URL` và chỉ nghe trên loopback. Trang dùng đúng `index.html`, `app.css`, `app.js` của sản phẩm. Riêng các lời gọi `/v1` được bộ giả lập `prototype/mock-api.js` trả lời ngay trong trình duyệt theo `contract/openapi.json`, nên không có request API nào đi ra mạng. Tài khoản demo điền sẵn ở màn hình đăng nhập. Ghi chú demo lưu trong localStorage của trình duyệt đang mở; nút **Đặt lại demo** trả về dữ liệu mẫu. Không nhập dữ liệu cá nhân hay mật khẩu thật.

Thêm `?scenario=` để xem từng trạng thái:

| Địa chỉ | Trạng thái |
|---|---|
| `/` | hai ghi chú mẫu |
| `/?scenario=empty` | danh sách rỗng |
| `/?scenario=error` | lần tải đầu lỗi, bấm **Tải lại** thì được |
| `/?scenario=slow` | mỗi yêu cầu chậm 1,2 giây để xem trạng thái đang tải |

`pnpm test:prototype` đối chiếu bộ giả lập với hợp đồng và kiểm server prototype mà không cần PostgreSQL; `pnpm test` cũng chạy hai tệp này. `python tests_e2e/pack_prototype.py --evidence THU_MUC_MOI` đi hết luồng bằng Chromium ở 1280 và 390 px, lưu ảnh từng trạng thái cùng `manifest.json` để đính vào bản trình duyệt thiết kế.

Mã giả lập nằm ở `prototype/`, ngoài `src/` và ngoài bản dựng của `scripts/build.ts`, nên bản phát hành không có đường nào bật chế độ này. Khi đổi API, sửa `contract/openapi.json`, bộ giả lập và test trong cùng một thay đổi: `test/prototype.test.ts` đỏ khi hợp đồng có đường mà bộ giả lập chưa biết. Sổ ghi chú là màn hình mẫu; thay màn hình và dữ liệu mẫu theo SPEC của sản phẩm trước khi trình duyệt.

Prototype chỉ chứng minh giao diện và luồng. Xác thực, phân quyền, cô lập tenant, migration và độ bền dữ liệu vẫn nghiệm thu trên bản dev ở mục dưới. Quy trình đầy đủ: [Design-First](../../../06-design-ux/design-first-prototype-workflow.md).

## Chạy thử bản dev

Trong repo sản phẩm mới, dùng Node 24, CPython 3.13 trở lên và Docker Engine cục bộ với Compose v2. Lần đầu dựng ảnh cần mạng. Mỗi dự án có hai tài khoản demo và một volume PostgreSQL riêng. Cổng 4317 trên loopback cần trống.

```bash
node scripts/build.ts
python3 .xtemplates/scripts/xt.py deploy run --env dev --json
node scripts/dev-preview.mjs credentials
```

Mở <http://127.0.0.1:4317/> trên máy chạy Docker. Lấy tài khoản `owner` từ đầu ra lệnh cuối để đăng nhập, tạo ghi chú rồi tải lại trang. Chỉ xem mật khẩu demo ở terminal riêng. Lệnh triển khai thử đăng nhập, ghi/đọc lại ghi chú, kiểm tenant thứ hai nhận 404 và so digest phục vụ với artifact. Bằng chứng được ghi vào `docs/ops/DEPLOYS.json`. Sau khi đổi mã, chạy lại hai lệnh đầu để cập nhật bản dùng thử.

`node scripts/dev-preview.mjs verify` dựng lại artifact trong thư mục tạm, so với receipt và `/healthz`, rồi kiểm trang HTML. `python3 .xtemplates/scripts/xt.py deploy rollback --env dev --json` nạp ảnh ứng dụng đã lưu của lần triển khai trước. Giữ migration tương thích ngược với ảnh cũ vì rollback ứng dụng dùng lại volume dữ liệu; ảnh cũ còn chạy `migrate up` lúc khởi động nên lùi qua một migration mới cần thêm bước ở [mục Lùi](#lùi). `node scripts/dev-preview.mjs stop` dừng dịch vụ và giữ volume. Các bản ảnh dùng để quay lui được lưu cục bộ trong thư mục Git, cùng thông tin truy cập dev.

Để dựng và nghiệm thu bằng Chromium từ gốc repo sản phẩm, chạy `bash tests_e2e/preview.sh`. Kết quả ở `dist/preview-browser.json` sau khi một phiên mới đọc lại ghi chú đã tạo. Workflow `dev-preview` của starter chạy cùng lệnh trên PR và khi chọn **Run workflow**. Mã bài kiểm thuộc dự án. Xem hướng dẫn đổi đường dẫn bằng chứng trong `tests_e2e/README.md` của repo sản phẩm.

## Quét phụ thuộc

Workflow `pack-acceptance` quét `pnpm-lock.yaml` bằng `pnpm audit --audit-level moderate` rồi kiểm ngoại lệ bằng
`pnpm audit:exceptions` trước khi cài phụ thuộc.
Cảnh báo từ mức vừa hoặc lỗi truy cập registry làm job đỏ. Chạy cùng lệnh tại gốc dự án để kiểm tra cục bộ.

Để bật PR cập nhật tự động, kiểm tra phiên bản pnpm của dự án với bảng hỗ trợ của Dependabot. Nếu được hỗ trợ,
thêm một mục `package-ecosystem: npm`, `directory: /` và lịch vào `updates` trong `.github/dependabot.yml`.
Quét registry của workflow chạy độc lập với cấu hình Dependabot.

Ngoại lệ hẹp theo từng GHSA nằm ở `starter/pnpm-workspace.yaml` (`auditConfig.ignoreGhsas`) và phải có dòng cùng id trong
`starter/audit-exceptions.json` (`cve`, lý do, người duyệt, hạn). Hết hạn thì xét lại hoặc bỏ; không hạ `--audit-level`.
`pnpm audit:exceptions` (`scripts/check-audit-exceptions.ts`) đỏ khi ngoại lệ hết hạn, thiếu khoá, hay `ignoreGhsas`/
`ignoreCves` lệch với file ngoại lệ; workflow `pack-acceptance` chạy bước này ngay sau `pnpm audit`, trước khi cài phụ thuộc.
Danh sách bị bỏ qua lấy từ chính pnpm (`pnpm config list --json`, gồm cả `audit.ignore` của pnpm 12) nên dạng viết YAML
nào pnpm áp dụng thì bộ kiểm cũng thấy; pnpm lỗi hay đầu ra không đọc được thì đỏ.
[Xem phiên bản được hỗ trợ](https://docs.github.com/en/code-security/reference/supply-chain-security/supported-ecosystems-and-repositories).

## Ca sai cố ý (`mutants.json`)

`tenant-leak` (policy RLS `true`) · `broken-down` (`down` không xoá bảng) · `contract-runtime` (phản hồi thiếu trường bắt buộc) ·
`contract-static` (contract bỏ trường bắt buộc) · `contract-request-type` (contract đổi kiểu trường request) ·
`retry-lookup` (tra khoá gửi lại sai cột) · `retry-cross-user` (tra khoá gửi lại không lọc người gửi) — mỗi ca
phải làm đỏ đúng test ghi ở `expect_fail`.

## Giới hạn đã biết

- Lệnh `up` trong `src/migrate.ts` của starter dùng Kysely để áp dụng mọi migration còn thiếu trong cùng một giao dịch
  PostgreSQL (DB-MIG-006). Cổng từ chối `CREATE INDEX CONCURRENTLY` trong migration và index thường trên bảng có sẵn,
  kể cả `IF NOT EXISTS`. Ngoại lệ đã phát hành là `0005_sessions_expiry` với hai index trên `sessions` (AUD-DATA-011).
  Gói chưa có luồng dựng index ngoài giao dịch. Khi bổ sung luồng đó, kiểm định nghĩa và trạng thái hợp lệ của index trước
  khi tiếp tục migration (AUD-DATA-013).

- Kết nối ứng dụng dùng một vai trò có quyền `SET ROLE app_rw`; triển khai thật: vai trò đăng nhập riêng chỉ là thành viên
  `app_rw` + vai trò migration riêng (sở hữu bảng) — chưa có trong gói.
- Contract tĩnh: ở repo khung, CI `pack-web-api.yml` (job `contract-baseline`, `tests/pack_baseline.py`) chỉ cho
  `baseline.json` khác nhánh gốc khi PR tăng `VERSION` (AUD-SEC-502); ở dự án đích (starter đã là của dự án) baseline vẫn
  sửa được cùng PR — review xem diff `contract/`. `job_effects.job_id`, `note_requests.user_id` và
  `note_requests.note_id` có FK không kèm tenant (RLS vẫn lọc theo tenant; mã ứng dụng luôn ghi trong `withTenant`).
- Danh sách ghi chú xếp theo `created_at` rồi `id` để thứ tự ổn định, còn index `notes_tenant_created` không chứa `id`.
  Ghi chú tạo từng cái một thì truy vấn vẫn đọc 5 buffer. Một lô 100 000 ghi chú cùng thời điểm tạo trong một tenant thì
  mỗi lần liệt kê đọc cả lô (đo 2026-12-18, PostgreSQL 16: 22,6 ms và 1 317 buffer, so với 0,05 ms khi chỉ xếp theo
  `created_at`). Dự án thêm nhập theo lô cần index `(tenant_id, created_at DESC, id DESC)` dựng ngoài giao dịch.
- Lùi ứng dụng qua ranh một migration mới: ảnh cũ không khởi động khi DB đã áp migration nó không biết. Bản dev chưa có
  lệnh lùi migration trước `deploy rollback`, và `tests_e2e` mới thử rollback giữa hai ảnh cùng bộ migration. Các bước
  tay ở [mục Lùi](#lùi).
- Contract so bằng tập con của OpenAPI (giới hạn ghi ở đầu `contract.test.ts`): không bắt đổi thuộc tính tuỳ chọn,
  `enum`, ràng buộc — cần bộ so chuyên dụng ở CI của dự án.
- Phiên đăng nhập không có thu hồi/giới hạn tần suất theo người dùng/IP (chỉ giới hạn số scrypt đồng thời của tiến trình);
  `purgeExpiredSessions` chưa được lên lịch sẵn; không có MFA. Bản Compose chỉ dành cho dev trên loopback. Staging và production cần đích triển khai riêng.

## Gửi lại ghi chú và hết phiên (D-884…D-888)

Áp migration `0006_note_requests` trước server rồi mới cập nhật client. Trên repo đã cài, đối chiếu cả
`src/migrations`, registry, DB, auth, server, UI, hợp đồng, mock và test. Không thay migration đã áp.
Dự án đã có migration riêng từ `0006` trở lên thì không chép nguyên tên: lấy số kế tiếp còn trống, đổi tên tệp và
khoá đăng ký tương ứng. Kysely từ chối chạy migration mới có tên đứng trước migration đã áp
(`corrupted migrations`); lỗi này dừng an toàn, không mất dữ liệu.

### Hợp đồng của khoá

`POST /v1/notes` nhận header `Idempotency-Key` là một UUID. Dạng chuẩn là String có ngoặc kép của Structured Fields
(RFC 9651) theo `draft-ietf-httpapi-idempotency-key-header-09` (tra 2026-12-18, chưa thành RFC), và client của gói gửi
dạng đó; server nhận thêm dạng trần, không phân biệt hoa thường, rồi đưa về chữ thường trước khi tra và lưu (D-888).
Client cũ thiếu header vẫn tạo mỗi lần gửi.

| Lần gửi | Phản hồi |
|---|---|
| Khoá sai dạng, hoặc header lặp | 400 `invalid_key` |
| Khoá đã lưu, cùng nội dung | 201 kèm đúng ghi chú đã lưu, không tạo thêm |
| Khoá đã lưu, khác nội dung | 422 `key_reused` |
| Lần gửi khác cùng khoá chưa xong | 409 `in_progress` kèm `retry-after` |
| Nội dung có U+0000 hoặc nửa cặp thay thế | 422 `invalid_body` (PostgreSQL không lưu nguyên vẹn được) |

Khoá gắn với tenant và người gửi, ghi cùng transaction với ghi chú. Server tra khoá trước, nên lần gửi lại của yêu cầu
đã xong luôn nhận lại kết quả. Chưa có thì lấy advisory lock của transaction theo tenant, người gửi và khoá, tra lại rồi
mới chèn. Khoá chính của `note_requests` là rào cuối khi hai lần gửi vẫn lọt qua; bên thua nhận 409 và ghi chú của nó
được lùi cùng transaction. Chi tiết ở `contract/openapi.json`, test ở `test/note-requests.test.ts`.

Ghi chú mẫu bất biến. Liên kết khoá sống suốt đời ghi chú và không nhân đôi nội dung, nên gói **không có thời hạn lưu
khoá** (lệch có chủ ý so với `ARC-INT-001` và mức 24 giờ của `BE-API-008`), và header không bắt buộc để client cũ còn
chạy. Nếu mở thêm sửa/xoá ghi chú, thiết kế lại thời hạn lưu và snapshot phản hồi trước khi bật. Mock đọc khoá như
server nhưng chỉ mô phỏng gửi tuần tự; cạnh tranh đo trên PostgreSQL.

### Client

Client giữ cùng khoá cho lần thử lại cùng nội dung trong tab và chỉ nhớ một lần lưu chưa xác nhận. Sửa nội dung rồi
gửi, hoặc xoá trống ô nhập, là ý định mới với khoá mới. Mỗi yêu cầu chờ tối đa 30 giây; hết hạn chờ hay mất mạng lúc
lưu thì báo chưa xác nhận được và giữ khoá cho lần bấm lại. Nơi không có `crypto.randomUUID()` (trang mở qua HTTP
thường) khoá sinh từ `crypto.getRandomValues()`. Không hứa chống lặp xuyên lần đóng tab, client cũ, hoặc lúc còn
server cũ trong cụm.

Phản hồi đăng nhập thêm `draftScope`: nhãn ổn định theo tenant và user, giống nhau ở mọi phiên của cùng tài khoản. Nó
không phải bí mật và không dùng cấp quyền, chỉ để client đối chiếu trong RAM. 401 xoá nội dung khỏi biểu mẫu, khôi
phục sau khi cùng tài khoản đăng nhập lại trong tab. Đăng xuất chủ động, đổi tài khoản, tải lại trang hoặc phản hồi
đăng nhập thiếu `draftScope` thì bỏ nháp. Không ghi nháp vào storage. Thông báo nằm cạnh biểu mẫu đang hiện (một vùng
`role="status"` cho khung đăng nhập, một cho khung ghi chú). Dữ liệu demo của mock vẫn là tổng hợp.

### Lùi

`0006` chỉ thêm bảng, nên mã cũ đọc ghi được trên lược đồ mới. Nhưng bản dev chạy `migrate up` trước khi mở server,
và bộ chạy migration từ chối cơ sở dữ liệu có migration mà ảnh không biết (`corrupted migrations: previously executed
migration 0006_note_requests is missing`). Vì vậy `deploy rollback` về ảnh có trước `0006` **không khởi động được**
chừng nào `0006` còn trong DB (`slice.test.ts` ghim hành vi này). Thứ tự lùi qua ranh migration:

1. Hạ client về bản không gửi khoá, hoặc dừng nhận lần lưu mới.
2. Bằng mã mới, chạy `node src/migrate.ts down` trên cùng `DATABASE_URL`. Lệnh chỉ lùi migration mới nhất: nếu dự án
   đã thêm migration sau migration này (hoặc đã đổi số), lùi lần lượt từ migration mới nhất tới đúng migration
   `note_requests`, không dừng sớm. Mỗi migration lùi thêm làm mất đúng những gì `down` của nó xoá (bảng, cột và dữ
   liệu trong đó): sao lưu và đọc `down` của từng migration trước khi chạy. Riêng `note_requests` bị xoá: mất lịch sử
   khoá, ghi chú giữ nguyên, và lần gửi lại của yêu cầu cũ sẽ tạo ghi chú thứ hai.
3. Sau đó mới `deploy rollback`.

Bản dev chưa có lệnh gói bước 2 và bài `tests_e2e` chưa lùi qua ranh migration (xem Giới hạn đã biết).
