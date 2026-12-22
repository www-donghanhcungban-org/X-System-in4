// Chạy: node --test (Node ≥ 20; không cần cài gói). Kiểm hành vi của mock-edge.js bằng một `target` giả có `fetch`.
import assert from "node:assert/strict";
import test from "node:test";
import {
  contractTable,
  describeRoutes,
  FLAKY_EVERY,
  installMockEdge,
  json,
  scenarioFrom,
  SCENARIOS,
  SLOW_MS,
} from "./mock-edge.js";

const ORIGIN = "http://localhost:4173";
const seed = () => ({ items: [{ id: "1", name: "Một" }] });
const handlers = {
  "GET /api/items": ({ state, query }) => ({
    items: query.q ? state.items.filter((i) => i.name.includes(query.q)) : state.items,
  }),
  "GET /api/items/:id": ({ state, params }) => {
    const item = state.items.find((i) => i.id === params.id);
    return item ? json(200, item) : json(404, { error: "không có" });
  },
  "POST /api/items": ({ state, body }) => {
    const item = { id: String(state.items.length + 1), name: body.name };
    state.items.push(item);
    return json(201, item);
  },
  "GET /api/boom": () => {
    throw new Error("nổ");
  },
};
handlers["GET /api/items"].contract = { request: "q (tuỳ chọn)", response: "{ items: Item[] }" };

function setup(options = {}) {
  const target = { fetch: async () => new Response("thật") };
  const edge = installMockEdge({ handlers, seed, origin: ORIGIN, target, wait: async () => {}, ...options });
  const get = (path, init) => target.fetch(`${ORIGIN}${path}`, init);
  return { target, edge, get };
}

const body = async (response) => JSON.parse(await response.text());

test("tuyến khớp tham số đường, query và thân JSON", async () => {
  const { get } = setup();
  assert.deepEqual(await body(await get("/api/items")), { items: [{ id: "1", name: "Một" }] });
  assert.deepEqual(await body(await get("/api/items?q=zzz")), { items: [] });
  assert.equal((await get("/api/items/1")).status, 200);
  assert.equal((await get("/api/items/9")).status, 404);
  const created = await get("/api/items", { method: "POST", body: JSON.stringify({ name: "Hai" }) });
  assert.equal(created.status, 201);
  assert.equal((await body(await get("/api/items"))).items.length, 2);
});

test("đường lạ trả 404 JSON, thân hỏng trả 400, handler ném lỗi trả 500", async () => {
  const { get } = setup();
  assert.equal((await get("/api/khong-co")).status, 404);
  assert.equal((await get("/api/items", { method: "POST", body: "{hỏng" })).status, 400);
  const boom = await get("/api/boom");
  assert.equal(boom.status, 500);
  assert.match((await body(boom)).error, /nổ/);
});

test("yêu cầu ngoài tiền tố hoặc khác origin bị từ chối, không gọi mạng", async () => {
  const { target } = setup();
  await assert.rejects(() => target.fetch(`${ORIGIN}/khac/duong`), TypeError);
  await assert.rejects(() => target.fetch("https://example.com/api/items"), TypeError);
});

test("kịch bản empty dùng emptySeed, các kịch bản khác dùng seed", async () => {
  const empty = setup({ scenario: "empty", emptySeed: () => ({ items: [] }) });
  assert.deepEqual(await body(await empty.get("/api/items")), { items: [] });
  const normal = setup({ scenario: "empty" });
  assert.equal((await body(await normal.get("/api/items"))).items.length, 1);
});

test("kịch bản error: yêu cầu đọc đầu tiên lỗi 500, thử lại chạy được", async () => {
  const { get, edge } = setup({ scenario: "error" });
  assert.equal((await get("/api/items")).status, 500);
  assert.equal((await get("/api/items")).status, 200);
  edge.reset();
  assert.equal((await get("/api/items")).status, 500);
});

test("kịch bản error không làm hỏng yêu cầu ghi", async () => {
  const { get } = setup({ scenario: "error" });
  const created = await get("/api/items", { method: "POST", body: JSON.stringify({ name: "Ba" }) });
  assert.equal(created.status, 201);
});

test("kịch bản slow chờ slowMs ở mọi yêu cầu", async () => {
  const waits = [];
  const { get } = setup({ scenario: "slow", wait: async (ms) => waits.push(ms) });
  await get("/api/items");
  await get("/api/items/1");
  assert.deepEqual(waits, [SLOW_MS, SLOW_MS]);
  const custom = [];
  const other = setup({ scenario: "slow", slowMs: 50, wait: async (ms) => custom.push(ms) });
  await other.get("/api/items");
  assert.deepEqual(custom, [50]);
});

