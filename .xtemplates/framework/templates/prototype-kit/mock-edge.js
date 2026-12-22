// Bộ giả lập biên mạng dùng lại cho prototype Design-First (không phụ thuộc gói, chạy ở trình duyệt và ở Node).
// Giả lập đặt ở tầng `fetch`, nằm ngoài cây nguồn phát hành: mã giao diện chạy nguyên văn, không có nhánh rẽ theo chế độ prototype.
// Chỉ dữ liệu tổng hợp. Không chứng minh xác thực, phân quyền, cô lập tenant hay độ bền dữ liệu của bản thật.
// Hướng dẫn: framework/06-design-ux/design-first-prototype-workflow.md §4 và README của thư mục này.

export const SCENARIOS = ["default", "empty", "error", "slow", "flaky"];
export const SLOW_MS = 1200;
export const FLAKY_EVERY = 3;

const clone = (value) => JSON.parse(JSON.stringify(value));
// Mã không có thân: `new Response(body, {status})` ném lỗi nếu truyền thân (kể cả chuỗi "null").
const NO_BODY_STATUS = new Set([204, 205, 304]);
const FORM_TYPE = /^(?:multipart\/form-data|application\/x-www-form-urlencoded)/i;
// Dấu của phong bì phản hồi: chỉ `json(...)` mới tạo được, nên đối tượng nghiệp vụ có trường `status` không bị nhận nhầm.
const ENVELOPE = Symbol("mock-edge.envelope");
// Bản giả đang cài: bản giả → { below: fetch nó đã bọc, removed }; để gỡ không theo thứ tự ngược vẫn về đúng fetch.
const layers = new WeakMap();

/** Phong bì phản hồi `{status, body}` cho handler; trả đối tượng thường thì luôn là thân của phản hồi 200. */
export const json = (status, body) => ({ [ENVELOPE]: true, status, body });

/** Chọn kịch bản từ `?scenario=`; giá trị lạ về `default` để địa chỉ gõ nhầm vẫn mở được màn. */
export function scenarioFrom(href, fallback = "default") {
  const value = new URL(href, "http://prototype.invalid").searchParams.get("scenario");
  return SCENARIOS.includes(value) ? value : fallback;
}

function compile(pattern) {
  const [method, path] = pattern.split(" ");
  if (!method || !path || !path.startsWith("/")) {
    throw new TypeError(`Tuyến "${pattern}" phải có dạng "METHOD /đường".`);
  }
  const names = [];
  const source = path.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/:([A-Za-z_]\w*)/g, (_, name) => {
    names.push(name);
    return "([^/]+)";
  });
  return { method: method.toUpperCase(), regex: new RegExp(`^${source}$`), names, pattern };
}

function match(routes, method, path) {
  for (const route of routes) {
    if (route.method !== method) continue;
    const found = route.regex.exec(path);
    if (found) {
      try {
        const params = Object.fromEntries(route.names.map((name, i) => [name, decodeURIComponent(found[i + 1])]));
        return { route, params };
      } catch {
        return { malformed: true };
      }
    }
  }
  return null;
}

/**
 * Liệt kê tuyến để sinh khung hợp đồng API: mỗi tuyến một hàng, xếp theo đường rồi phương thức.
 * `contract` của handler (tuỳ chọn) mô tả `request` và `response` bằng chữ; thiếu thì để trống, không bịa.
 */
export function describeRoutes(handlers) {
  return Object.entries(handlers)
    .map(([pattern, handler]) => {
      const { method, path } = { method: pattern.split(" ")[0], path: pattern.split(" ")[1] };
      return { method, path, request: handler.contract?.request ?? "", response: handler.contract?.response ?? "" };
    })
    .sort((a, b) => a.path.localeCompare(b.path) || a.method.localeCompare(b.method));
}

/** Bảng Markdown của `describeRoutes`, để dán vào `api-contract.md`. */
export function contractTable(handlers) {
  const rows = describeRoutes(handlers).map((r) => `| ${r.method} | \`${r.path}\` | ${r.request} | ${r.response} |`);
  return ["| Phương thức | Đường | Yêu cầu | Phản hồi |", "|---|---|---|---|", ...rows].join("\n");
}

