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
  const day = String(d.getDate()).padStart(2, "0");
  const month = ZOOM_MONTHS_ID[d.getMonth()];
  const year = d.getFullYear();
  return day + " " + month + " " + year;
}

function parseDateMs(value) {
  if (value instanceof Date) {
    return value.getTime();
  }
  if (typeof value === "number") {
    return value;
  }
  if (typeof value === "string") {
    return new Date(value).getTime();
  }
  return null;
}

function formatSignedPctZoom(val, decimals) {
  const n = Number(val);
  if (!Number.isFinite(n)) {
    return "0";
  }
  const sign = n > 0 ? "+" : n < 0 ? "\u2212" : "";
  const abs = Math.abs(n).toFixed(decimals == null ? 2 : decimals);
  return sign + abs;
}

function buildAdaptiveDateTicks(startMs, endMs, maxTicks) {
  const start = new Date(startMs);
  const end = new Date(endMs);
  const spanDays = (end - start) / (1000 * 60 * 60 * 24);
  const ticks = [];
  const texts = [];
  if (spanDays > 1000) {
    let y = start.getFullYear();
    let cursor = new Date(Date.UTC(y, 0, 1));
    if (cursor < start) {
      y += 1;
      cursor = new Date(Date.UTC(y, 0, 1));
    }
    while (cursor <= end) {
      ticks.push(cursor.getTime());
      texts.push("01 Jan " + cursor.getFullYear());
      y += 1;
      cursor = new Date(Date.UTC(y, 0, 1));
    }
    if (ticks.length === 0 || ticks[ticks.length - 1] < end) {
      ticks.push(end);
      texts.push(formatDateIdFromMs(end));
    }
    if (ticks.length > maxTicks) {
      const step = Math.ceil(ticks.length / maxTicks);
      const sampled = [];
      for (let i = 0; i < ticks.length; i += step) {
        sampled.push({ t: ticks[i], x: texts[i] });
      }
      if (sampled[sampled.length - 1].t !== end) {
        sampled.push({ t: end, x: formatDateIdFromMs(end) });
      }
      return { tickvals: sampled.map(s => s.t), ticktext: sampled.map(s => s.x) };
    }
    return { tickvals: ticks, ticktext: texts };
  }
  if (spanDays > 180) {
    let cursor = new Date(Date.UTC(start.getFullYear(), Math.floor(start.getMonth() / 3) * 3, 1));
    if (cursor < start) {
      cursor.setMonth(cursor.getMonth() + 3);
    }
    while (cursor <= end) {
      ticks.push(cursor.getTime());
      texts.push(ZOOM_MONTHS_ID[cursor.getMonth()] + " " + cursor.getFullYear());
      cursor.setMonth(cursor.getMonth() + 3);
    }
    if (ticks.length > maxTicks) {
      const step = Math.ceil(ticks.length / maxTicks);
      const sampled = [];
      for (let i = 0; i < ticks.length; i += step) {
        sampled.push({ t: ticks[i], x: texts[i] });
      }
      return { tickvals: sampled.map(s => s.t), ticktext: sampled.map(s => s.x) };
    }
    return { tickvals: ticks, ticktext: texts };
  }
  if (spanDays > 45) {
    const stepDays = spanDays > 90 ? 14 : 7;
    let cursor = new Date(start.getTime());
    cursor.setDate(cursor.getDate() - cursor.getDay());
    while (cursor <= end) {
      ticks.push(cursor.getTime());
      texts.push(String(cursor.getDate()).padStart(2, "0") + " " + ZOOM_MONTHS_ID[cursor.getMonth()] + (spanDays > 180 ? " " + cursor.getFullYear() : ""));
      cursor.setDate(cursor.getDate() + stepDays);
    }
    if (ticks.length > maxTicks) {
      const step = Math.ceil(ticks.length / maxTicks);
      const sampled = [];
      for (let i = 0; i < ticks.length; i += step) {
        sampled.push({ t: ticks[i], x: texts[i] });
      }
      return { tickvals: sampled.map(s => s.t), ticktext: sampled.map(s => s.x) };
    }
    return { tickvals: ticks, ticktext: texts };
  }
  let cursor = new Date(start.getTime());
  while (cursor <= end) {
    ticks.push(cursor.getTime());
    texts.push(String(cursor.getDate()).padStart(2, "0") + " " + ZOOM_MONTHS_ID[cursor.getMonth()] + " " + cursor.getFullYear());
    cursor.setDate(cursor.getDate() + 1);
  }
  if (ticks.length > maxTicks) {
    const step = Math.ceil(ticks.length / maxTicks);
    const sampled = [];
    for (let i = 0; i < ticks.length; i += step) {
      sampled.push({ t: ticks[i], x: texts[i] });
    }
    return { tickvals: sampled.map(s => s.t), ticktext: sampled.map(s => s.x) };
  }
  return { tickvals: ticks, ticktext: texts };
}

