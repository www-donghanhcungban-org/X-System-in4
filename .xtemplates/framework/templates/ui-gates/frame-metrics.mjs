// frame-metrics.mjs — phép đo TẤT ĐỊNH cho canvas, video và cảnh 3D (UX-VISUAL-008, T-5781).
// Không phụ thuộc trình duyệt, đồng hồ hay ngẫu nhiên: nhận khung điểm ảnh RGBA đã chụp rồi trả số đo và kết luận.
// Không có điểm thị giác do người hay agent chấm; mọi ngưỡng là số có đơn vị và chạy lại ra cùng kết quả.
//
// Khung: { width, height, data } với data là Uint8Array hoặc Uint8ClampedArray dài width*height*4 (RGBA).
import { createHash } from 'node:crypto';

export const DEFAULTS = Object.freeze({
  blankMaxRatio: 0.995, // tỉ lệ điểm ảnh cùng một màu (sau lượng tử hoá) tối đa trước khi coi là canvas trống
  minTemporalVariance: 0.5, // phương sai độ sáng theo thời gian tối thiểu khi cảnh đáng lẽ chuyển động
  maxRenderDiffRatio: 0.001, // tỉ lệ điểm ảnh lệch tối đa giữa hai lần dựng cùng đầu vào
  pixelTolerance: 8, // độ lệch kênh (0–255) coi là cùng màu khi so hai khung
  minOverlapRatio: 0.05 // phần giao tối thiểu, tính theo hộp nhỏ hơn, để coi hai hộp chữ chồng nhau
});

/** Kiểm khung hợp lệ; ném TypeError để lỗi đầu vào không thành "xanh giả". */
export function assertFrame(frame, name = 'frame') {
  if (!frame || !Number.isInteger(frame.width) || !Number.isInteger(frame.height) || frame.width < 1 || frame.height < 1) {
    throw new TypeError(`${name}: thiếu width/height nguyên dương`);
  }
  if (!(frame.data instanceof Uint8Array || frame.data instanceof Uint8ClampedArray)
      || frame.data.length !== frame.width * frame.height * 4) {
    throw new TypeError(`${name}: data phải dài width*height*4 (RGBA)`);
  }
}

function assertSameSize(a, b) {
  assertFrame(a, 'a');
  assertFrame(b, 'b');
  if (a.width !== b.width || a.height !== b.height) {
    throw new TypeError(`hai khung khác kích thước: ${a.width}x${a.height} và ${b.width}x${b.height}`);
  }
}

/** Độ sáng của màu đã nhân alpha. Độ đục được đo riêng để nhận ra nét đen trên nền trong suốt. */
function luma(data, i) {
  return (0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2]) * (data[i + 3] / 255);
}

/** Tỉ lệ điểm ảnh thuộc màu chiếm nhiều nhất (lượng tử 5 bit mỗi kênh). 1 = một màu duy nhất (canvas đen/trắng/trống). */
export function uniformRatio(frame) {
  assertFrame(frame);
  const buckets = new Map();
  let best = 0;
  const { data } = frame;
  const count = frame.width * frame.height;
  for (let p = 0; p < count; p += 1) {
    const i = p * 4;
    const alpha = data[i + 3] / 255;
    const key = ((data[i + 3] >> 3) << 15) | (((data[i] * alpha) >> 3) << 10)
      | (((data[i + 1] * alpha) >> 3) << 5) | ((data[i + 2] * alpha) >> 3);
    const n = (buckets.get(key) || 0) + 1;
    buckets.set(key, n);
    if (n > best) best = n;
  }
  return best / count;
}

/** Độ lệch tuyệt đối trung bình theo kênh RGB giữa hai khung, 0–255. */
export function meanAbsDelta(a, b) {
  assertSameSize(a, b);
  let sum = 0;
  const count = a.width * a.height;
  for (let p = 0; p < count; p += 1) {
    const i = p * 4;
    sum += Math.abs(a.data[i] - b.data[i]) + Math.abs(a.data[i + 1] - b.data[i + 1]) + Math.abs(a.data[i + 2] - b.data[i + 2]);
  }
  return sum / (count * 3);
}

function checkRange(value, upper, name) {
  if (!Number.isFinite(value) || value < 0 || value > upper) throw new RangeError(name);
}

/** Tỉ lệ điểm ảnh có ít nhất một kênh lệch quá `tolerance`. */
export function diffRatio(a, b, tolerance = DEFAULTS.pixelTolerance) {
  checkRange(tolerance, 255, 'pixelTolerance');
  assertSameSize(a, b);
  let differing = 0;
  const count = a.width * a.height;
  for (let p = 0; p < count; p += 1) {
    const i = p * 4;
    if (
      Math.abs(a.data[i] - b.data[i]) > tolerance ||
      Math.abs(a.data[i + 1] - b.data[i + 1]) > tolerance ||
      Math.abs(a.data[i + 2] - b.data[i + 2]) > tolerance
    ) {
      differing += 1;
    }
  }
  return differing / count;
}

/** Lấy phương sai lớn hơn giữa độ sáng và alpha tại từng điểm rồi lấy trung bình toàn khung. */
export function temporalVariance(frames) {
  if (!Array.isArray(frames) || frames.length < 2) throw new TypeError('cần ít nhất 2 khung');
  frames.forEach((f, k) => assertFrame(f, `frames[${k}]`));
  frames.slice(1).forEach((f) => assertSameSize(frames[0], f));
  const count = frames[0].width * frames[0].height;
  let total = 0;
  for (let p = 0; p < count; p += 1) {
    const i = p * 4;
    let mean = 0;
    let meanAlpha = 0;
    for (const f of frames) {
      mean += luma(f.data, i);
      meanAlpha += f.data[i + 3];
    }
    mean /= frames.length;
    meanAlpha /= frames.length;
    let variance = 0;
    let alphaVariance = 0;
    for (const f of frames) {
      variance += (luma(f.data, i) - mean) ** 2;
      alphaVariance += (f.data[i + 3] - meanAlpha) ** 2;
    }
    total += Math.max(variance, alphaVariance) / frames.length;
  }
  return total / count;
}

