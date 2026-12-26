const ZOOM_MONTHS_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"];
const ZOOM_DAY_MS = 24 * 60 * 60 * 1000;
const ZOOM_DRAG_THRESHOLD_PX = 4;
const ZOOM_CLICK_SUPPRESS_WINDOW_MS = 250;
const ZOOM_EPS_RATIO = 1e-6;
const ZOOM_WHEEL_SENSITIVITY = 0.0022;
const ZOOM_MIN_DATE_WINDOW_MS = 2 * ZOOM_DAY_MS;
const ZOOM_MIN_NUMERIC_RATIO = 0.04;
const ZOOM_AUTO_Y_PAD_RATIO = 0.12;
const chartZoomState = new Map();
const ZOOM_RESET_BUTTONS = {
  "chart-overview-main": "btn-reset-zoom-main",
  "chart-normalized": "btn-reset-zoom-norm",
  "chart-scatter": "btn-reset-zoom-scatter",
  "fullscreen-chart-canvas": "btn-reset-zoom-modal"
};
<<<<<<< HEAD
=======
const ZOOM_DRAG_THRESHOLD_PX = 4;

function formatDateIdFromMs(ms) {
  const d = new Date(ms);
  const day = String(d.getUTCDate()).padStart(2, "0");
  const month = ZOOM_MONTHS_ID[d.getUTCMonth()];
  const year = d.getUTCFullYear();
  return day + " " + month + " " + year;
}

>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
function parseDateMs(value) {
  if (value instanceof Date) {
    const t = value.getTime();
    return Number.isFinite(t) ? t : null;
  }
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : null;
  }
  if (typeof value === "string") {
<<<<<<< HEAD
    const trimmed = value.trim();
    if (!trimmed) return null;
    const isoDate = /^(\d{4})-(\d{2})-(\d{2})$/.exec(trimmed);
    if (isoDate) {
      return Date.UTC(Number(isoDate[1]), Number(isoDate[2]) - 1, Number(isoDate[3]));
    }
    const isoDateTime = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2})(?:\.(\d{1,3}))?)?$/.exec(trimmed);
    if (isoDateTime) {
      return Date.UTC(
        Number(isoDateTime[1]),
        Number(isoDateTime[2]) - 1,
        Number(isoDateTime[3]),
        Number(isoDateTime[4]),
        Number(isoDateTime[5]),
        Number(isoDateTime[6] || 0),
        Number((isoDateTime[7] || "0").padEnd(3, "0"))
      );
    }
    const parsed = Date.parse(trimmed);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}
function formatDateIdFromMs(ms) {
  const d = new Date(ms);
  const day = String(d.getUTCDate()).padStart(2, "0");
  const month = ZOOM_MONTHS_ID[d.getUTCMonth()];
  const year = d.getUTCFullYear();
  return day + " " + month + " " + year;
}
function formatPlotlyDate(ms) {
  const d = new Date(ms);
  const y = d.getUTCFullYear();
  const m = String(d.getUTCMonth() + 1).padStart(2, "0");
  const day = String(d.getUTCDate()).padStart(2, "0");
  const hh = d.getUTCHours();
  const mm = d.getUTCMinutes();
  const ss = d.getUTCSeconds();
  if (hh === 0 && mm === 0 && ss === 0) {
    return y + "-" + m + "-" + day;
  }
  return (
    y + "-" + m + "-" + day + " " +
    String(hh).padStart(2, "0") + ":" +
    String(mm).padStart(2, "0") + ":" +
    String(ss).padStart(2, "0")
  );
}
function formatAxisBound(val, isDateAxis) {
  return isDateAxis ? formatPlotlyDate(val) : val;
}
function normalizeFiniteRange(rawRange, isDateAxis) {
  if (!Array.isArray(rawRange) || rawRange.length < 2) return null;
  const a = isDateAxis ? parseDateMs(rawRange[0]) : Number(rawRange[0]);
  const b = isDateAxis ? parseDateMs(rawRange[1]) : Number(rawRange[1]);
  if (!Number.isFinite(a) || !Number.isFinite(b)) return null;
  if (a === b) return null;
  return a < b ? [a, b] : [b, a];
}
function expandFlatRange(minVal, maxVal, padRatio) {
=======
    let s = value;
    if (/^\d{4}-\d{2}-\d{2}$/.test(s)) {
      const parts = s.split("-").map(Number);
      const t = Date.UTC(parts[0], parts[1] - 1, parts[2]);
      return Number.isFinite(t) ? t : null;
    }
    if (/^\d{4}-\d{2}-\d{2} /.test(s)) {
      s = s.replace(" ", "T");
    }
    if (/^\d{4}-\d{2}-\d{2}T/.test(s) && !/[zZ]$|[+-]\d{2}:\d{2}$/.test(s)) {
      s = s + "Z";
    }
    const t = new Date(s).getTime();
    return Number.isFinite(t) ? t : null;
  }
  return null;
}

function parseFiniteNum(v) {
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
}

function parseEventAxisRange(eventData, prefix, isDate) {
  let val = eventData[prefix + ".range"];
  if (!Array.isArray(val)) {
    val = [eventData[prefix + ".range[0]"], eventData[prefix + ".range[1]"]];
  }
  if (!Array.isArray(val) || val.length < 2) {
    return null;
  }
  const a = isDate ? parseDateMs(val[0]) : parseFiniteNum(val[0]);
  const b = isDate ? parseDateMs(val[1]) : parseFiniteNum(val[1]);
  if (a === null || b === null || b <= a) {
    return null;
  }
  return [a, b];
}

function clampRange(start, end, minBound, maxBound, minSpan) {
  if (!Number.isFinite(minBound) || !Number.isFinite(maxBound)) {
    return [start, end];
  }
  if (maxBound <= minBound) {
    return [minBound, maxBound];
  }
  if (start > end) {
    const tmp = start;
    start = end;
    end = tmp;
  }
  if (start < minBound) {
    start = minBound;
  }
  if (end > maxBound) {
    end = maxBound;
  }
  const effectiveMinSpan = Math.min(Math.max(0, Number(minSpan) || 0), maxBound - minBound);
  if (end - start < effectiveMinSpan) {
    const center = (start + end) / 2;
    start = center - effectiveMinSpan / 2;
    end = center + effectiveMinSpan / 2;
    if (start < minBound) {
      start = minBound;
      end = Math.min(maxBound, minBound + effectiveMinSpan);
    }
    if (end > maxBound) {
      end = maxBound;
      start = Math.max(minBound, maxBound - effectiveMinSpan);
    }
  }
  return [start, end];
}

function dedupeTicks(tickvals, ticktext) {
  const seen = new Set();
  const outVals = [];
  const outTexts = [];
  for (let i = 0; i < tickvals.length; i++) {
    const v = tickvals[i];
    if (seen.has(v)) {
      continue;
    }
    seen.add(v);
    outVals.push(v);
    outTexts.push(ticktext[i]);
  }
  return { tickvals: outVals, ticktext: outTexts };
}