test("kịch bản flaky lỗi 503 cứ FLAKY_EVERY yêu cầu một lần", async () => {
  const { get } = setup({ scenario: "flaky" });
  const statuses = [];
  for (let i = 0; i < FLAKY_EVERY * 2; i += 1) statuses.push((await get("/api/items")).status);
  assert.deepEqual(statuses, [200, 200, 503, 200, 200, 503]);
});

test("kịch bản lạ về default; scenarioFrom đọc ?scenario= và có giá trị dự phòng", () => {
  assert.equal(setup({ scenario: "khong-co" }).edge.scenario, "default");
  assert.equal(scenarioFrom(`${ORIGIN}/x?scenario=empty`), "empty");
  assert.equal(scenarioFrom(`${ORIGIN}/x?scenario=gõ-nhầm`), "default");
  assert.equal(scenarioFrom(`${ORIGIN}/x`, "slow"), "slow");
  assert.deepEqual(SCENARIOS, ["default", "empty", "error", "slow", "flaky"]);
});

test("uninstall trả lại fetch ban đầu; reset đặt lại dữ liệu và bộ đếm", async () => {
  const { target, edge, get } = setup();
  const mocked = target.fetch;
  await get("/api/items", { method: "POST", body: JSON.stringify({ name: "Bốn" }) });
  edge.reset();
  assert.equal((await body(await get("/api/items"))).items.length, 1);
  assert.equal(edge.calls.length, 1);
  edge.uninstall();
  assert.notEqual(target.fetch, mocked);
  assert.equal(await (await target.fetch("x")).text(), "thật");
});

test("cấu hình sai bị từ chối ngay", () => {
  assert.throws(() => installMockEdge({ seed, target: {} }), TypeError);
  assert.throws(() => installMockEdge({ handlers, target: {} }), TypeError);
  assert.throws(() => installMockEdge({ handlers: { "items": () => ({}) }, seed, target: {} }), TypeError);
});

test("describeRoutes và contractTable liệt kê tuyến để sinh khung hợp đồng, không bịa mô tả", () => {
  const routes = describeRoutes(handlers);
  assert.deepEqual(
    routes.map((r) => `${r.method} ${r.path}`),
    ["GET /api/boom", "GET /api/items", "POST /api/items", "GET /api/items/:id"],
  );
  assert.equal(routes[1].request, "q (tuỳ chọn)");
  assert.equal(routes[0].request, "");
  const table = contractTable(handlers);
  assert.match(table, /^\| Phương thức \| Đường \| Yêu cầu \| Phản hồi \|/);
  assert.match(table, /\| GET \| `\/api\/items` \| q \(tuỳ chọn\) \| \{ items: Item\[\] \} \|/);
  assert.equal(table.split("\n").length, 2 + routes.length);
});

test("mã không thân (204, 205, 304) trả Response không thân, fetch không bị từ chối", async () => {
  const { get } = setup({
    handlers: {
      "DELETE /api/items/:id": () => json(204, null),
      "GET /api/reset": () => json(205),
      "GET /api/cached": () => json(304, null),
    },
  });
  for (const [path, init, status] of [
    ["/api/items/1", { method: "DELETE" }, 204],
    ["/api/reset", undefined, 205],
    ["/api/cached", undefined, 304],
  ]) {
    const response = await get(path, init);
    assert.equal(response.status, status);
    assert.equal(response.body, null);
    assert.equal(await response.text(), "");
  }
});

test("đầu vào là Request: lấy thân từ Request, init.body (nếu có) thắng", async () => {
  const { target } = setup();
  const request = new Request(`${ORIGIN}/api/items`, { method: "POST", body: JSON.stringify({ name: "Từ Request" }) });
  const created = await target.fetch(request);
  assert.equal(created.status, 201);
  assert.equal((await body(created)).name, "Từ Request");
  const override = new Request(`${ORIGIN}/api/items`, { method: "POST", body: JSON.stringify({ name: "Bị thay" }) });
  const replaced = await target.fetch(override, { body: JSON.stringify({ name: "Từ init" }) });
  assert.equal((await body(replaced)).name, "Từ init");
  const read = await target.fetch(new Request(`${ORIGIN}/api/items`));
  assert.equal(read.status, 200);
  assert.equal((await body(read)).items.length, 3);
});

