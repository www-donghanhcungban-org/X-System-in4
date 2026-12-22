---
title: Gói site-cms-ts — site giới thiệu tĩnh + tin tức qua Decap CMS
kind: index
updated: 2026-12-02
---

# Gói `site-cms-ts`

> Stack theo ADR-0109 của khung (`docs/adr/0109-site-cms-ts-pack.md` ở repo khung): Astro dựng tĩnh, Decap CMS lưu tin tức thành
> tệp Markdown trong git, đăng nhập quản trị bằng OAuth GitHub qua proxy tự host. Không CSDL, không phiên người dùng
> phía site. Phiên bản gói npm và pnpm ghim trong `starter/package.json` + `starter/pnpm-lock.yaml` (đọc registry npm
> 2026-12-02; `pnpm audit --audit-level moderate` lúc đó: không có advisory). Hạn hỗ trợ: `support_until` trong `pack.json` (2027-03-02, chấp nhận tạm theo D-697 — chưa xác minh, xét lại khi T-5058 cắt bản).

## Có gì (starter)

| Phần | File | Bảo đảm (test) |
|---|---|---|
| Landing + tin tức | `src/pages/`, `src/layouts/Base.astro` | trang chủ, danh sách tin, mỗi bài; title/description/canonical/og trong HTML đầu, title không trùng (`build.test.ts`) |
| Chuyển động | `src/styles/tokens.css`, `src/styles/site.css` | thời lượng chỉ qua token `--motion-*`; khối `prefers-reduced-motion: reduce` đưa mọi token về 0; chỉ animate `transform`/`opacity`, không `transition: all` (`motion.test.ts`, `build.test.ts`) |
| JSON-LD | `src/lib/jsonld.ts` | trang chủ `Organization` + `WebSite`, bài `NewsArticle` khớp tiêu đề/ngày hiển thị, trang con `BreadcrumbList`; chuỗi thoát `<`, `>`, `&`, U+2028/2029 (`jsonld.test.ts`, `build.test.ts`) |
| Sitemap + robots | `astro.config.ts`, `src/lib/lastmod.ts`, `src/pages/robots.txt.ts` | sinh lúc build; không `/admin`, không `priority`/`changefreq`; `lastmod` = trường `updated` của bài; robots trỏ sitemap, không chặn `/admin` (`build.test.ts`, `lastmod.test.ts`) |
| Lọc HTML bài viết | `src/lib/sanitize.ts` (plugin hast của Sätteri) | HTML thô trong Markdown thành chữ; liên kết/ảnh `javascript:`/`data:`/`//host` bị bỏ địa chỉ; kiểm đơn vị và đầu-cuối với bài độc (`sanitize.test.ts`, `build.test.ts`) |
| CSP | `astro.config.ts` `security.csp`, `public/admin/index.html` | mọi trang công khai có CSP hash, không `unsafe-inline`; admin chỉ nạp đúng tệp Decap ghim bản + SRI (`build.test.ts`, `admin.test.ts`) |
| Quản trị tin | `public/admin/config.yml` | collection `news` thêm/sửa/xoá, đúng thư mục nội dung, trường khớp schema site, tên tệp ASCII, tắt preview (`admin.test.ts`) |
| Proxy OAuth | `src/auth/proxy.ts`, `src/auth/server.ts` | CSRF: `state` trong cookie `__Host-` SameSite=Lax, thiếu/lệch → 403; chỉ `ADMIN_USERS`; tài khoản chưa bật 2FA GitHub → 403; token chỉ gửi tới `SITE_ORIGIN`; quá tần suất → 429; callback song song không lẫn state (`auth.test.ts`) |

Starter không kèm bài mẫu (`src/content/news/` rỗng — tin thật nhập qua `/admin`). Bộ nghiệm thu là `pnpm test`
(vitest): dựng site thật vào thư mục tạm với bộ bài cố định của test (gồm bản nháp và bài độc) rồi đọc HTML/CSS/sitemap; proxy OAuth thử trên
cổng thật với GitHub giả. Không cần mạng hay dịch vụ ngoài sau `pnpm install --frozen-lockfile`. Từ repo sạch:
`pnpm install --frozen-lockfile && pnpm lint && pnpm typecheck && pnpm test && pnpm build`.

## Cấu hình khi nhận gói

- `SITE_URL` lúc build (mặc định `https://example.com`); tên/mô tả công ty ở `src/site.ts`.
- `public/admin/config.yml`: `backend.repo` và `backend.base_url` (địa chỉ proxy). Không ghi secret vào đây.
- Proxy (`pnpm auth`, sau reverse proxy có TLS): `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET` (kho bí mật của nơi chạy),
  `SITE_ORIGIN`, `ADMIN_USERS`; tuỳ chọn `AUTH_RATE_LIMIT` (mặc định 10/phút), `AUTH_PORT`. **Chạy sau reverse proxy thì
  phải đặt `AUTH_TRUST_PROXY=1`** (proxy ghi địa chỉ khách vào cuối `X-Forwarded-For`): không đặt thì mọi khách chung địa chỉ
  socket của proxy = chung một khoá, 10 yêu cầu/phút của cả thế giới và quản trị viên bị khoá ngoài. Không đặt khi không
  có proxy (khách tự đặt được header). Bảng đếm tối đa 10 000 khoá; đầy thì đuổi khoá cũ nhất.
  Callback của OAuth App: `https://<proxy>/callback`; scope proxy xin: `repo read:user`.
- MFA admin (`BE-AUTH-013`) giao cho GitHub (ADR-0109 §3): bật "Require two-factor authentication" ở tổ chức và ghi vào
  hồ sơ bàn giao; proxy từ chối tài khoản chưa bật 2FA như lớp thứ hai.
- CI có thể tắt telemetry Astro bằng `ASTRO_TELEMETRY_DISABLED=1`.

## Chưa có (lát sau)

CI nghiệm thu và `mutants.json` (T-5058), cài qua `install.py --pack` có test (T-5059), kiểm trình duyệt thật — axe,
Lighthouse, `getAnimations()` khi reduced-motion, luồng đăng nhập Decap qua proxy (T-5060). Tệp `.astro` chưa qua
`astro check`; `pnpm typecheck` kiểm các tệp `.ts`.