function buildAdaptiveDateTicks(startMs, endMs, maxTicks) {
  if (!Number.isFinite(startMs) || !Number.isFinite(endMs)) {
    return dedupeTicks([], []);
  }
  if (startMs > endMs) {
    const tmp = startMs;
    startMs = endMs;
    endMs = tmp;
  }
  const start = new Date(startMs);
  const end = new Date(endMs);
  const spanDays = (endMs - startMs) / (1000 * 60 * 60 * 24);
  const ticks = [];
  const texts = [];
  if (spanDays > 1000) {
    let y = start.getUTCFullYear();
    let cursor = new Date(Date.UTC(y, 0, 1));
    if (cursor.getTime() < startMs) {
      y += 1;
      cursor = new Date(Date.UTC(y, 0, 1));
    }
    while (cursor.getTime() <= endMs) {
      ticks.push(cursor.getTime());
      texts.push("01 Jan " + cursor.getUTCFullYear());
      y += 1;
      cursor = new Date(Date.UTC(y, 0, 1));
    }
    if (ticks.length === 0 || ticks[ticks.length - 1] < endMs) {
      ticks.push(endMs);
      texts.push(formatDateIdFromMs(endMs));
    }
    if (ticks.length > maxTicks) {
      const step = Math.ceil(ticks.length / maxTicks);
      const sampled = [];
      for (let i = 0; i < ticks.length; i += step) {
        sampled.push({ t: ticks[i], x: texts[i] });
      }
      if (sampled.length === 0 || sampled[sampled.length - 1].t !== endMs) {
        sampled.push({ t: endMs, x: formatDateIdFromMs(endMs) });
      }
      return dedupeTicks(sampled.map(s => s.t), sampled.map(s => s.x));
    }
    return dedupeTicks(ticks, texts);
  }
  if (spanDays > 540) {
    let cursor = new Date(Date.UTC(start.getUTCFullYear(), Math.floor(start.getUTCMonth() / 3) * 3, 1));
    if (cursor.getTime() < startMs) {
      cursor.setUTCMonth(cursor.getUTCMonth() + 3);
    }
    while (cursor.getTime() <= endMs) {
      ticks.push(cursor.getTime());
      texts.push(ZOOM_MONTHS_ID[cursor.getUTCMonth()] + " " + cursor.getUTCFullYear());
      cursor.setUTCMonth(cursor.getUTCMonth() + 3);
    }
    if (ticks.length > maxTicks) {
      const step = Math.ceil(ticks.length / maxTicks);
      const sampled = [];
      for (let i = 0; i < ticks.length; i += step) {
        sampled.push({ t: ticks[i], x: texts[i] });
      }
      return dedupeTicks(sampled.map(s => s.t), sampled.map(s => s.x));
    }
    return dedupeTicks(ticks, texts);
  }
  if (spanDays > 180) {
    let step = 1;
    if ((spanDays / 30) / 2 > maxTicks) {
      step = 2;
    }
    let cursor = new Date(Date.UTC(start.getUTCFullYear(), start.getUTCMonth(), 1));
    if (cursor.getTime() < startMs) {
      cursor.setUTCMonth(cursor.getUTCMonth() + step);
    }
    while (cursor.getTime() <= endMs) {
      ticks.push(cursor.getTime());
      texts.push(ZOOM_MONTHS_ID[cursor.getUTCMonth()] + " " + cursor.getUTCFullYear());
      cursor.setUTCMonth(cursor.getUTCMonth() + step);
    }
    if (ticks.length > maxTicks) {
      const s = Math.ceil(ticks.length / maxTicks);
      const sampled = [];
      for (let i = 0; i < ticks.length; i += s) {
        sampled.push({ t: ticks[i], x: texts[i] });
      }
      return dedupeTicks(sampled.map(s2 => s2.t), sampled.map(s2 => s2.x));
    }
    return dedupeTicks(ticks, texts);
  }
  if (spanDays > 45) {
    const stepDays = spanDays > 90 ? 14 : 7;
    let cursor = new Date(startMs);
    cursor.setUTCHours(0, 0, 0, 0);
    while (cursor.getTime() <= endMs) {
      ticks.push(cursor.getTime());
      texts.push(String(cursor.getUTCDate()).padStart(2, "0") + " " + ZOOM_MONTHS_ID[cursor.getUTCMonth()] + (start.getUTCFullYear() !== end.getUTCFullYear() ? " " + cursor.getUTCFullYear() : ""));
      cursor.setUTCDate(cursor.getUTCDate() + stepDays);
    }
    if (ticks.length > maxTicks) {
      const step = Math.ceil(ticks.length / maxTicks);
      const sampled = [];
      for (let i = 0; i < ticks.length; i += step) {
        sampled.push({ t: ticks[i], x: texts[i] });
      }
      if (sampled.length === 0 || sampled[sampled.length - 1].t !== endMs) {
        sampled.push({ t: endMs, x: formatDateIdFromMs(endMs) });
      }
      return dedupeTicks(sampled.map(s => s.t), sampled.map(s => s.x));
    }
    return dedupeTicks(ticks, texts);
  }
  let cursor = new Date(startMs);
  cursor.setUTCHours(0, 0, 0, 0);
  const endDay = new Date(endMs);
  endDay.setUTCHours(0, 0, 0, 0);
  while (cursor.getTime() <= endDay.getTime()) {
    ticks.push(cursor.getTime());
    texts.push(String(cursor.getUTCDate()).padStart(2, "0") + " " + ZOOM_MONTHS_ID[cursor.getUTCMonth()] + " " + cursor.getUTCFullYear());
    cursor.setUTCDate(cursor.getUTCDate() + 1);
  }
  if (spanDays > 8 && ticks.length > maxTicks) {
    const step = Math.ceil(ticks.length / maxTicks);
    const sampled = [];
    for (let i = 0; i < ticks.length; i += step) {
      sampled.push({ t: ticks[i], x: texts[i] });
    }
    if (sampled.length === 0 || sampled[sampled.length - 1].t !== endDay.getTime()) {
      sampled.push({ t: endDay.getTime(), x: formatDateIdFromMs(endDay.getTime()) });
    }
    return dedupeTicks(sampled.map(s => s.t), sampled.map(s => s.x));
  }
  return dedupeTicks(ticks, texts);
}