test("đầu vào là URL được chấp nhận; URL ngoài tiền tố vẫn bị từ chối", async () => {
  const { target } = setup();
  const response = await target.fetch(new URL("/api/items", ORIGIN));
  assert.equal(response.status, 200);
  assert.equal((await body(response)).items.length, 1);
  await assert.rejects(() => target.fetch(new URL("/khac", ORIGIN)), TypeError);
});

test("mã phần trăm hỏng trong đường trả 400 JSON, mã hợp lệ được giải Unicode", async () => {
  const { get } = setup({ handlers: { "GET /api/echo/:v": ({ params }) => ({ v: params.v }) } });
  const bad = await get("/api/echo/%E0%A4%A");
  assert.equal(bad.status, 400);
  assert.match((await body(bad)).error, /%/);
  assert.deepEqual(await body(await get("/api/echo/M%E1%BB%99t")), { v: "Một" });
});

test("đối tượng nghiệp vụ có trường số status vẫn là thân 200; chỉ phong bì của json() mới đặt mã", async () => {
  const { get } = setup({
    handlers: {
      "GET /api/order": () => ({ id: 1, status: 3 }),
      "GET /api/raw": () => ({ status: 201, body: "thô" }),
      "GET /api/made": () => json(202, { ok: true }),
    },
  });
  const order = await get("/api/order");
  assert.equal(order.status, 200);
  assert.deepEqual(await body(order), { id: 1, status: 3 });
  const raw = await get("/api/raw");
  assert.equal(raw.status, 200);
  assert.deepEqual(await body(raw), { status: 201, body: "thô" });
  const made = await get("/api/made");
  assert.equal(made.status, 202);
  assert.deepEqual(await body(made), { ok: true });
});

test("gỡ cài không theo thứ tự ngược vẫn trả đúng fetch, không đạp lên bản cài sau", () => {
  const install = (target) => installMockEdge({ handlers, seed, origin: ORIGIN, target, wait: async () => {} });
  const make = () => {
    const base = async () => new Response("thật");
    const target = { fetch: base };
    const a = install(target);
    const fetchA = target.fetch;
    const b = install(target);
    return { base, target, a, b, fetchA, fetchB: target.fetch };
  };
  // Gỡ theo thứ tự cài: a trước, b sau.
  const forward = make();
  forward.a.uninstall();
  assert.equal(forward.target.fetch, forward.fetchB);
  forward.b.uninstall();
  assert.equal(forward.target.fetch, forward.base);
  // Gỡ theo thứ tự ngược: b trước (về bản của a), a sau (về bản gốc).
  const reverse = make();
  reverse.b.uninstall();
  assert.equal(reverse.target.fetch, reverse.fetchA);
  reverse.a.uninstall();
  assert.equal(reverse.target.fetch, reverse.base);
  // Gỡ hai lần không đổi gì.
  const twice = make();
  twice.a.uninstall();
  twice.a.uninstall();
  assert.equal(twice.target.fetch, twice.fetchB);
  // Ba lớp: gỡ giữa, rồi trên cùng (về bản của a), rồi dưới cùng (về bản gốc).
  const base = async () => new Response("thật");
  const target = { fetch: base };
  const x = install(target);
  const fetchX = target.fetch;
  const y = install(target);
  const z = install(target);
  y.uninstall();
  assert.notEqual(target.fetch, fetchX);
  z.uninstall();
  assert.equal(target.fetch, fetchX);
  x.uninstall();
  assert.equal(target.fetch, base);
});

test("gỡ cài khi có lớp bọc ngoài (spy): lớp đã gỡ chuyển tiếp xuống dưới, gỡ lần hai khi spy rời thì về fetch gốc", async () => {
  const base = async () => new Response("thật");
  const target = { fetch: base };
  const a = installMockEdge({ handlers, seed, origin: ORIGIN, target, wait: async () => {} });
  const fetchA = target.fetch;
  const seen = [];
  const spy = (...args) => {
    seen.push(args[0]);
    return fetchA(...args);
  };
  target.fetch = spy;
  assert.equal((await body(await target.fetch(`${ORIGIN}/api/items`))).items.length, 1);
  a.uninstall();
  // Spy vẫn đứng trên cùng, không bị đạp; lớp đã gỡ không còn trả dữ liệu giả.
  assert.equal(target.fetch, spy);
  assert.equal(await (await target.fetch(`${ORIGIN}/api/items`)).text(), "thật");
  assert.equal(seen.length, 2);
  assert.equal(a.calls.length, 1);
  // Spy rời đi, lớp đã gỡ lại đứng trên cùng: gỡ lần hai trả đúng fetch gốc.
  target.fetch = fetchA;
  a.uninstall();
  assert.equal(target.fetch, base);
  a.uninstall();
  assert.equal(target.fetch, base);
});

