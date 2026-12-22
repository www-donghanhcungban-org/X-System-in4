#!/usr/bin/env node
// Cổng render thật (UX-A11Y-001, 013, 028, 029). Cách dùng và mã thoát: README cùng thư mục.
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { join, relative, resolve, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const HEIGHT = 800;
const FRAME_COUNT = 4;
const FRAME_GAP_MS = 150;
const FRAME_MAX_SIDE = 128;
const DESKTOP = 1280;
const REFLOW_WIDTH = 400;
const REFLOW_REPORT_LIMIT = 20;
const THEMES = ['light', 'dark'];
const STATES = ['default', 'hover', 'focus'];
const INTERACTIVE = 'a[href], button:not([disabled]), input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea:not([disabled]), [role=button], [tabindex]:not([tabindex="-1"])';
const EXCEPTION_FIELDS = ['target', 'width', 'theme', 'state', 'check', 'element', 'reason', 'evidence', 'expires'];

const toUrl = (target) => /^https?:|^file:/i.test(target) ? new URL(target).href : pathToFileURL(resolve(target)).href;
const isPositiveInteger = (value) => Number.isSafeInteger(value) && value > 0;
const csv = (value) => value.split(',').map((item) => item.trim());

function options(args) {
  const { values, positionals } = parseArgs({
    args,
    allowPositionals: true,
    options: {
      widths: { type: 'string', default: '320,280' },
      themes: { type: 'string', default: 'light' },
      limit: { type: 'string', default: '60' },
      tags: { type: 'string', default: 'wcag2a,wcag2aa,wcag21a,wcag21aa,wcag22aa' },
      exceptions: { type: 'string' },
      strict: { type: 'boolean' },
      frames: { type: 'boolean' },
      reference: { type: 'string' },
      'update-reference': { type: 'boolean' },
      'max-diff': { type: 'string', default: '0.001' },
    },
  });
  if (!positionals.length || positionals.some((target) => !target.trim())) {
    throw new Error('Thiếu đích. Dùng node verify-render.mjs <url|file.html>...');
  }
  const widths = csv(values.widths).map(Number);
  const themes = csv(values.themes);
  const limit = Number(values.limit);
  const tags = csv(values.tags);
  if (widths.some((width) => !isPositiveInteger(width))) throw new Error('--widths cần số nguyên dương');
  if (themes.some((theme) => !THEMES.includes(theme))) throw new Error('--themes chỉ nhận light,dark');
  if (!isPositiveInteger(limit)) throw new Error('--limit cần số nguyên dương');
  if (tags.some((tag) => !tag)) throw new Error('--tags cần tag axe không rỗng');
  const maxDiff = Number(values['max-diff']);
  if (!(maxDiff >= 0 && maxDiff <= 1)) throw new Error('--max-diff cần số từ 0 đến 1');
  if (values['update-reference'] && !values.reference) throw new Error('--update-reference cần --reference <thư mục>');
  return {
    targets: [...new Set(positionals.map(toUrl))],
    widths: [...new Set([DESKTOP, ...widths])],
    themes: [...new Set(themes)],
    limit, tags,
    exceptionsFile: values.exceptions,
    strict: values.strict,
    frames: values.frames,
    reference: values.reference && resolve(values.reference),
    updateReference: values['update-reference'],
    maxDiff,
  };
}

function dateStamp(value) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(value + 'T00:00:00Z');
  return !Number.isNaN(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

const scopeKey = ({ target, width, theme, state, check, element }) => (
  JSON.stringify([target, width, theme, state, check, element])
);

function validateException(item, index) {
  const field = `exceptions[${index}]`;
  if (!item || typeof item !== 'object' || Object.keys(item).length !== EXCEPTION_FIELDS.length ||
      EXCEPTION_FIELDS.some((key) => !Object.hasOwn(item, key))) {
    throw new Error(`${field} sai cấu trúc`);
  }
  for (const key of EXCEPTION_FIELDS.filter((key) => key !== 'width')) {
    if (typeof item[key] !== 'string' || !item[key].trim()) throw new Error(`${field}.${key} cần chuỗi không rỗng`);
  }
  if (!isPositiveInteger(item.width) || !THEMES.includes(item.theme) || !STATES.includes(item.state)) {
    throw new Error(`${field} sai width, theme hoặc state`);
  }
  const axe = /^axe:[a-z0-9-]+$/.test(item.check) && item.state === 'default';
  // Dấu `*` đã escape (CSS.escape của id có sao) là ký tự thật, chỉ dấu trần mới là ký tự đại diện.
  const unescaped = item.element.replace(/\\[\s\S]/g, '');
  if ((!axe && !['contrast', 'reflow', 'frames', 'reference'].includes(item.check)) || item.target.includes('*') || unescaped.includes('*')) {
    throw new Error(`${field} sai check hoặc có ký tự đại diện`);
  }
  if (!dateStamp(item.expires)) throw new Error(`${field}.expires cần ngày UTC YYYY-MM-DD hợp lệ`);
  return { ...item, target: toUrl(item.target) };
}

async function readExceptions(file, today) {
  const entries = new Map();
  if (file === undefined) return entries;
  const doc = JSON.parse(await readFile(file, 'utf8'));
  if (doc?.schema !== 1 || !Array.isArray(doc.exceptions) || Object.keys(doc).length !== 2) {
    throw new Error('Tệp --exceptions cần schema 1 và mảng exceptions');
  }
  for (const [index, raw] of doc.exceptions.entries()) {
    const item = validateException(raw, index);
    const key = scopeKey(item);
    if (entries.has(key)) throw new Error(`Ngoại lệ trùng phạm vi ở exceptions[${index}]`);
    entries.set(key, { ...item, expired: item.expires < today, applied: false });
  }
  return entries;
}

// Chạy trong trang: màu chữ hiệu dụng trên nền hiệu dụng của phần tử (canvas chuyển mọi màu CSS về sRGB). Đo cả chữ của
// phần tử con và nội dung ::before/::after (mỗi phần có màu riêng), trả kết quả đo được tệ nhất; đi theo cây phẳng (slot,
// shadow host). Độ mờ, bộ lọc, hoà trộn ở bất kỳ tổ tiên nào, chữ trong suốt, pseudo có nền hay định vị riêng, khung con
// không có nền đục làm màu thật không tính được: phần đó thành `unmeasured`, nhưng vi phạm đã đo ở phần khác vẫn được trả.
const measure = (el, nested) => {
  const ctx = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
  if (!ctx) return { unmeasured: 'không đọc được màu qua canvas' };
  const rgba = (c) => { ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = '#000'; ctx.fillStyle = c; ctx.fillRect(0, 0, 1, 1); const d = ctx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const up = (n) => n.assignedSlot || n.parentElement || n.getRootNode().host || null;
  // Slot có nội dung gán, kể cả nút chữ, thì phần dự phòng không được vẽ.
  const flatKids = (n) => {
    const assigned = n.localName === 'slot' ? n.assignedNodes() : [];
    return assigned.length ? assigned : [...(n.shadowRoot || n).childNodes];
  };
  const hasText = (n) => flatKids(n).some((c) => c.nodeType === Node.TEXT_NODE && c.textContent.trim());
  // `display: contents` (kể cả slot mặc định) không có hộp nên checkVisibility trả false: xét theo cha trong cây phẳng.
  const shown = (n) => n === el || (getComputedStyle(n).display === 'contents' ? shown(up(n)) : n.checkVisibility({ opacityProperty: true, visibilityProperty: true }));
  const nodes = [el];
  let unmeasured;
  for (let i = 0; i < nodes.length; i++) {
    const children = flatKids(nodes[i]).filter((n) => n.nodeType === Node.ELEMENT_NODE);
    const remaining = 200 - nodes.length;
    nodes.push(...children.slice(0, remaining));
    if (children.length > remaining) {
      unmeasured = 'còn phần tử con ngoài giới hạn đo tương phản';
      break;
    }
  }
  const visible = nodes.filter(shown);
  const readings = visible.filter((n) => n === el || hasText(n)).map((n) => [n, null]);
  if (visible.length > 50) unmeasured ??= 'còn phần tử chưa xét nội dung giả';
  for (const node of visible.slice(0, 50)) {
    for (const pseudo of ['::before', '::after']) {
      const content = getComputedStyle(node, pseudo).content;
      if (content && !['none', 'normal'].includes(content)) readings.push([node, pseudo]);
    }
  }
  const read = ([node, pseudo]) => {
    const layers = [];
    for (let n = node; n; n = up(n)) {
      const s = getComputedStyle(n);
      if (s.opacity !== '1' || s.filter !== 'none' || s.mixBlendMode !== 'normal') return { unmeasured: 'độ mờ, bộ lọc hay chế độ hoà trộn' };
    }
    for (let n = node; n; n = up(n)) {
      const s = getComputedStyle(n);
      if (s.backgroundImage !== 'none') return { unmeasured: 'nền là ảnh/gradient' };
      const bg = rgba(s.backgroundColor);
      if (bg[3] > 0) layers.push(bg);
      if (bg[3] === 1) break;
    }
    if (layers.at(-1)?.[3] !== 1 && nested) return { unmeasured: 'khung con không có nền đục (nền thật là trang ngoài)' };
    if (layers.at(-1)?.[3] !== 1) {
      // Canvas của trang dùng color-scheme thực tế của root, kể cả khi root và body trong suốt.
      const root = node.ownerDocument.documentElement;
      const probe = node.ownerDocument.createElement('span');
      probe.style.setProperty('all', 'initial', 'important');
      probe.style.setProperty('color-scheme', 'inherit', 'important');
      probe.style.setProperty('color', 'Canvas', 'important');
      probe.style.setProperty('display', 'none', 'important');
      root.append(probe);
      const color = getComputedStyle(probe).color;
      probe.remove();
      if (!/^(?:rgba?|color)\(/.test(color)) return { unmeasured: 'không xác định được màu Canvas của trang' };
      const canvas = rgba(color);
      if (canvas[3] !== 1) return { unmeasured: 'không xác định được màu Canvas của trang' };
      layers.push(canvas);
    }
    let base = layers.pop().slice(0, 3);
    for (const [r, g, b, a] of layers.reverse()) base = [r * a + base[0] * (1 - a), g * a + base[1] * (1 - a), b * a + base[2] * (1 - a)];
    const s = getComputedStyle(node, pseudo);
    if (pseudo && (s.backgroundImage !== 'none' || rgba(s.backgroundColor)[3] > 0 || ['absolute', 'fixed'].includes(s.position))) {
      return { unmeasured: 'nội dung giả có nền hoặc định vị riêng' };
    }
    if (pseudo && (s.opacity !== '1' || s.filter !== 'none')) return { unmeasured: 'độ mờ hoặc bộ lọc của nội dung giả' };
    if (pseudo && ['""', "''"].includes(s.content)) return { skip: true };
    const fg = rgba(s.webkitTextFillColor || s.color);
    if (fg[3] === 0) return { unmeasured: 'chữ trong suốt' };
    const text = [0, 1, 2].map((i) => fg[i] * fg[3] + base[i] * (1 - fg[3]));
    const [hi, lo] = [lum(text), lum(base)].sort((x, y) => y - x);
    const px = parseFloat(s.fontSize), bold = Number(s.fontWeight) >= 700;
    const large = px >= 24 || (px >= 18.66 && bold);
    return { ratio: (hi + 0.05) / (lo + 0.05), need: large ? 3 : 4.5 };
  };
  let worst = null;
  for (const item of readings) {
    const reading = read(item);
    if (reading.skip) continue;
    if (reading.unmeasured) unmeasured ??= reading.unmeasured;
    else if (!worst || reading.ratio / reading.need < worst.ratio / worst.need) worst = reading;
  }
  return { ...worst, unmeasured, label: (el.getAttribute('aria-label') || el.textContent || el.tagName).trim().slice(0, 40) };
};

// Tạo định danh ổn định cho phạm vi ngoại lệ, ưu tiên id duy nhất rồi dùng đường CSS đầy đủ.
function elementPath(el, shadow = 'omit') {
  const parts = [];
  for (let node = el; node; node = node.parentElement) {
    const tag = CSS.escape(node.localName);
    if (node.id) {
      const id = '#' + CSS.escape(node.id);
      if (node.getRootNode().querySelectorAll(id).length === 1) {
        parts.unshift(id);
        break;
      }
    }
    let index = 1;
    for (let previous = node.previousElementSibling; previous; previous = previous.previousElementSibling) {
      if (previous.localName === node.localName) index++;
    }
    parts.unshift(`${tag}:nth-of-type(${index})`);
  }
  const root = el.getRootNode();
  const local = parts.join(' > ');
  if (root instanceof ShadowRoot) {
    if (shadow === 'omit') return null;
    if (shadow === 'composed') {
      const host = elementPath(root.host, shadow);
      return host === null ? null : `${host} >>> ${local}`;
    }
  } else if (shadow === 'composed' && !(root instanceof Document)) {
    return null;
  }
  return local;
}

// Định danh trong báo cáo không mang userinfo, query hay fragment của đích (có thể chứa khoá hoặc phiên);
// khoá phạm vi ngoại lệ vẫn so URL đầy đủ.
function reportTarget(target) {
  const url = new URL(target);
  const hidden = Boolean(url.username || url.password || url.search || url.hash);
  url.username = '';
  url.password = '';
  url.search = '';
  url.hash = '';
  return hidden ? `${url.href}[đã che]` : url.href;
}

// Thông điệp lỗi của trình duyệt (từ chối kết nối, hết giờ) in lại nguyên URL đích: che như định danh trong báo cáo.
const URL_IN_TEXT = /\b(?:https?|file):\/\/[^\s"'<>]+(?: che\])?/gi;
function redactUrls(text) {
  return String(text).replace(URL_IN_TEXT, (raw) => {
    if (raw.endsWith(' che]')) return raw; // đã qua `reportTarget`: giữ nguyên, không che lần hai
    try {
      return reportTarget(raw);
    } catch {
      return '[url đã che]';
    }
  });
}

function scopeText({ target, width, theme, state, check, element }) {
  const group = `target=${JSON.stringify(reportTarget(target))} viewport=${width}x${HEIGHT} theme=${theme} state=${state}`;
  return check ? `${group} check=${check} element=${JSON.stringify(element)}` : group;
}

function tally() {
  return { measured: 0, unmeasured: 0, exempted: 0 };
}

function printTally(label, scope, { measured, unmeasured, exempted }) {
  console.log(`${label} ${scopeText(scope)} measured=${measured} unmeasured=${unmeasured} exempted=${exempted}`);
}

function recordUnknown(results, counts, scope, detail, show = true) {
  counts.unmeasured++;
  results.unmeasured++;
  if (show) console.log(`UNMEASURED ${scopeText(scope)} — ${detail}`);
  const exception = scope.element === null ? undefined : results.exceptions.get(scopeKey(scope));
  if (exception && !exception.expired) {
    counts.exempted++;
    results.exempted++;
    exception.applied = true;
    if (show) console.log(`EXEMPTED ${scopeText(scope)} expires=${exception.expires} reason=${JSON.stringify(exception.reason)} evidence=${JSON.stringify(exception.evidence)}`);
  }
}

function recordViolation(results, scope, detail) {
  results.violations++;
  console.log(`✗ ${scopeText(scope)} — ${detail}`);
}

const axeElement = (target) => target.length === 1 && typeof target[0] === 'string' ? target[0] : JSON.stringify(target);

async function auditAxe(page, AxeBuilder, tags, scope, results) {
  const axe = await new AxeBuilder({ page }).withTags(tags).analyze();
  const counts = tally();
  const defaultScope = { ...scope, state: 'default' };
  if (![axe.passes, axe.violations, axe.incomplete, axe.inapplicable].some((rules) => rules.length)) {
    recordUnknown(results, counts, { ...defaultScope, check: 'axe', element: null }, '--tags không chọn quy tắc axe nào');
  }
  for (const rule of axe.passes) counts.measured += rule.nodes.length;
  for (const rule of axe.violations) {
    for (const node of rule.nodes) {
      counts.measured++;
      recordViolation(results, { ...defaultScope, check: `axe:${rule.id}`, element: axeElement(node.target) }, rule.help);
    }
  }
  for (const rule of axe.incomplete) {
    for (const node of rule.nodes) {
      recordUnknown(results, counts, { ...defaultScope, check: `axe:${rule.id}`, element: axeElement(node.target) }, rule.help);
    }
  }
  printTally('AXE', defaultScope, counts);
}

async function inState(page, control, state) {
  await page.mouse.move(-1, -1);
  await page.evaluate(() => document.activeElement?.blur?.());
  try {
    if (state === 'hover') await control.hover({ timeout: 1000 });
    if (state === 'focus') await control.focus();
  } catch (error) {
    if (page.isClosed()) throw error;
    return false;
  }
  return control.evaluate((el, expected) => {
    if (!el.isConnected) return false;
    if (expected === 'hover') return el.matches(':hover');
    if (expected === 'focus') return el.matches(':focus-visible') && !el.matches(':hover');
    return !el.matches(':hover, :focus');
  }, state);
}

// Chạy trong trang: đưa transition/animation hữu hạn về trạng thái cuối trước khi đọc màu (đo giữa chừng chuyển tiếp là
// xanh giả). Hoạt ảnh vô hạn chạm tới điều khiển (chính nó, tổ tiên hoặc con) thì màu không ổn định: báo để đánh UNMEASURED.
const settle = (el) => {
  let infinite = false;
  for (const animation of el.ownerDocument.getAnimations()) {
    const target = animation.effect?.target;
    if (animation.effect?.getComputedTiming().endTime === Infinity) {
      infinite ||= Boolean(target && (target === el || target.contains(el) || el.contains(target)));
      continue;
    }
    try {
      animation.finish();
    } catch {
      // hoạt ảnh không kết thúc được: giữ nguyên trạng thái hiện tại
    }
  }
  return infinite;
};

// Chạy trong trang: reflow theo chiều ngang, tên theo `path`. Chữ vắt qua mép hộp cắt là `cut`.
// Cuộn lồng, nội dung giả có nét vẽ, chữ nằm ngoài hộp và media bị cắt cần kiểm thủ công.
// Giới hạn 20 chẩn đoán ưu tiên các vi phạm đã đo, kể cả khi xuất hiện sau các vùng chưa đo được.
// Duyệt cả shadow root MỞ (đệ quy); shadow `closed` không đọc được từ trang nên phía gọi đếm và báo not_measured.
// Bỏ qua điều khiển form, phần tử ẩn thị giác (`clip`, `clip-path`, hộp ≤ 1 px, sr-only) và chữ dùng ellipsis.
// Trả `{ found, shadowMeasured }`: số phần tử trong shadow root mở đã được xét.
const findReflow = (path, limit) => {
  const cuts = [];
  const unknown = [];
  let shadowMeasured = 0;
  const MEDIA = ['img', 'video', 'canvas', 'svg'];
  const parentOf = (n) => n.assignedSlot ?? n.parentElement ?? n.getRootNode().host ?? null;
  const shown = (n, visibilityProperty) => getComputedStyle(n).display === 'contents' && parentOf(n)
    ? shown(parentOf(n), visibilityProperty) : n.checkVisibility({ opacityProperty: true, visibilityProperty });
  const visible = (n) => shown(n, true);
  const name = (el) => {
    const root = el.getRootNode();
    if (root instanceof ShadowRoot) {
      const id = el.id ? '#' + CSS.escape(el.id) : '';
      const inner = id && root.querySelectorAll(id).length === 1 ? CSS.escape(el.localName) + id : path(el, 'local');
      return `${name(root.host)} >>> ${inner}`;
    }
    return path(el) ?? el.localName;
  };
  const addUnknown = (el, kind) => {
    unknown.push({ element: name(el), kind });
  };
  const isViewportScroller = (el, style) => {
    if (el === document.documentElement || el === document.scrollingElement) return true;
    if (el !== document.body) return false;
    const root = getComputedStyle(document.documentElement);
    // CSS chuyển overflow từ body lên viewport khi gốc để overflow visible và không có containment.
    const contained = (s) => s.contain !== 'none' || s.contentVisibility !== 'visible' ||
      !['normal', 'scroll-state'].includes(s.containerType);
    return root.overflowX === 'visible' && root.overflowY === 'visible' && !contained(root) && !contained(style);
  };
  // Chromium tuần tự hoá màu đã tính thành rgb(a) hoặc hàm màu CSS có alpha sau dấu slash.
  const paints = (color) => !/^(?:transparent|rgba\([^)]*,\s*0(?:\.0+)?\)|[\w-]+\([^)]*\/\s*0(?:\.0+)?%?\))$/.test(color);
  const colorFunctions = /[\w-]+\([^()]*\)/g;
  const backgroundImageMayPaint = (value) => {
    // Bỏ các lớp none và gradient mà mọi điểm dừng đều có alpha bằng 0. Các ảnh khác cần người xem.
    const layers = value.match(/(?:none|(?:repeating-)?(?:linear|radial|conic)-gradient\((?:[^()]|\([^()]*\))*\))(?=,|$)/g) ?? [];
    if (layers.join(', ') !== value) return true;
    return layers.some((layer) => {
      if (layer === 'none') return false;
      const colors = (layer.match(colorFunctions) ?? []).filter((token) => CSS.supports('color', token));
      return colors.length === 0 || colors.some(paints);
    });
  };
  const stroke = (width, style, color) => parseFloat(width) > 0 && !['none', 'hidden'].includes(style) && paints(color);
  // `pseudo-text`: chữ sinh bởi `content` khác rỗng không có trong Range của DOM nên không đo được vết cắt (AUD-A11Y-013).
  // `pseudo`: nội dung giả rỗng (hay chỉ khoảng trắng) có nét vẽ. Cả hai báo UNMEASURED; chữ DOM bị cắt (`cut`) vẫn được ưu tiên.
  const pseudoKind = (el) => {
    for (const pseudo of ['::before', '::after']) {
      const style = getComputedStyle(el, pseudo);
      if (['none', 'normal'].includes(style.content) || style.display === 'none' ||
          style.visibility !== 'visible' || Number(style.opacity) === 0) continue;
      // Pseudo có thể đặt visibility:visible khi chủ của nó dùng visibility:hidden.
      if (!shown(el, false)) return null;
      // Chuỗi chỉ có khoảng trắng (clearfix `content: " "`) không có chữ để cắt: xét như rỗng, chỉ còn nét vẽ.
      if (!/^(["'])\s*\1$/.test(style.content)) return 'pseudo-text';
      // Khoảng trắng vẫn vẽ nét gạch chân/gạch ngang (`white-space: pre`, NBSP), kể cả khi pseudo là `display: contents`.
      if (style.content.length > 2 && style.textDecorationLine !== 'none') return 'pseudo';
      if (style.display === 'contents') continue;
      const shadowColors = style.boxShadow.match(colorFunctions) ?? [];
      if (paints(style.backgroundColor) || backgroundImageMayPaint(style.backgroundImage) || shadowColors.some(paints) ||
          stroke(style.outlineWidth, style.outlineStyle, style.outlineColor) ||
          ['Top', 'Right', 'Bottom', 'Left'].some((side) => stroke(
            style[`border${side}Width`], style[`border${side}Style`], style[`border${side}Color`],
          ))) return 'pseudo';
    }
    return null;
  };
  function* elements(root, inShadow) {
    for (const el of root.querySelectorAll('*')) {
      if (inShadow) shadowMeasured++;
      yield el;
      if (el.shadowRoot) yield* elements(el.shadowRoot, true);
    }
  }
  // Duyệt nút chữ, media và phần tử có thể sinh pseudo qua shadow root mở của từng host.
  function* contents(node) {
    const assigned = node instanceof HTMLSlotElement ? node.assignedNodes() : [];
    const children = assigned.length ? assigned : (node.shadowRoot ?? node).childNodes;
    for (const child of children) {
      if (child.nodeType === Node.TEXT_NODE) yield child;
      else if (child.nodeType === Node.ELEMENT_NODE) {
        yield child;
        yield* contents(child);
      }
    }
  }
  const clippingEdges = (el, s) => {
    const box = el.getBoundingClientRect();
    // clientLeft gồm viền trái và scrollbar bên trái (RTL); clientWidth là chiều rộng mép cắt.
    // Quy đổi về toạ độ viewport như Range, kể cả scale/zoom trên phần tử hoặc tổ tiên.
    let axisAligned = el.offsetWidth > 0;
    for (let ancestor = el; ancestor && axisAligned; ancestor = parentOf(ancestor)) {
      const style = getComputedStyle(ancestor);
      // Biến đổi riêng rotate/scale và perspective không được phản ánh trong `transform`.
      if (style.rotate !== 'none' || style.scale !== 'none' || style.perspective !== 'none') {
        axisAligned = false;
        break;
      }
      const transform = style.transform;
      if (transform === 'none') continue;
      const matrix = new DOMMatrixReadOnly(transform);
      axisAligned = matrix.is2D && matrix.a > 0 && matrix.d > 0 && matrix.b === 0 && matrix.c === 0;
    }
    if (!axisAligned) return null;
    const scaleX = box.width / el.offsetWidth;
    const clientLeft = box.left + el.clientLeft * scaleX;
    const clientRight = clientLeft + el.clientWidth * scaleX;
    let left = clientLeft;
    let right = clientRight;
    if (s.overflowX === 'clip') {
      // Computed value là độ dài px, có thể kèm geometry-box; mặc định là padding-box.
      const parts = s.overflowClipMargin?.trim().split(/\s+/) ?? [];
      const lengths = parts.filter((part) => /^(?:\d+(?:\.\d+)?|\.\d+)px$/.test(part));
      const boxes = parts.filter((part) => ['padding-box', 'border-box', 'content-box'].includes(part));
      if (lengths.length > 1 || boxes.length > 1 || lengths.length + boxes.length !== parts.length || (!lengths.length && !boxes.length)) {
        return null;
      }
      if (boxes[0] === 'border-box') {
        left = box.left;
        right = box.right;
      } else if (boxes[0] === 'content-box') {
        const paddingLeft = Number.parseFloat(s.paddingLeft);
        const paddingRight = Number.parseFloat(s.paddingRight);
        if (!Number.isFinite(paddingLeft) || !Number.isFinite(paddingRight)) return null;
        left += paddingLeft * scaleX;
        right -= paddingRight * scaleX;
      }
      const margin = (lengths.length ? Number.parseFloat(lengths[0]) : 0) * scaleX;
      left -= margin;
      right += margin;
    }
    return { left, right, clipsInsideClient: left > clientLeft + 1 || right < clientRight - 1 };
  };
  for (const el of elements(document, false)) {
    const s = getComputedStyle(el);
    const scrollable = ['auto', 'scroll'].includes(s.overflowX);
    const clips = ['hidden', 'clip'].includes(s.overflowX);
    if (!scrollable && !clips) continue;
    if (['INPUT', 'SELECT', 'TEXTAREA'].includes(el.tagName) || el.clientWidth <= 1) continue;
    const overflow = el.scrollWidth - el.clientWidth;
    const contentClip = s.overflowX === 'clip' && s.overflowClipMargin?.includes('content-box');
    if (scrollable ? overflow <= 0 : overflow <= 1 && !contentClip) continue;
    if (s.clip !== 'auto' || s.clipPath !== 'none' || !shown(el, false)) continue;
    if (scrollable) {
      if (visible(el) && !isViewportScroller(el, s)) addUnknown(el, 'scroll');
      continue;
    }
    const readTextAndMedia = s.textOverflow !== 'ellipsis' && visible(el);
    const edges = clippingEdges(el, s);
    if (!edges && readTextAndMedia) {
      addUnknown(el, 'hidden');
      continue;
    }
    // Mép cắt content-box có thể nằm trong padding box mà scrollWidth đo.
    const lookForPseudo = overflow > 1 || edges?.clipsInsideClient;
    let kind = lookForPseudo ? pseudoKind(el) : null;
    let seen = 0;
    for (const node of contents(el)) {
      if (kind === 'cut' || (kind && !readTextAndMedia)) break;
      const isElement = node.nodeType === Node.ELEMENT_NODE;
      if (isElement && !kind && lookForPseudo) kind = pseudoKind(node);
      if (!readTextAndMedia) continue;
      const isMedia = isElement && MEDIA.includes(node.localName);
      if (isElement && !isMedia) continue;
      if (!isMedia && !node.textContent.trim()) continue;
      if (++seen > 500) { // quét chưa hết: không im lặng cho qua
        kind ??= 'hidden';
        break;
      }
      if (!visible(isMedia ? node : parentOf(node))) continue;
      const rects = [];
      if (isMedia) rects.push(node.getBoundingClientRect());
      else {
        const range = document.createRange();
        range.selectNodeContents(node);
        rects.push(...range.getClientRects());
      }
      const { left, right } = edges;
      for (const rect of rects) {
        // Cả mép phải lẫn mép trái (chữ RTL tràn sang trái): vắt qua mép là `cut`, nằm hẳn ngoài là `hidden`.
        if (rect.width <= 0 || (rect.right <= right + 1 && rect.left >= left - 1)) continue;
        const straddles = rect.left < right - 1 && rect.right > left + 1;
        kind = straddles && !isMedia ? 'cut' : (kind ?? 'hidden');
      }
    }
    if (kind === 'cut') {
      cuts.push({ element: name(el), kind });
      if (cuts.length === limit) break;
    } else if (kind) addUnknown(el, kind);
  }
  return { found: [...cuts, ...unknown], shadowMeasured };
};

// Đếm host có shadow root `closed` (trang không đọc được; CDP thấy). Trả null nếu CDP không dùng được.
async function countClosedShadows(page) {
  let session;
  try {
    session = await page.context().newCDPSession(page);
    const { root } = await session.send('DOM.getDocument', { depth: -1, pierce: true });
    let closed = 0;
    const walk = (node) => {
      for (const shadow of node.shadowRoots ?? []) {
        if (shadow.shadowRootType === 'closed') closed++;
        walk(shadow);
      }
      for (const child of [...(node.children ?? []), ...(node.contentDocument ? [node.contentDocument] : [])]) walk(child);
    };
    walk(root);
    return closed;
  } catch {
    return null;
  } finally {
    await session?.detach().catch(() => {});
  }
}

async function auditContrast(page, scope, results, limit) {
  const counts = new Map(STATES.map((state) => [state, tally()]));
  // Mỗi khung (iframe, kể cả lồng nhau) có cây DOM riêng: bộ chọn của trang không đi vào khung nên duyệt từng khung.
  const controls = [];
  for (const [index, frame] of page.frames().entries()) {
    for (const handle of await frame.locator(INTERACTIVE).elementHandles()) controls.push({ handle, frame: index });
  }
  let visible = 0;
  for (const { handle: control, frame } of controls) {
    // Điều khiển vô hiệu (kể cả kế thừa từ fieldset disabled) không nhận focus nên không thuộc phạm vi đo.
    if (!await control.isVisible() || await control.evaluate((el) => el.matches(':disabled'))) continue;
    const path = await control.evaluate(elementPath);
    const element = path === null || !frame ? path : `frame[${frame}] ${path}`; // null (shadow root) giữ nguyên: không khai ngoại lệ được
    visible++;
    for (const state of STATES) {
      const row = counts.get(state);
      const check = { ...scope, state, check: 'contrast', element };
      if (visible > limit) {
        recordUnknown(results, row, check, 'vượt --limit');
        continue;
      }
      if (!await inState(page, control, state)) {
        recordUnknown(results, row, check, 'không kích hoạt được trạng thái');
        continue;
      }
      if (await control.evaluate(settle)) {
        recordUnknown(results, row, check, 'hoạt ảnh vô hạn đang chạy trên điều khiển');
        continue;
      }
      const reading = await control.evaluate(measure, frame > 0);
      // Vi phạm đã đo luôn được báo, kể cả khi một phần khác của điều khiển không đo được (không để UNMEASURED che vi phạm).
      if (reading.ratio !== undefined) {
        row.measured++;
        if (reading.ratio < reading.need) {
          const ratio = (Math.floor(reading.ratio * 100) / 100).toFixed(2);
          recordViolation(results, check, `${JSON.stringify(reading.label)} ${ratio}:1 < ${reading.need}:1`);
        }
      }
      if (reading.unmeasured) recordUnknown(results, row, check, reading.unmeasured);
    }
  }
  for (const [state, row] of counts) printTally('CONTRAST', { ...scope, state }, row);
}

// Chạy trong trang trống riêng (không CSP của trang đích): giải mã PNG thành RGBA đã thu nhỏ, trả về base64.
async function decodePng({ png, maxSide }) {
  const bitmap = await createImageBitmap(await (await fetch(`data:image/png;base64,${png}`)).blob());
  const scale = Math.min(1, maxSide / Math.max(bitmap.width, bitmap.height));
  const width = Math.max(1, Math.round(bitmap.width * scale));
  const height = Math.max(1, Math.round(bitmap.height * scale));
  const canvas = Object.assign(document.createElement('canvas'), { width, height });
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(bitmap, 0, 0, width, height);
  const { data } = ctx.getImageData(0, 0, width, height);
  let binary = '';
  for (let i = 0; i < data.length; i += 0x8000) binary += String.fromCharCode(...data.subarray(i, i + 0x8000));
  return { width, height, rgba: btoa(binary) };
}

async function decodeFrame(decoder, png, maxSide) {
  const { width, height, rgba } = await decoder.evaluate(decodePng, { png, maxSide });
  return { width, height, data: new Uint8Array(Buffer.from(rgba, 'base64')) };
}

async function loadMetrics(flag) {
  try {
    return await import('./frame-metrics.mjs');
  } catch {
    throw new Error(`${flag} cần frame-metrics.mjs cạnh verify-render.mjs`);
  }
}

// Giữ query và fragment trong khóa, không đưa giá trị thô lên tên tệp.
function referenceKey(target) {
  const url = new URL(target);
  const identity = url.protocol === 'file:'
    ? ['file', relative(process.cwd(), fileURLToPath(url)).split(sep), url.search, url.hash]
    : ['web', url.href];
  return createHash('sha256').update(JSON.stringify(identity)).digest('hex');
}

function referenceFile(settings, scope) {
  return join(settings.reference, `${referenceKey(scope.target)}__${scope.width}__${scope.theme}.png`);
}

// UX-VISUAL-008: so ảnh trang với ảnh tham chiếu đã duyệt (`--reference`). Chưa có ảnh tham chiếu là UNMEASURED, không tự
// tạo rồi báo đạt; ảnh mới chỉ được ghi khi có `--update-reference` và người duyệt diff của ảnh trong PR.
async function auditReference(page, settings, scope, results) {
  const metrics = await loadMetrics('--reference');
  const counts = tally();
  const where = { ...scope, state: 'default', check: 'reference', element: 'page' };
  const file = referenceFile(settings, scope);
  const png = await page.screenshot({ type: 'png', fullPage: true, animations: 'disabled', caret: 'hide' });
  if (settings.updateReference) {
    await mkdir(settings.reference, { recursive: true });
    await writeFile(file, png);
    console.log(`REFERENCE ${scopeText({ ...scope, state: 'default' })} updated`);
    return;
  }
  const stored = await readFile(file).catch(() => null);
  if (stored === null) {
    recordUnknown(results, counts, where, 'chưa có ảnh tham chiếu (chạy --update-reference rồi duyệt ảnh trong PR)');
  } else {
    const decoder = await page.context().newPage();
    try {
      await decoder.goto('about:blank');
      const [now, before] = [await decodeFrame(decoder, png.toString('base64'), 100000),
        await decodeFrame(decoder, stored.toString('base64'), 100000)];
      counts.measured++;
      if (now.width !== before.width || now.height !== before.height) {
        recordViolation(results, where, `SIZE: ảnh ${now.width}x${now.height} khác ảnh tham chiếu ${before.width}x${before.height}`);
      } else {
        const ratio = metrics.diffRatio(now, before);
        if (ratio > settings.maxDiff) {
          recordViolation(results, where, `DIFF: ${(ratio * 100).toFixed(3)} % điểm ảnh lệch ảnh tham chiếu (ngưỡng ${settings.maxDiff * 100} %)`);
        }
      }
    } finally {
      await decoder.close();
    }
  }
  printTally('REFERENCE', { ...scope, state: 'default' }, counts);
}

// UX-VISUAL-008: đo tất định canvas/video nhìn thấy (frame-metrics.mjs). Chụp vài khung của từng phần tử, không dùng điểm
// do agent chấm. `data-xt-motion` trên phần tử: cảnh phải chuyển động (khung đứng yên là FROZEN). Chỉ chạy khi có `--frames`.
function sampleBitmap(source, maxSide) {
  const sourceWidth = source.videoWidth ?? source.width;
  const sourceHeight = source.videoHeight ?? source.height;
  if (!sourceWidth || !sourceHeight) return null;
  const scale = Math.min(1, maxSide / Math.max(sourceWidth, sourceHeight));
  const width = Math.max(1, Math.round(sourceWidth * scale));
  const height = Math.max(1, Math.round(sourceHeight * scale));
  const copy = Object.assign(document.createElement('canvas'), { width, height });
  const ctx = copy.getContext('2d');
  if (!ctx) return null;
  try {
    ctx.drawImage(source, 0, 0, width, height);
    return { width, height, data: Array.from(ctx.getImageData(0, 0, width, height).data) };
  } catch (error) {
    if (error.name === 'SecurityError' || error.name === 'InvalidStateError') return null;
    throw error;
  }
}

// Sau khi cuộn, cho trình duyệt vẽ và video tải theo vị trí có cơ hội cung cấp khung đầu tiên.
function waitForVideoFrame(video, budget) {
  return new Promise((resolve) => {
    let animation;
    let paints = 0;
    function finish(ready) {
      clearTimeout(deadline);
      cancelAnimationFrame(animation);
      resolve(ready);
    }
    function check() {
      paints++;
      if (paints >= 2 && video.readyState >= 2) finish(true);
      else animation = requestAnimationFrame(check);
    }
    const deadline = setTimeout(() => finish(false), budget);
    animation = requestAnimationFrame(check);
  });
}

async function framePath(frame, main) {
  const parts = [];
  for (let current = frame; current !== main; current = current.parentFrame()) {
    if (!current) return null;
    let owner;
    try {
      owner = await current.frameElement();
      const path = await owner.evaluate(elementPath, 'composed');
      if (path === null) return null;
      parts.push(`frame[${path}]`);
    } catch {
      return null; // Khung đã rời cây hoặc Chromium không còn đọc được phần tử chủ.
    } finally {
      await owner?.dispose().catch(() => {});
    }
  }
  return parts.reverse().join(' ');
}

async function auditFrames(page, scope, results, limit) {
  const metrics = await loadMetrics('--frames');
  const counts = tally();
  const check = { ...scope, state: 'default', check: 'frames' };
  let seen = 0;
  for (const frame of page.frames()) {
    const prefix = await framePath(frame, page.mainFrame());
    for (const media of await frame.locator('canvas, video').elementHandles()) {
      if (!await media.isVisible()) continue;
      const path = await media.evaluate(elementPath, 'composed');
      const element = prefix === null || path === null ? null : prefix ? `${prefix} ${path}` : path;
      const where = { ...check, element };
      seen++;
      if (seen > limit) {
        recordUnknown(results, counts, where, 'vượt --limit');
        continue;
      }
      if (await media.evaluate((el) => el.tagName === 'VIDEO')) {
        try {
          await media.scrollIntoViewIfNeeded();
        } catch {
          recordUnknown(results, counts, where, 'không cuộn được tới video');
          continue;
        }
        if (!await media.evaluate(waitForVideoFrame, FRAME_COUNT * FRAME_GAP_MS)) {
          recordUnknown(results, counts, where, 'video chưa có khung hình để chụp');
          continue;
        }
      }
      const expectMotion = await media.evaluate((el) => el.hasAttribute('data-xt-motion'));
      const frames = [];
      for (let i = 0; i < FRAME_COUNT; i++) {
        if (i) await page.waitForTimeout(FRAME_GAP_MS);
        const sample = await media.evaluate(sampleBitmap, FRAME_MAX_SIDE);
        if (!sample) break;
        frames.push({ ...sample, data: Uint8Array.from(sample.data) });
      }
      if (frames.length !== FRAME_COUNT) {
        recordUnknown(results, counts, where, 'không đọc được điểm ảnh nội tại của canvas hoặc video');
        continue;
      }
      const verdict = metrics.evaluateFrames({ frames, expectMotion });
      counts.measured++;
      for (const item of verdict.findings) recordViolation(results, where, `${item.code}: ${item.detail}`);
      for (const item of verdict.unmeasured) recordUnknown(results, counts, where, `${item.code}: ${item.detail}`);
    }
  }
  printTally('FRAMES', { ...scope, state: 'default' }, counts);
}

async function auditPage(browser, AxeBuilder, settings, scope, results) {
  const context = await browser.newContext({
    viewport: { width: scope.width, height: HEIGHT },
    colorScheme: scope.theme,
  });
  try {
    const page = await context.newPage();
    const response = await page.goto(scope.target);
    // Trang lỗi HTTP không được báo đạt: file: trả null, còn http(s) phải là 2xx sau chuyển hướng.
    if (response && !response.ok()) throw new Error(`HTTP ${response.status()} tại ${reportTarget(scope.target)}`);
    await auditAxe(page, AxeBuilder, settings.tags, scope, results);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    if (overflow > 0) {
      recordViolation(results, { ...scope, state: 'default', check: 'reflow', element: 'html' }, `tràn ngang +${overflow}px`);
    }
    // Reflow (WCAG 1.4.10) ở khổ hẹp: cuộn lồng và vùng cắt không hiện trong số đo tràn ngang của gốc.
    if (scope.width <= REFLOW_WIDTH) {
      const { found, shadowMeasured } = await page.evaluate(`(${findReflow})(${elementPath}, ${REFLOW_REPORT_LIMIT})`);
      const details = {
        scroll: 'vùng cuộn ngang trong trang, cần người xem',
        pseudo: 'nội dung giả rỗng có nét vẽ trong vùng có thể bị cắt, cần người xem',
        'pseudo-text': 'chữ sinh bởi ::before/::after (content) trong vùng có thể bị cắt, không đo được, cần người xem',
        hidden: 'chữ nằm ngoài khung cắt hoặc chưa quét hết (carousel, nội dung ẩn có chủ ý, hơn 500 nút chữ; ảnh/video thò ra khỏi khung cắt), cần người xem',
      };
      for (const [index, { element, kind }] of found.entries()) {
        const clipped = { ...scope, state: 'default', check: 'reflow', element };
        if (kind === 'cut') recordViolation(results, clipped, 'chữ bị cắt ngang bởi overflow:hidden');
        else recordUnknown(results, tally(), clipped, details[kind], index < REFLOW_REPORT_LIMIT);
      }
      if (found.length > REFLOW_REPORT_LIMIT) {
        console.log(`REFLOW_LIMIT ${scopeText({ ...scope, state: 'default' })} omitted_detail=${found.length - REFLOW_REPORT_LIMIT}`);
      }
      // Shadow root đóng không đo được: không coi là đạt (not_measured); người xem hoặc khai ngoại lệ `shadow[closed]`.
      const closed = await countClosedShadows(page);
      console.log(`REFLOW ${scopeText({ ...scope, state: 'default' })} shadow_measured=${shadowMeasured} shadow_closed_not_measured=${closed ?? 'unknown'}`);
      if (closed === null || closed > 0) {
        const detail = closed === null ? 'not_measured: không đếm được host shadow đóng (CDP)' : `not_measured: ${closed} host có shadow root đóng, chữ bị cắt bên trong không đo được`;
        recordUnknown(results, tally(), { ...scope, state: 'default', check: 'reflow', element: 'shadow[closed]' }, detail);
      }
    }
    // So ảnh tham chiếu trước khi phép đo video và tương phản có thể cuộn trang.
    if (settings.reference) await auditReference(page, settings, scope, results);
    if (settings.frames) await auditFrames(page, scope, results, settings.limit);
    await auditContrast(page, scope, results, settings.limit);
  } finally {
    await context.close();
  }
}

async function run(settings, results) {
  if (settings.reference && new Set(settings.targets.map(referenceKey)).size !== settings.targets.length) {
    throw new Error('Hai trang trùng khóa ảnh tham chiếu');
  }
  // Nạp sau khi kiểm cấu hình để lỗi thiếu phụ thuộc luôn báo UNMEASURED.
  const [{ chromium }, { default: AxeBuilder }] = await Promise.all([
    import('playwright'), import('@axe-core/playwright'),
  ]);
  const browser = await chromium.launch({ executablePath: process.env.XT_CHROMIUM || undefined });
  try {
    for (const target of settings.targets) {
      for (const theme of settings.themes) {
        for (const width of settings.widths) await auditPage(browser, AxeBuilder, settings, { target, width, theme }, results);
      }
    }
  } finally {
    await browser.close();
  }
}

function conclusion(settings, results) {
  for (const item of results.exceptions.values()) {
    const state = item.expired ? 'EXPIRED' : !item.applied ? 'UNUSED' : '';
    if (state) console.log(`EXCEPTION ${state} ${scopeText(item)} expires=${item.expires}`);
  }
  const outstanding = results.unmeasured - results.exempted;
  console.log(`Kết quả: ${results.violations} vi phạm, ${results.unmeasured} UNMEASURED (${results.exempted} có ngoại lệ, ${outstanding} chưa miễn).`);
  if (results.violations || (settings.strict && outstanding > 0)) return 1;
  if (results.unmeasured === 0) console.log(`✓ ${settings.targets.length} trang đạt (axe, reflow, tương phản theo trạng thái).`);
  return 0;
}

async function main() {
  let settings, exceptions;
  try {
    settings = options(process.argv.slice(2));
    exceptions = await readExceptions(settings.exceptionsFile, new Date().toISOString().slice(0, 10));
  } catch (error) {
    console.error(`Cấu hình không hợp lệ: ${redactUrls(error.message)}`);
    return 2;
  }
  const results = { exceptions, violations: 0, unmeasured: 0, exempted: 0 };
  try {
    await run(settings, results);
  } catch (error) {
    console.error(`UNMEASURED — không chạy hết cổng: ${redactUrls(error.message)}`);
    return 2;
  }
  return conclusion(settings, results);
}

process.exitCode = await main();