function computeVisibleYRange(seriesArrays, datesMs, startMs, endMs, padRatio, visibleFlags) {
  if (!Array.isArray(seriesArrays) || seriesArrays.length === 0) {
    return null;
  }
  if (!Array.isArray(seriesArrays[0])) {
    seriesArrays = [seriesArrays];
  }
  let minVal = Infinity;
  let maxVal = -Infinity;
  for (let i = 0; i < datesMs.length; i++) {
    const d = datesMs[i];
    if (!Number.isFinite(d) || d < startMs || d > endMs) {
      continue;
    }
    for (let s = 0; s < seriesArrays.length; s++) {
      if (!Array.isArray(seriesArrays[s]) || i >= seriesArrays[s].length) {
        continue;
      }
      if (Array.isArray(visibleFlags) && visibleFlags[s] === false) {
        continue;
      }
      const raw = seriesArrays[s][i];
      if (raw === null || raw === undefined || raw === "") {
        continue;
      }
      const v = Number(raw);
      if (!Number.isFinite(v)) {
        continue;
      }
      if (v < minVal) {
        minVal = v;
      }
      if (v > maxVal) {
        maxVal = v;
      }
    }
  }
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
  if (!Number.isFinite(minVal) || !Number.isFinite(maxVal)) {
    return null;
  }
  if (maxVal < minVal) {
    const tmp = minVal;
    minVal = maxVal;
    maxVal = tmp;
  }
  if (minVal === maxVal) {
    const delta = Math.abs(minVal) * 0.05 || 0.5;
    return [minVal - delta, maxVal + delta];
  }
  const pad = (maxVal - minVal) * (padRatio == null ? 0 : padRatio);
  return [minVal - pad, maxVal + pad];
}
<<<<<<< HEAD
function computeNumericBounds(valueArrays, padRatio, extraValues) {
  let vmin = Infinity;
  let vmax = -Infinity;
  const lists = Array.isArray(valueArrays) ? valueArrays : [];
  for (let i = 0; i < lists.length; i++) {
    const arr = lists[i];
    if (!Array.isArray(arr)) continue;
    for (let j = 0; j < arr.length; j++) {
      const raw = arr[j];
      if (raw === null || raw === undefined || raw === "") continue;
      const n = Number(raw);
      if (Number.isFinite(n)) {
        if (n < vmin) vmin = n;
        if (n > vmax) vmax = n;
      }
    }
  }
  if (Array.isArray(extraValues)) {
    for (let i = 0; i < extraValues.length; i++) {
      const raw = extraValues[i];
      if (raw === null || raw === undefined || raw === "") continue;
      const n = Number(raw);
      if (Number.isFinite(n)) {
        if (n < vmin) vmin = n;
        if (n > vmax) vmax = n;
      }
    }
  }
  if (!Number.isFinite(vmin) || !Number.isFinite(vmax)) {
    return [0, 1];
  }
  return expandFlatRange(vmin, vmax, padRatio == null ? 0.06 : padRatio);
}
function computeDateBoundsFromSeries(seriesList) {
  let minMs = Infinity;
  let maxMs = -Infinity;
  for (let i = 0; i < seriesList.length; i++) {
    const datesMs = seriesList[i].datesMs;
    if (!Array.isArray(datesMs)) continue;
    for (let j = 0; j < datesMs.length; j++) {
      const t = datesMs[j];
      if (Number.isFinite(t)) {
        if (t < minMs) minMs = t;
        if (t > maxMs) maxMs = t;
      }
    }
  }
  if (!Number.isFinite(minMs) || !Number.isFinite(maxMs)) return null;
  if (minMs === maxMs) {
    return [minMs, minMs + ZOOM_DAY_MS - 1000];
  }
  return [minMs, maxMs];
}
function sampleTicks(ticks, texts, maxTicks, endMs) {
  if (ticks.length <= maxTicks) {
    return { tickvals: ticks.map(formatPlotlyDate), ticktext: texts };
  }
  const step = Math.ceil(ticks.length / maxTicks);
  const outVals = [];
  const outText = [];
  for (let i = 0; i < ticks.length; i += step) {
    outVals.push(ticks[i]);
    outText.push(texts[i]);
  }
  if (Number.isFinite(endMs) && outVals.length > 0 && outVals[outVals.length - 1] < endMs) {
    const gap = endMs - outVals[outVals.length - 1];
    if (outVals.length >= maxTicks && gap < (endMs - outVals[0]) * 0.08) {
      outVals[outVals.length - 1] = endMs;
      outText[outText.length - 1] = formatDateIdFromMs(endMs);
    } else if (outVals.length < maxTicks) {
      outVals.push(endMs);
      outText.push(formatDateIdFromMs(endMs));
    }
  }
  return { tickvals: outVals.map(formatPlotlyDate), ticktext: outText };
}
function buildAdaptiveDateTicks(startMs, endMs, maxTicks) {
  const limit = maxTicks || 7;
  if (!Number.isFinite(startMs) || !Number.isFinite(endMs) || endMs <= startMs) {
    return { tickvals: [], ticktext: [] };
  }
  const start = new Date(startMs);
  const spanDays = (endMs - startMs) / ZOOM_DAY_MS;
  const ticks = [];
  const texts = [];
  if (spanDays > 1000) {
    let year = start.getUTCFullYear();
    let cursor = Date.UTC(year, 0, 1);
    if (cursor < startMs) {
      year += 1;
      cursor = Date.UTC(year, 0, 1);
    }
    while (cursor <= endMs) {
      ticks.push(cursor);
      texts.push("01 Jan " + new Date(cursor).getUTCFullYear());
      year += 1;
      cursor = Date.UTC(year, 0, 1);
    }
    if (ticks.length === 0) {
      ticks.push(startMs, endMs);
      texts.push(formatDateIdFromMs(startMs), formatDateIdFromMs(endMs));
    }
    return sampleTicks(ticks, texts, limit, endMs);
  }
  if (spanDays > 180) {
    let year = start.getUTCFullYear();
    let month = Math.floor(start.getUTCMonth() / 3) * 3;
    let cursor = Date.UTC(year, month, 1);
    if (cursor < startMs) {
      month += 3;
      cursor = Date.UTC(year, month, 1);
    }
    while (cursor <= endMs) {
      const d = new Date(cursor);
      ticks.push(cursor);
      texts.push(ZOOM_MONTHS_ID[d.getUTCMonth()] + " " + d.getUTCFullYear());
      month += 3;
      cursor = Date.UTC(year, month, 1);
    }
    if (ticks.length === 0) {
      ticks.push(startMs, endMs);
      texts.push(formatDateIdFromMs(startMs), formatDateIdFromMs(endMs));
    }
    return sampleTicks(ticks, texts, limit, endMs);
  }
  if (spanDays > 45) {
    const stepDays = spanDays > 90 ? 14 : 7;
    let cursor = Date.UTC(start.getUTCFullYear(), start.getUTCMonth(), start.getUTCDate());
    while (cursor <= endMs) {
      if (cursor >= startMs) {
        const d = new Date(cursor);
        ticks.push(cursor);
        texts.push(
          String(d.getUTCDate()).padStart(2, "0") + " " +
          ZOOM_MONTHS_ID[d.getUTCMonth()] +
          (spanDays > 120 ? " " + d.getUTCFullYear() : "")
        );
      }
      cursor += stepDays * ZOOM_DAY_MS;
    }
    if (ticks.length < 2) {
      ticks.length = 0;
      texts.length = 0;
      ticks.push(startMs, endMs);
      texts.push(formatDateIdFromMs(startMs), formatDateIdFromMs(endMs));
    }
    return sampleTicks(ticks, texts, limit, endMs);
  }
  const startDay = Date.UTC(start.getUTCFullYear(), start.getUTCMonth(), start.getUTCDate());
  let cursor = startDay < startMs ? startDay + ZOOM_DAY_MS : startDay;
  while (cursor <= endMs) {
    ticks.push(cursor);
    texts.push(formatDateIdFromMs(cursor));
    cursor += ZOOM_DAY_MS;
  }
  if (ticks.length === 0) {
    ticks.push(startMs);
    texts.push(formatDateIdFromMs(startMs));
  }
  return sampleTicks(ticks, texts, limit, endMs);
}
function clampPanRange(lo, hi, boundMin, boundMax, minSpan) {
  const fullSpan = boundMax - boundMin;
  if (!Number.isFinite(fullSpan) || fullSpan <= 0) {
    return [boundMin, boundMax];
  }
  if (!Number.isFinite(lo) || !Number.isFinite(hi)) {
    return [boundMin, boundMax];
  }
  if (hi < lo) {
    const tmp = lo;
    lo = hi;
    hi = tmp;
  }
  const safeMinSpan = Math.min(fullSpan, Math.max(0, minSpan || 0));
  let span = hi - lo;
  if (span >= fullSpan - fullSpan * ZOOM_EPS_RATIO) {
    return [boundMin, boundMax];
  }
  if (span < safeMinSpan) {
    const mid = (lo + hi) / 2;
    span = safeMinSpan;
    lo = mid - span / 2;
    hi = mid + span / 2;
  }
  if (lo < boundMin) {
    lo = boundMin;
    hi = boundMin + span;
  }
  if (hi > boundMax) {
    hi = boundMax;
    lo = boundMax - span;
  }
  if (lo < boundMin) lo = boundMin;
  if (hi > boundMax) hi = boundMax;
  return [lo, hi];
}
function zoomAxisRange(cur0, cur1, boundMin, boundMax, minSpan, factor, anchorRatio) {
  const fullSpan = boundMax - boundMin;
  if (!Number.isFinite(fullSpan) || fullSpan <= 0) {
    return [boundMin, boundMax];
  }
  const safeMinSpan = Math.min(fullSpan, Math.max(0, minSpan || 0));
  const curSpan = Math.min(fullSpan, Math.max(safeMinSpan, cur1 - cur0));
  const targetSpan = Math.min(fullSpan, Math.max(safeMinSpan, curSpan * factor));
  if (targetSpan >= fullSpan - fullSpan * ZOOM_EPS_RATIO) {
    return [boundMin, boundMax];
  }
  const r = Number.isFinite(anchorRatio) ? Math.max(0, Math.min(1, anchorRatio)) : 0.5;
  const anchor = cur0 + curSpan * r;
  let next0 = anchor - targetSpan * r;
  let next1 = next0 + targetSpan;
  if (next0 < boundMin) {
    next0 = boundMin;
    next1 = boundMin + targetSpan;
  }
  if (next1 > boundMax) {
    next1 = boundMax;
    next0 = boundMax - targetSpan;
  }
  if (next0 < boundMin) next0 = boundMin;
  if (next1 > boundMax) next1 = boundMax;
  return [next0, next1];
}
function rangesEqual(a, b, fullSpan) {
  if (!a || !b) return false;
  const tol = Math.max(Math.abs(fullSpan) * ZOOM_EPS_RATIO, 1e-9);
  return Math.abs(a[0] - b[0]) <= tol && Math.abs(a[1] - b[1]) <= tol;
}
function computeVisibleYRange(seriesList, startMs, endMs, bounds, padRatio) {
  let minVal = Infinity;
  let maxVal = -Infinity;
  let count = 0;
  for (let i = 0; i < seriesList.length; i++) {
    const s = seriesList[i];
    const datesMs = s.datesMs;
    const values = s.values;
    if (!Array.isArray(datesMs) || !Array.isArray(values)) continue;
    const len = Math.min(datesMs.length, values.length);
    for (let j = 0; j < len; j++) {
      const t = datesMs[j];
      if (!Number.isFinite(t) || t < startMs || t > endMs) continue;
      const v = Number(values[j]);
      if (Number.isFinite(v)) {
        if (v < minVal) minVal = v;
        if (v > maxVal) maxVal = v;
        count++;
      }
    }
  }
  if (count === 0 || !Number.isFinite(minVal) || !Number.isFinite(maxVal)) {
    return bounds ? [bounds[0], bounds[1]] : null;
  }
  let lo;
  let hi;
  if (minVal === maxVal) {
    const fullSpan = bounds ? (bounds[1] - bounds[0]) : 1;
    const delta = Math.max(fullSpan * 0.06, Math.abs(minVal) * 0.02, 0.5);
    lo = minVal - delta;
    hi = maxVal + delta;
  } else {
    const pad = (maxVal - minVal) * (padRatio == null ? ZOOM_AUTO_Y_PAD_RATIO : padRatio);
    lo = minVal - pad;
    hi = maxVal + pad;
  }
  if (bounds) {
    const minVisibleSpan = Math.min(bounds[1] - bounds[0], Math.max((bounds[1] - bounds[0]) * 0.04, 1e-6));
    if (lo < bounds[0]) lo = bounds[0];
    if (hi > bounds[1]) hi = bounds[1];
    if (hi - lo < minVisibleSpan) {
      const mid = (lo + hi) / 2;
      lo = Math.max(bounds[0], mid - minVisibleSpan / 2);
      hi = Math.min(bounds[1], lo + minVisibleSpan);
      if (hi - lo < minVisibleSpan) {
        lo = Math.max(bounds[0], hi - minVisibleSpan);
      }
    }
  }
  return [lo, hi];
}
=======

function isTraceVisible(t) {
  return t && t.visible !== "legendonly" && t.visible !== false;
}

function getVisibleLineFlags(el, state) {
  if (!Array.isArray(el.data)) {
    return [];
  }
  if (state.isDualAxis) {
    return [
      [isTraceVisible(el.data[0])],
      [isTraceVisible(el.data[1])]
    ];
  }
  if (!state.isDateAxis) {
    return [];
  }
  const flags = [];
  for (let i = 0; i < el.data.length; i++) {
    const t = el.data[i];
    if (t && t.type === "scatter" && typeof t.mode === "string" && t.mode.indexOf("lines") !== -1 && t.showlegend !== false) {
      flags.push(isTraceVisible(t));
    }
  }
  return flags;
}

function setLineTraceModes(el, targetMode) {
  const lineIndices = [];
  if (!Array.isArray(el.data)) {
    return Promise.resolve();
  }
  for (let i = 0; i < el.data.length; i++) {
    const t = el.data[i];
    if (t && t.type === "scatter" && typeof t.mode === "string" && t.mode.indexOf("lines") !== -1 && t.showlegend !== false) {
      lineIndices.push(i);
    }
  }
  if (lineIndices.length === 0) {
    return Promise.resolve();
  }
  const changed = lineIndices.some(i => el.data[i] && el.data[i].mode !== targetMode);
  if (!changed) {
    return Promise.resolve();
  }
  return Promise.resolve(window.Plotly.restyle(el, { mode: targetMode, "marker.size": targetMode === "lines+markers" ? 5 : null }, lineIndices));
}