test("json(): mã không hợp lệ thành 500 JSON có lời báo, mã dạng chuỗi được ép số, thân undefined là null", async () => {
  const { get } = setup({
    handlers: {
      "GET /api/null": () => json(null, {}),
      "GET /api/nan": () => json(Number.NaN, {}),
      "GET /api/low": () => json(99, {}),
      "GET /api/high": () => json(600, {}),
      "GET /api/frac": () => json(200.5, {}),
      "GET /api/text": () => json("abc", {}),
      "GET /api/str204": () => json("204", null),
      "GET /api/str201": () => json("201", { ok: true }),
      "GET /api/nobody": () => json(201),
    },
  });
  for (const path of ["null", "nan", "low", "high", "frac", "text"]) {
    const response = await get(`/api/${path}`);
    assert.equal(response.status, 500, path);
    assert.match((await body(response)).error, /mã phản hồi giả lập không hợp lệ/);
  }
  const noBody = await get("/api/str204");
  assert.equal(noBody.status, 204);
  assert.equal(await noBody.text(), "");
  const text201 = await get("/api/str201");
  assert.equal(text201.status, 201);
  assert.deepEqual(await body(text201), { ok: true });
  const empty = await get("/api/nobody");
  assert.equal(empty.status, 201);
  assert.equal(await empty.json(), null);
});

test("handler async: kết quả được chờ; phong bì, đối tượng và ngoại lệ bất đồng bộ xử lý như đồng bộ", async () => {
  const { get } = setup({
    handlers: {
      "GET /api/made": async () => json(201, { ok: true }),
      "GET /api/plain": async () => ({ v: 1 }),
      "GET /api/none": async () => json(204),
      "GET /api/late": async () => {
        await Promise.resolve();
        return json(202, { late: true });
      },
      "GET /api/reject": async () => {
        throw new Error("nổ bất đồng bộ");
      },
      "GET /api/bad": async () => json(42, {}),
    },
  });
  const made = await get("/api/made");
  assert.equal(made.status, 201);
  assert.deepEqual(await body(made), { ok: true });
  assert.deepEqual(await body(await get("/api/plain")), { v: 1 });
  assert.equal((await get("/api/none")).status, 204);
  const late = await get("/api/late");
  assert.equal(late.status, 202);
  assert.deepEqual(await body(late), { late: true });
  const reject = await get("/api/reject");
  assert.equal(reject.status, 500);
  assert.match((await body(reject)).error, /nổ bất đồng bộ/);
  assert.equal((await get("/api/bad")).status, 500);
});

test("init.body không phải chuỗi (Blob, URLSearchParams, Uint8Array) được đọc như thân trong Request", async () => {
  const { get, target } = setup({ handlers: { "POST /api/echo": ({ body: sent }) => ({ sent }) } });
  const json1 = JSON.stringify({ name: "Một" });
  const bodies = {
    blob: new Blob([json1]),
    bytes: new TextEncoder().encode(json1),
    stream: new Response(json1).body,
  };
  for (const [name, init] of Object.entries(bodies)) {
    const response = await get("/api/echo", { method: "POST", body: init, duplex: "half" });
    assert.deepEqual(await body(response), { sent: { name: "Một" } }, name);
  }
  const viaRequest = await target.fetch(new Request(`${ORIGIN}/api/echo`, { method: "POST", body: new Blob([json1]) }));
  assert.deepEqual(await body(viaRequest), { sent: { name: "Một" } });
  const broken = await get("/api/echo", { method: "POST", body: new Blob(["{hỏng"]) });
  assert.equal(broken.status, 400);
  const nothing = await get("/api/echo", { method: "POST", body: null });
  assert.deepEqual(await body(nothing), { sent: null });
});