/**
 * Cài giả lập lên `target.fetch` (mặc định `globalThis`).
 * - `handlers`: `{"GET /api/items/:id": (ctx) => json(200, body)}`; `ctx` có `params`, `query`, `body`, `rawBody`, `form`, `state`, `scenario`.
 *   Thân `FormData`/`URLSearchParams`: `body` là null, `rawBody` là chuỗi đã đọc, `form` là đối tượng trường (File → tên tệp).
 *   Đặt mã bằng `json(status, body)`; trả đối tượng thường thì nó là thân của phản hồi 200.
 *   Mã 204/205/304 trả phản hồi không thân.
 * - `seed()`: dữ liệu ban đầu (trả mới mỗi lần gọi). `emptySeed()` (tuỳ chọn): dữ liệu của kịch bản `empty`.
 * - Kịch bản: `default`; `empty`; `error` (yêu cầu đọc đầu tiên lỗi 500, lần thử lại chạy được); `slow` (trễ `slowMs`);
 *   `flaky` (cứ `FLAKY_EVERY` yêu cầu lỗi một lần 503).
 * Yêu cầu ngoài `prefix` hoặc khác origin bị từ chối bằng TypeError: prototype không gọi mạng.
 * Đầu vào của `fetch` là chuỗi, `URL` hoặc `Request`. `uninstall()` về đúng `fetch` nó đã bọc, kể cả khi gỡ không theo thứ tự ngược.
 */
export function installMockEdge({
  handlers,
  seed,
  emptySeed,
  scenario = "default",
  prefix = "/api/",
  origin = globalThis.location?.origin ?? "http://localhost",
  target = globalThis,
  slowMs = SLOW_MS,
  wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms)),
}) {
  if (!handlers || typeof handlers !== "object") throw new TypeError("Cần `handlers`.");
  if (typeof seed !== "function") throw new TypeError("`seed` phải là hàm trả dữ liệu ban đầu.");
  const active = SCENARIOS.includes(scenario) ? scenario : "default";
  const routes = Object.entries(handlers).map(([pattern, run]) => ({ ...compile(pattern), run }));
  const original = target.fetch;
  const makeState = () => clone(active === "empty" && typeof emptySeed === "function" ? emptySeed() : seed());
  const edge = { state: makeState(), scenario: active, calls: [], failedOnce: false, count: 0 };

  const layer = { below: original, removed: false };
  const mocked = async (input, init = {}) => {
    // Đã gỡ nhưng còn bị lớp bọc ngoài (spy, Sentry) gọi tới: chuyển tiếp xuống lớp bên dưới, không trả dữ liệu giả nữa.
    if (layer.removed) return layer.below(input, init);
    // Đầu vào: chuỗi, `URL` (có `href`) hoặc `Request` (có `url`, `method`, thân).
    const url = new URL(typeof input === "string" ? input : (input.href ?? input.url), `${origin}/`);
    if (url.origin !== new URL(origin).origin || !url.pathname.startsWith(prefix)) {
      throw new TypeError("Prototype chỉ giả lập đường dưới tiền tố đã khai trên chính origin này và không gọi mạng.");
    }
    const method = (init.method ?? input.method ?? "GET").toUpperCase();
    // Thân: `init.body` thắng; không có thì đọc từ bản sao của `Request` (ky, openapi-fetch truyền `Request`).
    // Thân không phải chuỗi (Blob, URLSearchParams, Uint8Array, luồng) đọc qua `Response`, cùng đường với thân trong `Request`.
    // FormData và URLSearchParams không tuần tự hoá thành JSON: không parse, handler nhận `body: null`, `rawBody` và `form`.
    // Kiểu nội dung: `init.headers` thắng, rồi header của `Request`, rồi `type` của Blob; chỉ JSON hoặc không khai mới parse JSON.
    const fromRequest = typeof Request !== "undefined" && input instanceof Request ? input.headers : undefined;
    const contentType = new Headers(init.headers ?? fromRequest).get("content-type") ?? init.body?.type ?? "";
    let rawBody = null;
    let form = null;
    if (typeof init.body === "string") rawBody = init.body;
    else if (isFormBody(init.body)) {
      form = formFields(init.body);
      rawBody = await new Response(init.body).text();
    } else if (init.body !== undefined && init.body !== null) rawBody = await new Response(init.body).text();
    else if (init.body === undefined && typeof Request !== "undefined" && input instanceof Request) {
      // `Request` mang thân form (tải tệp qua ky, openapi-fetch): cùng cách với `init.body` là form.
      if (FORM_TYPE.test(contentType)) form = await input.clone().formData().then(formFields, () => null);
      rawBody = await input.clone().text();
    }
    // Chuỗi urlencoded qua `init` (kèm header) cũng cho `form`, giống thân `URLSearchParams`.
    if (form === null && typeof rawBody === "string" && /^application\/x-www-form-urlencoded/i.test(contentType)) {
      form = formFields(new URLSearchParams(rawBody));
    }
    edge.count += 1;
    edge.calls.push(`${method} ${url.pathname}`);
    if (active === "slow") await wait(slowMs);
    // `text/plain` là kiểu mặc định của `Request` có thân chuỗi: vẫn coi là JSON; kiểu khác (ảnh, PDF…) giữ `body: null`.
    const asJson = contentType === "" || /json|^text\/plain/i.test(contentType);
    const result = normalize(await respond({ method, url, rawBody, form, asJson, routes, edge }));
    if (NO_BODY_STATUS.has(result.status)) return new Response(null, { status: result.status });
    return new Response(JSON.stringify(result.body), {
      status: result.status,
      headers: { "content-type": "application/json; charset=utf-8" },
    });
  };
  layers.set(mocked, layer);
  target.fetch = mocked;

  edge.reset = () => {
    edge.state = makeState();
    edge.failedOnce = false;
    edge.count = 0;
    edge.calls.length = 0;
  };
  edge.uninstall = () => {
    layer.removed = true;
    // Có lớp khác đứng trên cùng (bản cài sau, spy): chỉ đánh dấu đã gỡ; lớp này chuyển tiếp xuống dưới khi bị gọi,
    // bản cài sau tự bỏ qua nó khi gỡ. Gọi lại sau khi lớp ngoài rời đi thì trả `fetch` về.
    if (target.fetch !== mocked) return;
    let restore = layer.below;
    for (let lower = layers.get(restore); lower?.removed; lower = layers.get(restore)) restore = lower.below;
    target.fetch = restore;
  };
  return edge;
}