function computeVisibleYRange(seriesArrays, datesMs, startMs, endMs, padRatio) {
  let minVal = Infinity;
  let maxVal = -Infinity;
  for (let i = 0; i < datesMs.length; i++) {
    const d = datesMs[i];
    if (d < startMs || d > endMs) {
      continue;
    }
    for (let s = 0; s < seriesArrays.length; s++) {
      const v = Number(seriesArrays[s][i]);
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
    return [0, 1];
  }
  if (minVal === maxVal) {
    const delta = Math.abs(maxVal) * 0.05 || 1;
    return [minVal - delta, maxVal + delta];
  }
  const pad = (maxVal - minVal) * (padRatio == null ? 0.14 : padRatio);
  return [minVal - pad, maxVal + pad];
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

function attachScrollZoom(chartId, options) {
  const el = document.getElementById(chartId);
  if (!el || !window.Plotly) {
    return;
  }
  const state = {
    chartId: chartId,
    isDateAxis: !!options.isDateAxis,
    isDualAxis: !!options.isDualAxis,
    initialXRange: options.initialXRange ? [options.initialXRange[0], options.initialXRange[1]] : null,
    initialYRange: options.initialYRange ? [options.initialYRange[0], options.initialYRange[1]] : null,
    initialY2Range: options.initialY2Range ? [options.initialY2Range[0], options.initialY2Range[1]] : null,
    dates: options.dates || [],
    seriesY: options.seriesY || [],
    seriesY2: options.seriesY2 || [],
    baseTickvals: options.baseTickvals || [],
    baseTicktext: options.baseTicktext || [],
    isZoomed: false,
    isRelayouting: false,
    lastMouseDownMs: 0,
    lastMouseDownPos: { x: 0, y: 0 },
    lastDragDelta: 0,
    resetFn: null
  };
  const datesMs = state.dates.map(parseDateMs);
  function applyRange(xRange, yRange, y2Range, tickvals, ticktext, isZoomedFlag) {
    state.isRelayouting = true;
    const layout = {};
    if (xRange) {
      layout.xaxis = { range: xRange };
      if (tickvals && ticktext) {
        layout.xaxis.tickmode = "array";
        layout.xaxis.tickvals = tickvals;
        layout.xaxis.ticktext = ticktext;
      }
    }
    if (yRange) {
      layout.yaxis = { range: yRange };
    }
    if (y2Range && state.isDualAxis) {
      layout.yaxis2 = { range: y2Range };
    }
    window.Plotly.relayout(el, layout).then(() => {
      state.isRelayouting = false;
    });
    state.isZoomed = isZoomedFlag;
    updateZoomResetButton(chartId, isZoomedFlag);
  }
  function resetZoom() {
    if (!state.initialXRange) {
      return;
    }
    const ticks = buildAdaptiveDateTicks(parseDateMs(state.initialXRange[0]), parseDateMs(state.initialXRange[1]), 8);
    applyRange(state.initialXRange, state.initialYRange, state.initialY2Range, ticks.tickvals, ticks.ticktext, false);
  }
  state.resetFn = resetZoom;
  chartZoomState.set(chartId, state);
  el.addEventListener("mousedown", (ev) => {
    state.lastMouseDownMs = ev.timeStamp;
    state.lastMouseDownPos = { x: ev.clientX, y: ev.clientY };
  });
  el.addEventListener("mouseup", (ev) => {
    const dx = Math.abs(ev.clientX - state.lastMouseDownPos.x);
    const dy = Math.abs(ev.clientY - state.lastMouseDownPos.y);
    state.lastDragDelta = Math.max(dx, dy);
  });
  el.on("plotly_relayout", (eventData) => {
    if (state.isRelayouting) {
      return;
    }
    const xrange = eventData["xaxis.range"] || eventData["xaxis.autorange"];
    if (!xrange || !Array.isArray(xrange)) {
      return;
    }
    const startMs = parseDateMs(xrange[0]);
    const endMs = parseDateMs(xrange[1]);
    if (!startMs || !endMs || endMs <= startMs) {
      return;
    }
    const isSmallWindow = (endMs - startMs) / (1000 * 60 * 60 * 24) <= 45;
    let newMode = "lines";
    const zoomLineCharts = ["chart-overview-main", "chart-normalized", "fullscreen-chart-canvas"];
    if (state.isDateAxis && isSmallWindow && zoomLineCharts.includes(chartId)) {
      newMode = "lines+markers";
    }
    const ticks = buildAdaptiveDateTicks(startMs, endMs, 8);
    const yRanges = [];
    if (state.seriesY && state.seriesY.length > 0) {
      yRanges.push(computeVisibleYRange([state.seriesY], datesMs, startMs, endMs, 0.14));
    }
    if (state.isDualAxis && state.seriesY2 && state.seriesY2.length > 0) {
      yRanges.push(computeVisibleYRange([state.seriesY2], datesMs, startMs, endMs, 0.14));
    }
    const isZoomedFlag = !(Math.abs(startMs - parseDateMs(state.initialXRange[0])) < 1 && Math.abs(endMs - parseDateMs(state.initialXRange[1])) < 1);
    if (newMode === "lines+markers") {
      const traceCount = window.Plotly.d3.select(el).selectAll(".trace").nodes().length;
      const update = {};
      for (let i = 0; i < traceCount; i++) {
        update["trace " + i + ".mode"] = newMode;
      }
      window.Plotly.restyle(el, update).then(() => {
        applyRange(xrange, yRanges[0], yRanges[1] || null, ticks.tickvals, ticks.ticktext, isZoomedFlag);
      });
    } else {
      applyRange(xrange, yRanges[0], yRanges[1] || null, ticks.tickvals, ticks.ticktext, isZoomedFlag);
    }
  });
  el.on("plotly_doubleclick", () => {
    resetZoom();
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