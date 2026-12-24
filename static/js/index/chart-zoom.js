const ZOOM_MONTHS_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"];
const chartZoomState = new Map();
const ZOOM_RESET_BUTTONS = {
  "chart-overview-main": "btn-reset-zoom-main",
  "chart-normalized": "btn-reset-zoom-norm",
  "chart-scatter": "btn-reset-zoom-scatter",
  "fullscreen-chart-canvas": "btn-reset-zoom-modal"
};
const ZOOM_DRAG_THRESHOLD_PX = 4;

function formatDateIdFromMs(ms) {
  const d = new Date(ms);
  const day = String(d.getUTCDate()).padStart(2, "0");
  const month = ZOOM_MONTHS_ID[d.getUTCMonth()];
  const year = d.getUTCFullYear();
  return day + " " + month + " " + year;
}

function parseDateMs(value) {
  if (value instanceof Date) {
    const t = value.getTime();
    return Number.isFinite(t) ? t : null;
  }
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : null;
  }
  if (typeof value === "string") {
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
  if (!Number.isFinite(minVal) || !Number.isFinite(maxVal)) {
    return null;
  }
  if (minVal === maxVal) {
    const delta = Math.abs(maxVal) * 0.05 || 1;
    return [minVal - delta, maxVal + delta];
  }
  const pad = (maxVal - minVal) * (padRatio == null ? 0.14 : padRatio);
  return [minVal - pad, maxVal + pad];
}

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

function updateZoomResetButton(chartId, isZoomed) {
  const btnId = ZOOM_RESET_BUTTONS[chartId];
  if (!btnId) {
    return;
  }
  const btn = document.getElementById(btnId);
  if (!btn) {
    return;
  }
  if (isZoomed) {
    btn.classList.remove("hidden");
  } else {
    btn.classList.add("hidden");
  }
}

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

function attachScrollZoom(chartId, options) {
  const el = document.getElementById(chartId);
  if (!el || !window.Plotly) {
    return;
  }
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
}

function resetChartZoom(chartId) {
  const state = chartZoomState.get(chartId);
  if (state && state.resetFn) {
    state.resetFn();
  }
}

function shouldSuppressChartModalClick(chartId) {
  const state = chartZoomState.get(chartId);
  if (!state) {
    return false;
  }
  return !!(state.lastDragDelta > ZOOM_DRAG_THRESHOLD_PX);
}