/** Chuẩn hoá phong bì: mã ép số, không phải số nguyên 200–599 thì 500 có lời báo; thân `undefined` là `null`. */
function normalize(result) {
  const status = Number(result.status);
  if (!Number.isInteger(status) || status < 200 || status > 599) {
    return json(500, { error: `Giả lập lỗi: mã phản hồi giả lập không hợp lệ (${String(result.status)}); cần số nguyên 200–599.` });
  }
  return json(status, result.body === undefined ? null : result.body);
}

/** Thân dạng form (không phải JSON): `FormData` hoặc `URLSearchParams`. */
function isFormBody(value) {
  return (
    (typeof FormData !== "undefined" && value instanceof FormData) ||
    (typeof URLSearchParams !== "undefined" && value instanceof URLSearchParams)
  );
}

/** Đối tượng trường của form; mục `File` thay bằng tên tệp, khoá trùng lấy giá trị cuối. */
function formFields(value) {
  return Object.fromEntries(
    [...value.entries()].map(([key, field]) => [key, typeof field === "string" ? field : field.name]),
  );
}

async function respond({ method, url, rawBody, form, asJson, routes, edge }) {
  if (edge.scenario === "error" && method === "GET" && !edge.failedOnce) {
    edge.failedOnce = true;
    return json(500, { error: "Lỗi giả lập (kịch bản error): thử lại sẽ chạy được." });
  }
  if (edge.scenario === "flaky" && edge.count % FLAKY_EVERY === 0) {
    return json(503, { error: "Lỗi chập chờn giả lập (kịch bản flaky)." });
  }
  const found = match(routes, method, url.pathname);
  if (!found) return json(404, { error: `Prototype chưa giả lập ${method} ${url.pathname}.` });
  if (found.malformed) return json(400, { error: "Đường có mã phần trăm (%) không hợp lệ." });
  let body = null;
  if (form === null && asJson && typeof rawBody === "string" && rawBody !== "") {
    try {
      body = JSON.parse(rawBody);
    } catch {
      return json(400, { error: "Nội dung yêu cầu không phải JSON." });
    }
  }
  try {
    const out = await found.route.run({
      params: found.params,
      query: Object.fromEntries(url.searchParams),
      body,
      rawBody,
      form,
      state: edge.state,
      scenario: edge.scenario,
    });
    return out?.[ENVELOPE] === true ? out : json(200, out ?? null);
  } catch (error) {
    return json(500, { error: `Giả lập lỗi: ${error instanceof Error ? error.message : String(error)}` });
  }
}