/** Băm sha256 của kích thước và điểm ảnh: hai lần dựng cùng đầu vào phải cho cùng băm khi cảnh tất định. */
export function sceneHash(frame) {
  assertFrame(frame);
  const hash = createHash('sha256');
  hash.update(`${frame.width}x${frame.height}:`);
  hash.update(frame.data);
  return hash.digest('hex');
}

/** Các cặp hộp chữ chồng nhau. Hộp: { id, x, y, width, height }. Chồng = phần giao / diện tích hộp nhỏ hơn ≥ ngưỡng. */
export function textBoxOverlaps(boxes, minOverlapRatio = DEFAULTS.minOverlapRatio) {
  checkRange(minOverlapRatio, 1, 'minOverlapRatio');
  const pairs = [];
  for (let a = 0; a < boxes.length; a += 1) {
    for (let b = a + 1; b < boxes.length; b += 1) {
      const A = boxes[a];
      const B = boxes[b];
      const w = Math.min(A.x + A.width, B.x + B.width) - Math.max(A.x, B.x);
      const h = Math.min(A.y + A.height, B.y + B.height) - Math.max(A.y, B.y);
      if (w <= 0 || h <= 0) continue;
      const smaller = Math.min(A.width * A.height, B.width * B.height);
      if (smaller > 0 && (w * h) / smaller >= minOverlapRatio) pairs.push([A.id, B.id]);
    }
  }
  return pairs;
}

/**
 * Chạy các phép đo được yêu cầu và trả `{ status, findings, unmeasured, metrics }`.
 * Đầu vào: frames (≥ 1 khung), expectMotion, renderA/renderB (hai lần dựng cùng đầu vào), boxes (hộp chữ),
 * thresholds (ghi đè DEFAULTS).
 * status: FAIL nếu có phát hiện; UNMEASURED nếu không có phát hiện nhưng có phép đo được yêu cầu mà thiếu đầu vào
 * (hoặc không đo gì); PASS khi mọi phép đo được yêu cầu đã chạy và đều đạt. Không có "xanh vì không đo".
 */
export function evaluateFrames(input) {
  const t = { ...DEFAULTS, ...(input.thresholds || {}) };
  checkRange(t.blankMaxRatio, 1, 'blankMaxRatio');
  checkRange(t.minTemporalVariance, Infinity, 'minTemporalVariance');
  checkRange(t.maxRenderDiffRatio, 1, 'maxRenderDiffRatio');
  checkRange(t.pixelTolerance, 255, 'pixelTolerance');
  checkRange(t.minOverlapRatio, 1, 'minOverlapRatio');
  const findings = [];
  const unmeasured = [];
  const metrics = {};
  let ran = 0;
  const frames = input.frames || [];

  if (frames.length >= 1) {
    ran += 1;
    metrics.uniformRatio = Math.max(...frames.map((f) => uniformRatio(f)));
    if (metrics.uniformRatio > t.blankMaxRatio) {
      findings.push({ code: 'BLANK', detail: `một màu chiếm ${(metrics.uniformRatio * 100).toFixed(2)} % điểm ảnh (ngưỡng ${t.blankMaxRatio * 100} %)` });
    }
  }
  if (input.expectMotion) {
    if (frames.length >= 2) {
      ran += 1;
      metrics.temporalVariance = temporalVariance(frames);
      if (metrics.temporalVariance < t.minTemporalVariance) {
        findings.push({ code: 'FROZEN', detail: `phương sai theo thời gian ${metrics.temporalVariance.toFixed(3)} < ${t.minTemporalVariance}` });
      }
    } else {
      unmeasured.push({ code: 'MOTION', detail: 'cần ít nhất 2 khung để đo chuyển động' });
    }
  }
  if (input.expectDeterministic || input.renderA || input.renderB) {
    if (input.renderA && input.renderB) {
      ran += 1;
      metrics.renderDiffRatio = diffRatio(input.renderA, input.renderB, t.pixelTolerance);
      metrics.renderHashEqual = sceneHash(input.renderA) === sceneHash(input.renderB);
      if (metrics.renderDiffRatio > t.maxRenderDiffRatio) {
        findings.push({ code: 'NONDETERMINISTIC', detail: `hai lần dựng lệch ${(metrics.renderDiffRatio * 100).toFixed(3)} % điểm ảnh (ngưỡng ${t.maxRenderDiffRatio * 100} %)` });
      }
    } else {
      unmeasured.push({ code: 'DETERMINISM', detail: 'cần cả renderA và renderB (hai lần dựng cùng đầu vào)' });
    }
  }
  if (input.boxes) {
    ran += 1;
    metrics.overlaps = textBoxOverlaps(input.boxes, t.minOverlapRatio);
    if (metrics.overlaps.length > 0) {
      findings.push({ code: 'TEXT_OVERLAP', detail: `hộp chữ chồng nhau: ${metrics.overlaps.map((p) => p.join('~')).join(', ')}` });
    }
  }

  let status = 'PASS';
  if (findings.length > 0) status = 'FAIL';
  else if (unmeasured.length > 0 || ran === 0) status = 'UNMEASURED';
  return { status, findings, unmeasured, metrics };
}
