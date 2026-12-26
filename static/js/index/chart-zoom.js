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
function parseDateMs(value) {
  if (value instanceof Date) {
    const t = value.getTime();
    return Number.isFinite(t) ? t : null;
  }
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : null;
  }
  if (typeof value === "string") {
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
  if (!Number.isFinite(minVal) || !Number.isFinite(maxVal)) {
    return [0, 1];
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
  return false;
}