function buildAnnotationsForRange(baseAnnotations, isZoomedFlag, yRange, y2Range) {
  if (!Array.isArray(baseAnnotations) || baseAnnotations.length === 0) {
    return null;
  }
  if (!isZoomedFlag) {
    return baseAnnotations.map(ann => Object.assign({}, ann));
  }
  return baseAnnotations.map(ann => {
    const copy = Object.assign({}, ann);
    let origOpacity = copy.opacity;
    if (!Number.isFinite(origOpacity)) {
      origOpacity = 1;
    }
    if (copy.yref === "y" && Array.isArray(yRange) && yRange.length === 2) {
      const annY = Number(copy.y);
      if (Number.isFinite(annY) && annY >= yRange[0] && annY <= yRange[1]) {
        copy.opacity = origOpacity;
      } else {
        copy.opacity = 0;
      }
    }
    if (copy.yref === "y2" && Array.isArray(y2Range) && y2Range.length === 2) {
      const annY = Number(copy.y);
      if (Number.isFinite(annY) && annY >= y2Range[0] && annY <= y2Range[1]) {
        copy.opacity = origOpacity;
      } else {
        copy.opacity = 0;
      }
    }
    return copy;
  });
}

>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
function updateZoomResetButton(chartId, isZoomed) {
  const btnId = ZOOM_RESET_BUTTONS[chartId];
  if (!btnId) return;
  const btn = document.getElementById(btnId);
  if (!btn) return;
  if (isZoomed) {
    btn.classList.remove("hidden");
  } else {
    btn.classList.add("hidden");
  }
}
<<<<<<< HEAD
function extractAxisRangeFromRelayout(eventData, axisKey, isDateAxis) {
  if (!eventData || typeof eventData !== "object") return { present: false, range: null, autorange: false };
  if (eventData[axisKey + ".autorange"] === true) {
    return { present: true, range: null, autorange: true };
  }
  const arr = eventData[axisKey + ".range"];
  if (Array.isArray(arr) && arr.length >= 2) {
    return { present: true, range: normalizeFiniteRange(arr, isDateAxis), autorange: false };
  }
  const r0Key = axisKey + ".range[0]";
  const r1Key = axisKey + ".range[1]";
  if (r0Key in eventData || r1Key in eventData) {
    return {
      present: true,
      range: normalizeFiniteRange([eventData[r0Key], eventData[r1Key]], isDateAxis),
      autorange: false
    };
  }
  return { present: false, range: null, autorange: false };
}
function normalizeSeriesList(seriesList, fallbackDates, fallbackValues) {
  const out = [];
  if (Array.isArray(seriesList) && seriesList.length > 0) {
    for (let i = 0; i < seriesList.length; i++) {
      const item = seriesList[i];
      if (!item || !Array.isArray(item.values)) continue;
      const datesArr = Array.isArray(item.dates) ? item.dates : fallbackDates;
      if (!Array.isArray(datesArr) || datesArr.length === 0) continue;
      out.push({
        datesMs: datesArr.map(parseDateMs),
        values: item.values
      });
    }
    if (out.length > 0) return out;
  }
  if (Array.isArray(fallbackDates) && Array.isArray(fallbackValues) && fallbackDates.length > 0 && fallbackValues.length > 0) {
    out.push({
      datesMs: fallbackDates.map(parseDateMs),
      values: fallbackValues
    });
  }
  return out;
}
function getCurrentAxisRange(el, axisKey, fallbackBounds, isDateAxis) {
  const layoutAxis = (el._fullLayout && el._fullLayout[axisKey]) || (el.layout && el.layout[axisKey]);
  if (layoutAxis && Array.isArray(layoutAxis.range)) {
    const parsed = normalizeFiniteRange(layoutAxis.range, isDateAxis);
    if (parsed) return parsed;
  }
  return fallbackBounds ? [fallbackBounds[0], fallbackBounds[1]] : null;
}
function getWheelAnchorRatio(el, event) {
  const rect = el.getBoundingClientRect();
  const size = el._fullLayout && el._fullLayout._size;
  if (!size || size.w <= 0 || size.h <= 0) {
    return { inside: true, rx: 0.5, ry: 0.5 };
  }
  const px = event.clientX - rect.left - size.l;
  const py = event.clientY - rect.top - size.t;
  const inside = px >= -8 && px <= size.w + 8 && py >= -8 && py <= size.h + 8;
  const rx = Math.max(0, Math.min(1, px / size.w));
  const ry = Math.max(0, Math.min(1, 1 - py / size.h));
  return { inside, rx, ry };
}
function computeRelayoutPayload(state, xRange, yRange, y2Range, isAtFullView) {
  const update = {};
  if (xRange && state.xBounds) {
    update["xaxis.range"] = [formatAxisBound(xRange[0], state.isDateAxis), formatAxisBound(xRange[1], state.isDateAxis)];
    update["xaxis.autorange"] = false;
    update["xaxis.minallowed"] = formatAxisBound(state.xBounds[0], state.isDateAxis);
    update["xaxis.maxallowed"] = formatAxisBound(state.xBounds[1], state.isDateAxis);
    if (state.isDateAxis) {
      if (isAtFullView && state.baseTickvals.length > 0 && state.baseTicktext.length === state.baseTickvals.length) {
        update["xaxis.tickmode"] = "array";
        update["xaxis.tickvals"] = state.baseTickvals;
        update["xaxis.ticktext"] = state.baseTicktext;
      } else {
        const ticks = buildAdaptiveDateTicks(xRange[0], xRange[1], 7);
        if (ticks.tickvals.length > 0) {
          update["xaxis.tickmode"] = "array";
          update["xaxis.tickvals"] = ticks.tickvals;
          update["xaxis.ticktext"] = ticks.ticktext;
        }
      }
    }
  }
  if (yRange && state.yBounds) {
    update["yaxis.range"] = [yRange[0], yRange[1]];
    update["yaxis.autorange"] = false;
    update["yaxis.minallowed"] = state.yBounds[0];
    update["yaxis.maxallowed"] = state.yBounds[1];
  }
  if (state.isDualAxis && y2Range && state.y2Bounds) {
    update["yaxis2.range"] = [y2Range[0], y2Range[1]];
    update["yaxis2.autorange"] = false;
    update["yaxis2.minallowed"] = state.y2Bounds[0];
    update["yaxis2.maxallowed"] = state.y2Bounds[1];
  }
  return update;
}
function isViewAtFullBounds(state, xRange, yRange, y2Range) {
  const xFull = !state.xBounds || !xRange || rangesEqual(xRange, state.xBounds, state.xBounds[1] - state.xBounds[0]);
  if (state.isDateAxis) {
    return xFull;
  }
  const yFull = !state.yBounds || !yRange || rangesEqual(yRange, state.yBounds, state.yBounds[1] - state.yBounds[0]);
  const y2Full = !state.isDualAxis || !state.y2Bounds || !y2Range || rangesEqual(y2Range, state.y2Bounds, state.y2Bounds[1] - state.y2Bounds[0]);
  return xFull && yFull && y2Full;
}
function detachChartZoom(chartId) {
  const prev = chartZoomState.get(chartId);
  if (!prev) return;
  if (typeof prev.cleanup === "function") {
    prev.cleanup();
  }
  chartZoomState.delete(chartId);
  updateZoomResetButton(chartId, false);
}
=======

function detachPlotlyEvent(el, eventName, handler) {
  if (el.removeListener) {
    el.removeListener(eventName, handler);
  } else if (el.off) {
    el.off(eventName, handler);
  }
}

function normalizeSeries2D(input) {
  if (!Array.isArray(input) || input.length === 0) {
    return [];
  }
  return Array.isArray(input[0]) ? input : [input];
}

