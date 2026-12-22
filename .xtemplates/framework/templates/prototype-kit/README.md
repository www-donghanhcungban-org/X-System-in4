---
title: Bộ giả lập biên mạng cho prototype Design-First
kind: template
updated: 2026-12-18
---

# Bộ giả lập biên mạng (prototype-kit)

> Một tệp JavaScript không phụ thuộc gói để dựng prototype Design-First nhanh mà vẫn đúng hợp đồng của phương pháp
> ([§4](../../06-design-ux/design-first-prototype-workflow.md#4-hợp-đồng-của-prototype)): giả lập ở tầng `fetch`,
> **ngoài cây nguồn phát hành**, mã giao diện chạy nguyên văn. Lý do tồn tại: phép đo vòng 1 cho thấy mỗi lần agent tự viết
> lại lớp giả lập (xboss 255 dòng) và để nó lại trong mã sản phẩm, ở cả hai sản phẩm thật được thử. Gói `web-api-ts` có bản riêng của mẫu này
> (`starter/prototype/`); bộ này dành cho dự án không có gói.

## Gồm gì

| Tệp | Việc |
|---|---|
| `mock-edge.js` | `installMockEdge`, `json`, `scenarioFrom`, `describeRoutes`, `contractTable`; năm kịch bản `default`, `empty`, `error`, `slow`, `flaky` |
| `mock-edge.test.mjs` | Test hành vi, chạy bằng `node --test` (Node ≥ 20, không cần cài gói) |

## Dùng

Chép hai tệp vào thư mục `prototype/` **ngoài `src/`** của dự án (không vào bản dựng phát hành), rồi viết hai tệp của riêng
màn đang làm: `handlers.js` (tuyến giả lập) và điểm vào prototype.

```js
// prototype/handlers.js — dữ liệu tổng hợp và tuyến, bám hợp đồng API đang soạn
import { json } from "./mock-edge.js";
export const seed = () => ({ items: [{ id: "1", name: "Mục mẫu" }] });
export const emptySeed = () => ({ items: [] });
export const handlers = {
  "GET /api/items": ({ state }) => ({ items: state.items }),
  "POST /api/items": ({ state, body }) => {
    const item = { id: String(state.items.length + 1), name: body.name };
    state.items.push(item);
    return json(201, item); // đặt mã bằng json(); trả đối tượng thường thì là thân của phản hồi 200
  },
};
handlers["GET /api/items"].contract = { request: "—", response: "{ items: Item[] }" };

// prototype/boot.js — nạp trước mã giao diện, rồi nạp điểm vào thật của sản phẩm
import { installMockEdge, scenarioFrom } from "./mock-edge.js";
import { emptySeed, handlers, seed } from "./handlers.js";
installMockEdge({ handlers, seed, emptySeed, scenario: scenarioFrom(location.href) });
await import("/src/main.js"); // điểm vào thật, không sửa
```

- **Mã phản hồi:** handler đặt mã bằng `json(status, body)`; trả đối tượng thường (kể cả có trường `status`) thì nó là thân
  của phản hồi 200. Mã 204, 205, 304 trả phản hồi không thân. Thay đổi hành vi nhỏ so với bản đầu: trước đây `{status, body}`
  thô được nhận làm phong bì, nay phải bọc bằng `json(...)`. Đầu vào `fetch` là chuỗi, `URL` hoặc `Request` đều được nhận;
  đường có mã `%` hỏng trả 400. `uninstall()` về đúng `fetch` nó đã bọc, gỡ theo thứ tự nào cũng được; nếu có lớp bọc ngoài
  không thuộc bộ (spy, Sentry) thì lớp đã gỡ chuyển tiếp xuống dưới, không trả dữ liệu giả nữa. Handler có thể `async`.
  Mã không phải số nguyên 200–599 (sau khi ép số) trả 500 JSON "mã phản hồi giả lập không hợp lệ"; thân `undefined` là `null`.
  Thân yêu cầu không phải chuỗi (Blob, `Uint8Array`, luồng) được đọc như thân trong `Request`; JSON hỏng vẫn trả 400.
- **Thân yêu cầu:** thân JSON (chuỗi, Blob, `Uint8Array`, luồng) được parse vào `body`; JSON hỏng trả 400. Thân `FormData`
  hoặc `URLSearchParams` không phải JSON nên không được parse: handler chạy với `body: null`, kèm `rawBody` (chuỗi đã đọc;
  với `FormData` là văn bản multipart) và `form` (`Object.fromEntries` của các trường; mục `File` thay bằng tên tệp, khoá
  trùng lấy giá trị cuối). Nhờ đó luồng tải tệp lên và form-urlencoded giả lập được mà không sửa mã giao diện. Thân có kiểu nội
  dung khác JSON (ảnh, PDF… qua `init.headers`, header của `Request` hoặc `type` của Blob) cũng không bị parse: handler nhận
  `body: null` và `rawBody`; kiểu JSON, `text/plain` hoặc không khai thì vẫn parse. `Request` truyền thẳng vào `fetch` (ky,
  openapi-fetch) cũng theo `content-type`: `multipart/form-data` hoặc `application/x-www-form-urlencoded` thì đi đường form,
  còn lại phải là JSON.
- **Mỗi trạng thái cần duyệt có một địa chỉ:** `?scenario=empty`, `?scenario=error`, `?scenario=slow`, `?scenario=flaky`;
  không có tham số là `default`. Kịch bản `error` làm yêu cầu đọc đầu tiên lỗi rồi thử lại chạy được.
- **Khung hợp đồng:** `contractTable(handlers)` in bảng Markdown các tuyến để dán vào `api-contract.md`; mô tả yêu cầu và
  phản hồi lấy từ `handler.contract` nếu có, thiếu thì để trống (không bịa). Hợp đồng vẫn là việc viết tay, bộ này chỉ bỏ
  phần gõ lại danh sách tuyến.
- **Cùng một kịch bản kiểm cho bản giả lập và bản thật:** viết một bài trình duyệt nhận địa chỉ gốc làm tham số
  (`?scenario=…` cho prototype, địa chỉ backend thật cho bước nối), đừng viết hai bộ.
- **Server render (ví dụ Next.js):** `fetch` phía server không bị chặn bởi tệp này. Dùng một server giả riêng nghe ở
  loopback và đổi địa chỉ API qua cấu hình dev, hoặc chặn ở trình duyệt bằng `page.route`. Chưa thử trong khung này.

## Trước khi hợp nhất vào sản phẩm đang chạy

Xoá thư mục `prototype/`, hoặc chỉ bật nó bằng cờ tường minh và tắt ở production, và ghi D-NNN
([§6](../../06-design-ux/design-first-prototype-workflow.md#6-sau-khi-duyệt)). Chạy `node --test` ở thư mục này để kiểm
bộ giả lập còn đúng.

## Không chứng minh

Xác thực, phân quyền, cô lập tenant, độ bền dữ liệu, hiệu năng, bảo mật của bản thật; hành vi của backend khi dữ liệu thật
khác dữ liệu mẫu.