test("thân FormData (có File) và URLSearchParams: handler chạy với body null, rawBody và form; Blob JSON hỏng vẫn 400", async () => {
  const seen = [];
  const { get } = setup({
    handlers: {
      "POST /api/upload": (ctx) => {
        seen.push(ctx);
        return json(201, { ok: true });
      },
    },
  });
  const data = new FormData();
  data.append("title", "Báo cáo tháng 12");
  data.append("file", new File(["nội dung"], "bao-cao.txt", { type: "text/plain" }));
  const upload = await get("/api/upload", { method: "POST", body: data });
  assert.equal(upload.status, 201);
  assert.equal(seen[0].body, null);
  assert.deepEqual(seen[0].form, { title: "Báo cáo tháng 12", file: "bao-cao.txt" });
  assert.match(seen[0].rawBody, /name="title"/);
  assert.match(seen[0].rawBody, /filename="bao-cao\.txt"/);

  const urlencoded = await get("/api/upload", { method: "POST", body: new URLSearchParams({ a: "1", ten: "Một" }) });
  assert.equal(urlencoded.status, 201);
  assert.equal(seen[1].body, null);
  assert.deepEqual(seen[1].form, { a: "1", ten: "Một" });
  assert.equal(seen[1].rawBody, "a=1&ten=M%E1%BB%99t");

  const empty = await get("/api/upload", { method: "POST", body: new URLSearchParams() });
  assert.equal(empty.status, 201);
  assert.deepEqual(seen[2].form, {});
  assert.equal(seen[2].rawBody, "");

  const json1 = await get("/api/upload", { method: "POST", body: JSON.stringify({ a: 1 }) });
  assert.equal(json1.status, 201);
  assert.deepEqual(seen[3].body, { a: 1 });
  assert.equal(seen[3].form, null);

  const broken = await get("/api/upload", { method: "POST", body: new Blob(["{hỏng"]) });
  assert.equal(broken.status, 400);
  assert.equal(seen.length, 4);
});

test("thân thô theo content-type: tải ảnh không bị 400, urlencoded qua init có form, multipart hỏng không ném lỗi", async () => {
  const seen = [];
  const { get, target } = setup({
    handlers: {
      "PUT /api/avatar": (ctx) => {
        seen.push(ctx);
        return json(201, { ok: true });
      },
    },
  });
  const png = await get("/api/avatar", { method: "PUT", headers: { "content-type": "image/png" }, body: new Blob(["\x89PNG"]) });
  assert.equal(png.status, 201);
  assert.equal(seen[0].body, null);
  assert.equal(seen[0].form, null);
  const blobTyped = await get("/api/avatar", { method: "PUT", body: new Blob(["xyz"], { type: "image/webp" }) });
  assert.equal(blobTyped.status, 201);
  assert.equal(seen[1].body, null);
  const urlencoded = await get("/api/avatar", {
    method: "PUT",
    headers: { "content-type": "application/x-www-form-urlencoded; charset=UTF-8" },
    body: "a=1&b=2",
  });
  assert.equal(urlencoded.status, 201);
  assert.deepEqual(seen[2].form, { a: "1", b: "2" });
  const brokenMultipart = await target.fetch(
    new Request(`${ORIGIN}/api/avatar`, { method: "PUT", headers: { "content-type": "multipart/form-data; boundary=x" }, body: "rác" }),
  );
  assert.equal(brokenMultipart.status, 201);
  assert.equal(seen[3].form, null);
  const jsonHeader = await get("/api/avatar", { method: "PUT", headers: { "content-type": "application/json" }, body: "{hỏng" });
  assert.equal(jsonHeader.status, 400);
  const plain = await target.fetch(new Request(`${ORIGIN}/api/avatar`, { method: "PUT", body: JSON.stringify({ a: 1 }) }));
  assert.equal(plain.status, 201);
  assert.deepEqual(seen[4].body, { a: 1 });
});

test("Request mang thân form (ky, openapi-fetch tải tệp): handler chạy với body null và form, không bị 400", async () => {
  const seen = [];
  const { target } = setup({
    handlers: {
      "POST /api/upload": (ctx) => {
        seen.push(ctx);
        return json(201, { ok: true });
      },
    },
  });
  const data = new FormData();
  data.append("title", "Từ Request");
  data.append("file", new File(["x"], "a.txt"));
  const viaForm = await target.fetch(new Request(`${ORIGIN}/api/upload`, { method: "POST", body: data }));
  assert.equal(viaForm.status, 201);
  assert.equal(seen[0].body, null);
  assert.deepEqual(seen[0].form, { title: "Từ Request", file: "a.txt" });
  const viaParams = await target.fetch(
    new Request(`${ORIGIN}/api/upload`, { method: "POST", body: new URLSearchParams({ a: "1" }) }),
  );
  assert.equal(viaParams.status, 201);
  assert.deepEqual(seen[1].form, { a: "1" });
});