>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
function attachScrollZoom(chartId, options) {
  const el = document.getElementById(chartId);
  if (!el || !window.Plotly) return;
  const opts = options || {};
  detachChartZoom(chartId);
  const isDateAxis = !!opts.isDateAxis;
  const isDualAxis = !!opts.isDualAxis;
  const seriesYList = normalizeSeriesList(opts.seriesYList, opts.dates, opts.seriesY);
  const seriesY2List = isDualAxis ? normalizeSeriesList(opts.seriesY2List, opts.dates, opts.seriesY2) : [];
  let xBounds = normalizeFiniteRange(opts.initialXRange, isDateAxis);
  if (!xBounds && isDateAxis && seriesYList.length > 0) {
    xBounds = computeDateBoundsFromSeries(seriesYList);
  }
<<<<<<< HEAD
  let yBounds = normalizeFiniteRange(opts.initialYRange, false);
  if (!yBounds && seriesYList.length > 0) {
    yBounds = computeNumericBounds(seriesYList.map((s) => s.values), isDateAxis ? 0.08 : 0.06);
  }
  let y2Bounds = isDualAxis ? normalizeFiniteRange(opts.initialY2Range, false) : null;
  if (isDualAxis && !y2Bounds && seriesY2List.length > 0) {
    y2Bounds = computeNumericBounds(seriesY2List.map((s) => s.values), 0.12);
  }
  const xFullSpan = xBounds ? (xBounds[1] - xBounds[0]) : 0;
  const yFullSpan = yBounds ? (yBounds[1] - yBounds[0]) : 0;
  const y2FullSpan = y2Bounds ? (y2Bounds[1] - y2Bounds[0]) : 0;
  const minSpanX = xBounds
    ? (isDateAxis ? Math.min(xFullSpan, ZOOM_MIN_DATE_WINDOW_MS) : Math.max(xFullSpan * ZOOM_MIN_NUMERIC_RATIO, 1e-6))
    : 0;
  const minSpanY = yBounds ? Math.max(yFullSpan * ZOOM_MIN_NUMERIC_RATIO, 1e-6) : 0;
  const minSpanY2 = y2Bounds ? Math.max(y2FullSpan * ZOOM_MIN_NUMERIC_RATIO, 1e-6) : 0;
  const state = {
    chartId,
    isDateAxis,
    isDualAxis,
    isModal: chartId === "fullscreen-chart-canvas",
    xBounds,
    yBounds,
    y2Bounds,
    minSpanX,
    minSpanY,
    minSpanY2,
    seriesYList,
    seriesY2List,
    dates: Array.isArray(opts.dates) ? opts.dates.slice() : [],
    baseTickvals: Array.isArray(opts.baseTickvals) ? opts.baseTickvals.slice() : [],
    baseTicktext: Array.isArray(opts.baseTicktext) ? opts.baseTicktext.slice() : [],
    currentX: xBounds ? [xBounds[0], xBounds[1]] : null,
    currentY: yBounds ? [yBounds[0], yBounds[1]] : null,
    currentY2: y2Bounds ? [y2Bounds[0], y2Bounds[1]] : null,
    isZoomed: false,
    isRelayouting: false,
    rafId: null,
    pendingTarget: null,
    lastMouseDownPos: { x: 0, y: 0 },
    lastDragDelta: 0,
    lastDragEndMs: 0,
    resetFn: null,
    cleanup: null
  };
  function flushPendingRelayout() {
    state.rafId = null;
    if (state.isRelayouting || !state.pendingTarget) return;
    const target = state.pendingTarget;
    state.pendingTarget = null;
    const atFull = isViewAtFullBounds(state, target.xRange, target.yRange, target.y2Range);
    const update = computeRelayoutPayload(state, target.xRange, target.yRange, target.y2Range, atFull);
    if (Object.keys(update).length === 0) return;
    state.isRelayouting = true;
    state.currentX = target.xRange ? [target.xRange[0], target.xRange[1]] : state.currentX;
    state.currentY = target.yRange ? [target.yRange[0], target.yRange[1]] : state.currentY;
    state.currentY2 = target.y2Range ? [target.y2Range[0], target.y2Range[1]] : state.currentY2;
    state.isZoomed = !atFull;
    updateZoomResetButton(chartId, state.isZoomed);
    Promise.resolve(window.Plotly.relayout(el, update)).then(() => {
      state.isRelayouting = false;
      if (state.pendingTarget && state.rafId === null) {
        state.rafId = window.requestAnimationFrame(flushPendingRelayout);
      }
    }).catch(() => {
      state.isRelayouting = false;
    });
  }
  function scheduleView(xRange, yRange, y2Range) {
    state.pendingTarget = { xRange, yRange, y2Range };
    if (state.rafId === null && !state.isRelayouting) {
      state.rafId = window.requestAnimationFrame(flushPendingRelayout);
    }
  }
  function resetZoom() {
    if (!state.xBounds && !state.yBounds) return;
    const xR = state.xBounds ? [state.xBounds[0], state.xBounds[1]] : null;
    const yR = state.yBounds ? [state.yBounds[0], state.yBounds[1]] : null;
    const y2R = (state.isDualAxis && state.y2Bounds) ? [state.y2Bounds[0], state.y2Bounds[1]] : null;
    state.currentX = xR ? [xR[0], xR[1]] : null;
    state.currentY = yR ? [yR[0], yR[1]] : null;
    state.currentY2 = y2R ? [y2R[0], y2R[1]] : null;
    scheduleView(xR, yR, y2R);
  }
  const onMouseDown = (ev) => {
    state.lastMouseDownPos = { x: ev.clientX, y: ev.clientY };
    state.lastDragDelta = 0;
  };
  const onMouseUp = (ev) => {
    const dx = Math.abs(ev.clientX - state.lastMouseDownPos.x);
    const dy = Math.abs(ev.clientY - state.lastMouseDownPos.y);
    const delta = Math.max(dx, dy);
    state.lastDragDelta = delta;
    if (delta > ZOOM_DRAG_THRESHOLD_PX) {
      state.lastDragEndMs = performance.now();
    }
  };
  const onWheel = (ev) => {
    if (!state.xBounds && !state.yBounds) return;
    const anchor = getWheelAnchorRatio(el, ev);
    if (!anchor.inside) return;
    let dy = ev.deltaY;
    if (ev.deltaMode === 1) dy *= 16;
    else if (ev.deltaMode === 2) dy *= 100;
    if (!Number.isFinite(dy) || dy === 0) return;
    const clampedDy = Math.max(-180, Math.min(180, dy));
    const factor = Math.exp(clampedDy * ZOOM_WHEEL_SENSITIVITY);
    const zoomingOut = factor > 1;
    const baseX = state.pendingTarget && state.pendingTarget.xRange
      ? state.pendingTarget.xRange
      : (state.currentX || getCurrentAxisRange(el, "xaxis", state.xBounds, state.isDateAxis));
    const baseY = state.pendingTarget && state.pendingTarget.yRange
      ? state.pendingTarget.yRange
      : (state.currentY || getCurrentAxisRange(el, "yaxis", state.yBounds, false));
    const baseY2 = state.isDualAxis
      ? (state.pendingTarget && state.pendingTarget.y2Range
        ? state.pendingTarget.y2Range
        : (state.currentY2 || getCurrentAxisRange(el, "yaxis2", state.y2Bounds, false)))
      : null;
    if (zoomingOut && isViewAtFullBounds(state, baseX, baseY, baseY2)) {
      ev.preventDefault();
      ev.stopPropagation();
      return;
    }
    const nextX = state.xBounds && baseX
      ? zoomAxisRange(baseX[0], baseX[1], state.xBounds[0], state.xBounds[1], state.minSpanX, factor, anchor.rx)
      : baseX;
    let nextY = baseY;
    let nextY2 = baseY2;
    if (state.isDateAxis) {
      if (nextX && state.xBounds && rangesEqual(nextX, state.xBounds, state.xBounds[1] - state.xBounds[0])) {
        nextY = state.yBounds ? [state.yBounds[0], state.yBounds[1]] : baseY;
        nextY2 = (state.isDualAxis && state.y2Bounds) ? [state.y2Bounds[0], state.y2Bounds[1]] : baseY2;
      } else if (nextX) {
        if (state.seriesYList.length > 0) {
          nextY = computeVisibleYRange(state.seriesYList, nextX[0], nextX[1], state.yBounds, ZOOM_AUTO_Y_PAD_RATIO);
        }
        if (state.isDualAxis && state.seriesY2List.length > 0) {
          nextY2 = computeVisibleYRange(state.seriesY2List, nextX[0], nextX[1], state.y2Bounds, ZOOM_AUTO_Y_PAD_RATIO);
        }
      }
    } else {
      if (state.yBounds && baseY) {
        nextY = zoomAxisRange(baseY[0], baseY[1], state.yBounds[0], state.yBounds[1], state.minSpanY, factor, anchor.ry);
      }
    }
    const unchanged =
      (!state.xBounds || !nextX || !baseX || rangesEqual(nextX, baseX, state.xBounds[1] - state.xBounds[0])) &&
      (!state.yBounds || !nextY || !baseY || rangesEqual(nextY, baseY, state.yBounds[1] - state.yBounds[0])) &&
      (!state.isDualAxis || !state.y2Bounds || !nextY2 || !baseY2 || rangesEqual(nextY2, baseY2, state.y2Bounds[1] - state.y2Bounds[0]));
    if (unchanged) {
      if (state.isModal || !zoomingOut) {
        ev.preventDefault();
      }
      return;
    }
    ev.preventDefault();
    ev.stopPropagation();
    scheduleView(nextX, nextY, nextY2);
  };
  const onRelayout = (eventData) => {
    if (state.isRelayouting || !eventData) return;
    const xEvt = extractAxisRangeFromRelayout(eventData, "xaxis", state.isDateAxis);
    const yEvt = extractAxisRangeFromRelayout(eventData, "yaxis", false);
    const y2Evt = state.isDualAxis
      ? extractAxisRangeFromRelayout(eventData, "yaxis2", false)
      : { present: false, range: null, autorange: false };
    if (!xEvt.present && !yEvt.present && !y2Evt.present) return;
    if (xEvt.autorange || yEvt.autorange || y2Evt.autorange) {
      resetZoom();
      return;
    }
    let nextX = state.currentX || getCurrentAxisRange(el, "xaxis", state.xBounds, state.isDateAxis);
    let nextY = state.currentY || getCurrentAxisRange(el, "yaxis", state.yBounds, false);
    let nextY2 = state.isDualAxis
      ? (state.currentY2 || getCurrentAxisRange(el, "yaxis2", state.y2Bounds, false))
      : null;
    if (xEvt.present && xEvt.range && state.xBounds) {
      nextX = clampPanRange(xEvt.range[0], xEvt.range[1], state.xBounds[0], state.xBounds[1], state.minSpanX);
    }
    if (state.isDateAxis) {
      if (nextX && state.xBounds && rangesEqual(nextX, state.xBounds, state.xBounds[1] - state.xBounds[0])) {
        nextY = state.yBounds ? [state.yBounds[0], state.yBounds[1]] : nextY;
        nextY2 = (state.isDualAxis && state.y2Bounds) ? [state.y2Bounds[0], state.y2Bounds[1]] : nextY2;
      } else if (xEvt.present && nextX) {
        if (state.seriesYList.length > 0) {
          nextY = computeVisibleYRange(state.seriesYList, nextX[0], nextX[1], state.yBounds, ZOOM_AUTO_Y_PAD_RATIO);
        }
        if (state.isDualAxis && state.seriesY2List.length > 0) {
          nextY2 = computeVisibleYRange(state.seriesY2List, nextX[0], nextX[1], state.y2Bounds, ZOOM_AUTO_Y_PAD_RATIO);
        }
      } else if (yEvt.present && yEvt.range && state.yBounds) {
        nextY = clampPanRange(yEvt.range[0], yEvt.range[1], state.yBounds[0], state.yBounds[1], state.minSpanY);
      }
      if (!xEvt.present && y2Evt.present && y2Evt.range && state.y2Bounds) {
        nextY2 = clampPanRange(y2Evt.range[0], y2Evt.range[1], state.y2Bounds[0], state.y2Bounds[1], state.minSpanY2);
      }
    } else {
      if (yEvt.present && yEvt.range && state.yBounds) {
        nextY = clampPanRange(yEvt.range[0], yEvt.range[1], state.yBounds[0], state.yBounds[1], state.minSpanY);
      }
    }
    state.currentX = nextX;
    state.currentY = nextY;
    state.currentY2 = nextY2;
    const atFull = isViewAtFullBounds(state, nextX, nextY, nextY2);
    const update = computeRelayoutPayload(state, nextX, nextY, nextY2, atFull);
    state.isZoomed = !atFull;
    updateZoomResetButton(chartId, state.isZoomed);
    state.isRelayouting = true;
    Promise.resolve(window.Plotly.relayout(el, update)).then(() => {
      state.isRelayouting = false;
    }).catch(() => {
      state.isRelayouting = false;
    });
  };
  const onDoubleClick = () => {
    resetZoom();
    return false;
  };
  el.addEventListener("mousedown", onMouseDown);
  el.addEventListener("mouseup", onMouseUp);
  el.addEventListener("wheel", onWheel, { passive: false });
  if (typeof el.on === "function") {
    el.on("plotly_relayout", onRelayout);
    el.on("plotly_doubleclick", onDoubleClick);
  }
  state.resetFn = resetZoom;
  state.cleanup = () => {
    if (state.rafId !== null) {
      window.cancelAnimationFrame(state.rafId);
      state.rafId = null;
    }
    el.removeEventListener("mousedown", onMouseDown);
    el.removeEventListener("mouseup", onMouseUp);
    el.removeEventListener("wheel", onWheel);
    if (typeof el.removeListener === "function") {
      el.removeListener("plotly_relayout", onRelayout);
      el.removeListener("plotly_doubleclick", onDoubleClick);
    }
  };
  chartZoomState.set(chartId, state);
  const initUpdate = {};
  if (state.xBounds) {
    initUpdate["xaxis.minallowed"] = formatAxisBound(state.xBounds[0], state.isDateAxis);
    initUpdate["xaxis.maxallowed"] = formatAxisBound(state.xBounds[1], state.isDateAxis);
  }
  if (state.yBounds) {
    initUpdate["yaxis.minallowed"] = state.yBounds[0];
    initUpdate["yaxis.maxallowed"] = state.yBounds[1];
  }
  if (state.isDualAxis && state.y2Bounds) {
    initUpdate["yaxis2.minallowed"] = state.y2Bounds[0];
    initUpdate["yaxis2.maxallowed"] = state.y2Bounds[1];
  }
  if (Object.keys(initUpdate).length > 0) {
    state.isRelayouting = true;
    Promise.resolve(window.Plotly.relayout(el, initUpdate)).then(() => {
      state.isRelayouting = false;
    }).catch(() => {
      state.isRelayouting = false;
    });
  }
=======
  if (chartZoomState.has(chartId)) {
    const oldState = chartZoomState.get(chartId);
    if (oldState && typeof oldState.cleanupFn === "function") {
      oldState.cleanupFn();
    }
  }
  const isDateAxis = !!options.isDateAxis;
  const isDualAxis = !!options.isDualAxis;
  const initialXRange = options.initialXRange;
  const initialYRange = options.initialYRange;
  const initialY2Range = options.initialY2Range;
  let initialXRangeMs = null;
  if (Array.isArray(initialXRange) && initialXRange.length === 2) {
    if (isDateAxis) {
      const a = parseDateMs(initialXRange[0]);
      const b = parseDateMs(initialXRange[1]);
      if (Number.isFinite(a) && Number.isFinite(b)) {
        initialXRangeMs = [a, b];
      }
    } else {
      const a = Number(initialXRange[0]);
      const b = Number(initialXRange[1]);
      if (Number.isFinite(a) && Number.isFinite(b)) {
        initialXRangeMs = [a, b];
      }
    }
  }
  let initialYRangeNum = null;
  if (Array.isArray(initialYRange) && initialYRange.length === 2) {
    const a = Number(initialYRange[0]);
    const b = Number(initialYRange[1]);
    if (Number.isFinite(a) && Number.isFinite(b)) {
      initialYRangeNum = [a, b];
    }
  }
  let initialY2RangeNum = null;
  if (Array.isArray(initialY2Range) && initialY2Range.length === 2) {
    const a = Number(initialY2Range[0]);
    const b = Number(initialY2Range[1]);
    if (Number.isFinite(a) && Number.isFinite(b)) {
      initialY2RangeNum = [a, b];
    }
  }
  const dates = options.dates || [];
  const seriesY = normalizeSeries2D(options.seriesY);
  const seriesY2 = normalizeSeries2D(options.seriesY2);
  const datesMs = dates.map(parseDateMs);
  let firstValidMs = null;
  let lastValidMs = null;
  for (let i = 0; i < datesMs.length; i++) {
    const d = datesMs[i];
    if (Number.isFinite(d)) {
      if (firstValidMs === null || d < firstValidMs) {
        firstValidMs = d;
      }
      if (lastValidMs === null || d > lastValidMs) {
        lastValidMs = d;
      }
    }
  }
  let minBoundX;
  let maxBoundX;
  let minSpanX;
  if (isDateAxis) {
    let minCandidate = firstValidMs;
    let maxCandidate = lastValidMs;
    if (initialXRangeMs) {
      if (minCandidate === null || initialXRangeMs[0] < minCandidate) {
        minCandidate = initialXRangeMs[0];
      }
      if (maxCandidate === null || initialXRangeMs[1] > maxCandidate) {
        maxCandidate = initialXRangeMs[1];
      }
    }
    if (minCandidate !== null && maxCandidate !== null) {
      minBoundX = minCandidate;
      maxBoundX = maxCandidate;
    } else {
      minBoundX = null;
      maxBoundX = null;
    }
    minSpanX = 86400000;
  } else {
    if (initialXRangeMs) {
      const span = initialXRangeMs[1] - initialXRangeMs[0];
      const pad = span === 0 ? 1 : span * 0.03;
      minBoundX = initialXRangeMs[0] - pad;
      maxBoundX = initialXRangeMs[1] + pad;
    } else {
      minBoundX = null;
      maxBoundX = null;
    }
    if (minBoundX !== null && maxBoundX !== null) {
      const totalSpanX = maxBoundX - minBoundX;
      minSpanX = totalSpanX >= 100 ? Math.max(1, totalSpanX * 0.05) : Math.max(1e-4, totalSpanX * 0.08);
    } else {
      minSpanX = 1e-4;
    }
  }
  let minBoundY;
  let maxBoundY;
  let minSpanY;
  if (!isDateAxis && initialYRangeNum) {
    const span = initialYRangeNum[1] - initialYRangeNum[0];
    const pad = span === 0 ? 1 : span * 0.05;
    minBoundY = initialYRangeNum[0] - pad;
    maxBoundY = initialYRangeNum[1] + pad;
    const totalSpanY = maxBoundY - minBoundY;
    minSpanY = totalSpanY >= 100 ? Math.max(1, totalSpanY * 0.05) : Math.max(1e-4, totalSpanY * 0.08);
  } else {
    minBoundY = null;
    maxBoundY = null;
    minSpanY = 1e-4;
  }
  const baseAnnotations = Array.isArray(options.baseAnnotations) ? options.baseAnnotations.map(ann => Object.assign({}, ann)) : (Array.isArray(el.layout && el.layout.annotations) ? JSON.parse(JSON.stringify(el.layout.annotations)) : []);
  const state = {
    chartId: chartId,
    isDateAxis: isDateAxis,
    isDualAxis: isDualAxis,
    initialXRangeMs: initialXRangeMs,
    initialYRangeNum: initialYRangeNum,
    initialY2RangeNum: initialY2RangeNum,
    dates: dates,
    seriesY: seriesY,
    seriesY2: seriesY2,
    datesMs: datesMs,
    firstValidMs: firstValidMs,
    lastValidMs: lastValidMs,
    minBoundX: minBoundX,
    maxBoundX: maxBoundX,
    minBoundY: minBoundY,
    maxBoundY: maxBoundY,
    minSpanX: minSpanX,
    minSpanY: minSpanY,
    baseTickvals: Array.isArray(options.baseTickvals) ? options.baseTickvals : [],
    baseTicktext: Array.isArray(options.baseTicktext) ? options.baseTicktext : [],
    baseAnnotations: baseAnnotations,
    initialIsZoomed: !!options.initialIsZoomed,
    isZoomed: !!options.initialIsZoomed,
    isRelayouting: false,
    rafId: null,
    lastMouseDownMs: 0,
    lastMouseDownPos: { x: 0, y: 0 },
    lastDragDelta: 0,
    pendingX: null,
    pendingY: null,
    resetFn: null,
    cleanupFn: null
  };
  state.isZoomed = state.initialIsZoomed;
  updateZoomResetButton(chartId, state.isZoomed);
  function applyRange(xRange, yRange, y2Range, tickvals, ticktext, isZoomedFlag, annotations, forceAutorangeY) {
    state.isRelayouting = true;
    const layout = {};
    if (Array.isArray(xRange) && xRange.length === 2) {
      layout["xaxis.range"] = xRange;
      if (Array.isArray(tickvals) && Array.isArray(ticktext) && tickvals.length > 0 && ticktext.length > 0) {
        layout["xaxis.tickmode"] = "array";
        layout["xaxis.tickvals"] = tickvals;
        layout["xaxis.ticktext"] = ticktext;
      } else if (!isZoomedFlag && state.isDateAxis) {
        layout["xaxis.tickmode"] = "auto";
      }
    }
    if (Array.isArray(yRange) && yRange.length === 2) {
      layout["yaxis.range"] = yRange;
      layout["yaxis.autorange"] = false;
    } else if (forceAutorangeY === true) {
      layout["yaxis.autorange"] = true;
    }
    if (Array.isArray(y2Range) && y2Range.length === 2 && state.isDualAxis) {
      layout["yaxis2.range"] = y2Range;
      layout["yaxis2.autorange"] = false;
    }
    if (Array.isArray(annotations)) {
      layout["annotations"] = annotations;
    }
    const keys = Object.keys(layout);
    if (keys.length === 0) {
      state.isRelayouting = false;
      return Promise.resolve();
    }
    state.isZoomed = isZoomedFlag;
    updateZoomResetButton(chartId, isZoomedFlag);
    return Promise.resolve(window.Plotly.relayout(el, layout));
  }
  function releaseRelayoutAndFlush() {
    state.isRelayouting = false;
    if (state.rafId === null && (state.pendingX != null || state.pendingY != null)) {
      const x = state.pendingX;
      const y = state.pendingY;
      state.pendingX = null;
      state.pendingY = null;
      if (x != null && x.length === 2) {
        updateForRange(x[0], x[1], y && y.length === 2 ? y : undefined);
      }
    }
  }
  function resetZoom() {
    if (state.rafId !== null) {
      cancelAnimationFrame(state.rafId);
      state.rafId = null;
    }
    state.pendingX = null;
    state.pendingY = null;
    state.isRelayouting = true;
    const force = state.initialYRangeNum === null;
    if (state.isDateAxis) {
      setLineTraceModes(el, "lines").then(() => {
        applyRange(state.initialXRangeMs, state.initialYRangeNum, state.initialY2RangeNum, state.baseTickvals, state.baseTicktext, false, state.baseAnnotations, force).finally(releaseRelayoutAndFlush);
      });
    } else {
      applyRange(state.initialXRangeMs, state.initialYRangeNum, state.initialY2RangeNum, null, null, false, state.baseAnnotations, force).finally(releaseRelayoutAndFlush);
    }
    state.isZoomed = false;
    updateZoomResetButton(chartId, false);
  }
  state.resetFn = resetZoom;
  function cleanupFn() {
    el.removeEventListener("wheel", onWheel, { capture: true });
    el.removeEventListener("mousedown", onMouseDown);
    el.removeEventListener("mouseup", onMouseUp);
    detachPlotlyEvent(el, "plotly_relayout", onRelayout);
    detachPlotlyEvent(el, "plotly_restyle", onRestyle);
    detachPlotlyEvent(el, "plotly_doubleclick", onDoubleClick);
    if (state.rafId !== null) {
      cancelAnimationFrame(state.rafId);
      state.rafId = null;
    }
    state.pendingX = null;
    state.pendingY = null;
  }
  state.cleanupFn = cleanupFn;
  chartZoomState.set(chartId, state);
  function onMouseDown(ev) {
    state.lastMouseDownMs = ev.timeStamp;
    state.lastMouseDownPos = { x: ev.clientX, y: ev.clientY };
    state.lastDragDelta = 0;
  }
  function onMouseUp(ev) {
    const dx = Math.abs(ev.clientX - state.lastMouseDownPos.x);
    const dy = Math.abs(ev.clientY - state.lastMouseDownPos.y);
    state.lastDragDelta = Math.max(dx, dy);
  }
  function onRelayout(eventData) {
    if (chartZoomState.get(chartId) !== state || state.isRelayouting) {
      return;
    }
    if (eventData["xaxis.autorange"] === true || (!state.isDateAxis && eventData["yaxis.autorange"] === true)) {
      resetZoom();
      return;
    }
    const pr = parseEventAxisRange(eventData, "xaxis", state.isDateAxis);
    if (!pr) {
      return;
    }
    const [clampedStart, clampedEnd] = clampRange(pr[0], pr[1], state.minBoundX, state.maxBoundX, state.minSpanX);
    if (!state.isDateAxis) {
      const yr = parseEventAxisRange(eventData, "yaxis", false);
      updateForRange(clampedStart, clampedEnd, yr ? yr : undefined);
      return;
    }
    updateForRange(clampedStart, clampedEnd, undefined);
  }
  function onRestyle() {
    if (chartZoomState.get(chartId) !== state || state.isRelayouting || !state.isDateAxis || !state.isZoomed) {
      return;
    }
    const xa = el._fullLayout && el._fullLayout.xaxis ? el._fullLayout.xaxis : (el.layout && el.layout.xaxis ? el.layout.xaxis : null);
    let xrange = xa && xa.range ? xa.range : null;
    if (!xrange || !Array.isArray(xrange) || xrange.length < 2) {
      return;
    }
    const startVal = parseDateMs(xrange[0]);
    const endVal = parseDateMs(xrange[1]);
    if (!Number.isFinite(startVal) || !Number.isFinite(endVal) || endVal <= startVal) {
      return;
    }
    const [clampedStart, clampedEnd] = clampRange(startVal, endVal, state.minBoundX, state.maxBoundX, state.minSpanX);
    updateForRange(clampedStart, clampedEnd, undefined);
  }
  function onDoubleClick() {
    if (chartZoomState.get(chartId) !== state) {
      return;
    }
    resetZoom();
  }
  function onWheel(ev) {
    if (ev.target && ev.target.closest && ev.target.closest(".legend")) {
      return;
    }
    if (!Number.isFinite(state.minBoundX) || !Number.isFinite(state.maxBoundX) || state.maxBoundX <= state.minBoundX) {
      return;
    }
    let dy = ev.deltaY;
    if (ev.deltaMode === 1) {
      dy = dy * 16;
    } else if (ev.deltaMode === 2) {
      dy = dy * 100;
    }
    dy = Math.max(-120, Math.min(120, dy));
    if (Math.abs(dy) < 0.01) {
      return;
    }
    ev.preventDefault();
    ev.stopPropagation();
    const factor = Math.max(0.82, Math.min(1.22, Math.exp(dy * 0.002)));
    let curStart;
    let curEnd;
    if (state.pendingX != null && state.pendingX.length === 2) {
      curStart = state.pendingX[0];
      curEnd = state.pendingX[1];
    } else if (state.isDateAxis) {
      const xa = el._fullLayout && el._fullLayout.xaxis ? el._fullLayout.xaxis : (el.layout && el.layout.xaxis ? el.layout.xaxis : null);
      const r = xa && xa.range ? xa.range : null;
      if (Array.isArray(r) && r.length === 2) {
        curStart = parseDateMs(r[0]);
        curEnd = parseDateMs(r[1]);
      } else if (state.initialXRangeMs) {
        curStart = state.initialXRangeMs[0];
        curEnd = state.initialXRangeMs[1];
      } else {
        return;
      }
    } else {
      const xa = el._fullLayout && el._fullLayout.xaxis ? el._fullLayout.xaxis : (el.layout && el.layout.xaxis ? el.layout.xaxis : null);
      const r = xa && xa.range ? xa.range : null;
      if (Array.isArray(r) && r.length === 2) {
        curStart = Number(r[0]);
        curEnd = Number(r[1]);
      } else if (state.initialXRangeMs) {
        curStart = state.initialXRangeMs[0];
        curEnd = state.initialXRangeMs[1];
      } else {
        return;
      }
    }
    if (!Number.isFinite(curStart) || !Number.isFinite(curEnd)) {
      return;
    }
    const fullSpan = state.maxBoundX - state.minBoundX;
    const curSpan = curEnd - curStart;
    if (factor > 1 && fullSpan > 0 && curSpan >= fullSpan * 0.999) {
      return;
    }
    const rect = el.getBoundingClientRect();
    const xa = el._fullLayout && el._fullLayout.xaxis ? el._fullLayout.xaxis : (el.layout && el.layout.xaxis ? el.layout.xaxis : null);
    const xOffset = xa && xa._offset != null ? xa._offset : 0;
    const xLength = xa && xa._length != null ? xa._length : rect.width;
    if (!Number.isFinite(xLength) || xLength <= 0) {
      return;
    }
    let xRatio = (ev.clientX - rect.left - xOffset) / xLength;
    xRatio = Math.max(0, Math.min(1, xRatio));
    if (!Number.isFinite(xRatio)) {
      xRatio = 0.5;
    }
    const cursorVal = curStart + xRatio * (curEnd - curStart);
    const nextSpan = (curEnd - curStart) * factor;
    const rawStart = cursorVal - xRatio * nextSpan;
    const rawEnd = rawStart + nextSpan;
    const [nextStart, nextEnd] = clampRange(rawStart, rawEnd, state.minBoundX, state.maxBoundX, state.minSpanX);
    let curYStart;
    let curYEnd;
    if (!state.isDateAxis && state.minBoundY != null && state.maxBoundY != null) {
      if (state.pendingY != null && state.pendingY.length === 2) {
        curYStart = state.pendingY[0];
        curYEnd = state.pendingY[1];
      } else {
        const ya = el._fullLayout && el._fullLayout.yaxis ? el._fullLayout.yaxis : (el.layout && el.layout.yaxis ? el.layout.yaxis : null);
        const yOffset = ya && ya._offset != null ? ya._offset : 0;
        const yLength = ya && ya._length != null ? ya._length : rect.height;
        if (!Number.isFinite(yLength) || yLength <= 0) {
          return;
        }
        let yRatio = 1 - (ev.clientY - rect.top - yOffset) / yLength;
        yRatio = Math.max(0, Math.min(1, yRatio));
        if (!Number.isFinite(yRatio)) {
          yRatio = 0.5;
        }
        const yr = ya && ya.range ? ya.range : (el.layout && el.layout.yaxis && el.layout.yaxis.range ? el.layout.yaxis.range : null);
        if (Array.isArray(yr) && yr.length === 2) {
          curYStart = Number(yr[0]);
          curYEnd = Number(yr[1]);
        } else if (state.initialYRangeNum) {
          curYStart = state.initialYRangeNum[0];
          curYEnd = state.initialYRangeNum[1];
        } else {
          curYStart = curStart;
          curYEnd = curEnd;
        }
        if (!Number.isFinite(curYStart) || !Number.isFinite(curYEnd)) {
          curYStart = curStart;
          curYEnd = curEnd;
        }
        const cursorYVal = curYStart + yRatio * (curYEnd - curYStart);
        const ySpan = (curYEnd - curYStart) * factor;
        const rawYStart = cursorYVal - yRatio * ySpan;
        const rawYEnd = rawYStart + ySpan;
        const [nextYStart, nextYEnd] = clampRange(rawYStart, rawYEnd, state.minBoundY, state.maxBoundY, state.minSpanY);
        state.pendingX = [nextStart, nextEnd];
        state.pendingY = [nextYStart, nextYEnd];
      }
    } else {
      state.pendingX = [nextStart, nextEnd];
      state.pendingY = null;
    }
    if (state.rafId !== null) {
      cancelAnimationFrame(state.rafId);
    }
    state.rafId = requestAnimationFrame(() => {
      if (state.isRelayouting === true) {
        state.rafId = null;
        return;
      }
      state.rafId = null;
      if (chartZoomState.get(chartId) !== state) {
        return;
      }
      updateForRange(state.pendingX[0], state.pendingX[1], state.pendingY ? state.pendingY : undefined);
      state.pendingX = null;
      state.pendingY = null;
    });
  }
  function updateForRange(startVal, endVal, explicitYRange, explicitY2Range) {
    if (state.isDateAxis) {
      if (state.maxBoundX <= state.minBoundX) {
        const ix = state.initialXRangeMs;
        if (ix) {
          startVal = ix[0];
          endVal = ix[1];
        }
      }
      let isZoomedFlag;
      if (state.initialXRangeMs) {
        isZoomedFlag = !(Math.abs(startVal - state.initialXRangeMs[0]) < 3600000 && Math.abs(endVal - state.initialXRangeMs[1]) < 3600000);
      } else {
        isZoomedFlag = true;
      }
      let ticks;
      let targetMode;
      if (!isZoomedFlag) {
        ticks = { tickvals: state.baseTickvals, ticktext: state.baseTicktext };
        targetMode = "lines";
      } else {
        ticks = buildAdaptiveDateTicks(startVal, endVal, 8);
        targetMode = "lines";
      }
      const visibleFlags = getVisibleLineFlags(el, state);
      const yFlags = state.isDualAxis ? visibleFlags[0] : visibleFlags;
      const y2Flags = state.isDualAxis ? visibleFlags[1] : null;
      const visibleY = computeVisibleYRange(state.seriesY, state.datesMs, startVal, endVal, 0.14, yFlags);
      const visibleY2 = state.isDualAxis ? computeVisibleYRange(state.seriesY2, state.datesMs, startVal, endVal, 0.14, y2Flags) : null;
      const nextAnnotations = buildAnnotationsForRange(state.baseAnnotations, isZoomedFlag, visibleY, visibleY2);
      let applyY = visibleY;
      let applyY2 = visibleY2;
      let applyAnn = nextAnnotations;
      let force = false;
      if (!isZoomedFlag) {
        applyY = state.initialYRangeNum;
        applyY2 = state.initialY2RangeNum;
        applyAnn = state.baseAnnotations;
        force = state.initialYRangeNum === null;
      }
      state.isRelayouting = true;
      setLineTraceModes(el, targetMode).then(() => {
        applyRange([startVal, endVal], applyY, applyY2, ticks.tickvals, ticks.ticktext, isZoomedFlag, applyAnn, force).finally(releaseRelayoutAndFlush);
      });
    } else {
      const tolX = Math.max(1e-6, (state.maxBoundX - state.minBoundX) * 0.005);
      const tolY = Math.max(1e-6, (state.maxBoundY - state.minBoundY) * 0.005);
      let isZoomedFlag;
      if (state.initialXRangeMs && state.initialYRangeNum) {
        isZoomedFlag = Math.abs(startVal - state.initialXRangeMs[0]) > tolX || Math.abs(endVal - state.initialXRangeMs[1]) > tolX || (explicitYRange && (Math.abs(explicitYRange[0] - state.initialYRangeNum[0]) > tolY || Math.abs(explicitYRange[1] - state.initialYRangeNum[1]) > tolY));
      } else {
        isZoomedFlag = true;
      }
      let activeYRange = explicitYRange;
      if (activeYRange === undefined) {
        const ya = el._fullLayout && el._fullLayout.yaxis ? el._fullLayout.yaxis : (el.layout && el.layout.yaxis ? el.layout.yaxis : null);
        const yr = ya && ya.range ? ya.range : null;
        if (Array.isArray(yr) && yr.length === 2) {
          const y0 = Number(yr[0]);
          const y1 = Number(yr[1]);
          if (Number.isFinite(y0) && Number.isFinite(y1) && y1 > y0) {
            activeYRange = [y0, y1];
          }
        }
      }
      state.isRelayouting = true;
      applyRange([startVal, endVal], activeYRange, explicitY2Range, null, null, isZoomedFlag, state.baseAnnotations, false).finally(releaseRelayoutAndFlush);
    }
  }
  el.addEventListener("mousedown", onMouseDown);
  el.addEventListener("mouseup", onMouseUp);
  el.on("plotly_relayout", onRelayout);
  el.on("plotly_restyle", onRestyle);
  el.on("plotly_doubleclick", onDoubleClick);
  el.addEventListener("wheel", onWheel, { passive: false, capture: true });

  let pinchStartDist = null;
  let pinchStartRange = null;
  function touchDist(t) {
    const dx = t[0].clientX - t[1].clientX;
    const dy = t[0].clientY - t[1].clientY;
    return Math.hypot(dx, dy);
  }
  el.addEventListener("touchstart", (e) => {
    if (e.touches.length === 2) {
      pinchStartDist = touchDist(e.touches);
      const xa = el._fullLayout && el._fullLayout.xaxis;
      pinchStartRange = xa && Array.isArray(xa.range) ? [xa.range[0], xa.range[1]] : null;
    }
  }, { passive: true });
  el.addEventListener("touchmove", (e) => {
    if (e.touches.length !== 2 || !pinchStartDist || !pinchStartRange) return;
    e.preventDefault();
    const dist = touchDist(e.touches);
    if (!Number.isFinite(dist) || dist <= 0) return;
    const scale = dist / pinchStartDist;
    const center = (pinchStartRange[0] + pinchStartRange[1]) / 2;
    const half = ((pinchStartRange[1] - pinchStartRange[0]) / 2) / scale;
    let start = center - half;
    let end = center + half;
    if (state.isDateAxis && Number.isFinite(state.minBoundX) && Number.isFinite(state.maxBoundX)) {
      start = Math.max(state.minBoundX, start);
      end = Math.min(state.maxBoundX, end);
    }
    if (end > start) updateForRange(start, end);
  }, { passive: false });
  el.addEventListener("touchend", () => {
    pinchStartDist = null;
    pinchStartRange = null;
  });
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
}
function resetChartZoom(chartId) {
  const state = chartZoomState.get(chartId);
  if (state && typeof state.resetFn === "function") {
    state.resetFn();
  }
}
function shouldSuppressChartModalClick(chartId) {
  const state = chartZoomState.get(chartId);
  if (!state) return false;
  if (state.lastDragEndMs > 0 && (performance.now() - state.lastDragEndMs) <= ZOOM_CLICK_SUPPRESS_WINDOW_MS) {
    return true;
  }
<<<<<<< HEAD
  return false;
}
=======
  return !!(state.lastDragDelta > ZOOM_DRAG_THRESHOLD_PX);
}
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
