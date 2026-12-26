const INDEX100_COLORS = [
  "#2D3436",
  "#D63031",
  "#00B894",
  "#E17055",
  "#6C5CE7",
  "#B2BEC3",
  "#FD79A8",
  "#FDCB6E",
  "#81ECEC",
  "#74B9FF",
];
const INDEX100_DASH_PATTERNS = [
  "solid",
  "dash",
  "dot",
  "dashdot",
  "longdash",
  "longdashdot",
];
const INDEX100_MARKER_SYMBOLS = [
  "circle",
  "square",
  "diamond",
  "cross",
  "x",
  "triangle-up",
];
function fmtIndex100Pct(val, decimals = 2) {
  const n = Number(val);
  if (!Number.isFinite(n)) return "0,00%";
  const absTxt = Math.abs(n).toFixed(decimals).replace(".", ",");
  const sign = n > 0 ? "+" : n < 0 ? "\u2212" : "";
  return sign + absTxt + "%";
}
function fmtIndex100Value(val) {
  const n = Number(val);
  if (!Number.isFinite(n)) return "";
  return n.toLocaleString("id-ID", {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  });
}
function computeDynamicYRange(allValues, padRatio = 0.02) {
  const allFlat = [];
  for (const vals of allValues) {
    if (Array.isArray(vals)) {
      for (const v of vals) {
        if (Number.isFinite(v)) allFlat.push(v);
      }
    }
  }
  if (allFlat.length === 0) {
    return [0, 100];
  }
  const dataMin = Math.min(...allFlat);
  const dataMax = Math.max(...allFlat);
  const span = dataMax - dataMin;
  if (span === 0) {
    const center = dataMin;
    return [center - 10, center + 10];
  }
  const pad = span * padRatio;
  let lo = parseFloat((dataMin - pad).toFixed(2));
  let hi = parseFloat((dataMax + pad).toFixed(2));
  // Pastikan baseline 100 selalu terlihat di dalam range y-axis
  if (lo > 100) lo = 100;
  if (hi < 100) hi = 100;
  return [lo, hi];
}
function computeNonOverlappingLabelPositions(items, ySpan, yBounds) {
  if (!items || items.length === 0) return [];
  const gap = Math.max(2, ySpan * 0.02);
  const indexed = items.map((item, idx) => ({
    idx,
    orig: Number(item.lastVal) || 0,
    y: Number(item.lastVal) || 0,
  })).sort((a, b) => a.orig - b.orig);
  for (let i = 1; i < indexed.length; i++) {
    if (indexed[i].y - indexed[i - 1].y < gap) {
      indexed[i].y = indexed[i - 1].y + gap;
    }
  }
  if (indexed.length > 1) {
    const origCenter = indexed.reduce((s, d) => s + d.orig, 0) / indexed.length;
    const newCenter = indexed.reduce((s, d) => s + d.y, 0) / indexed.length;
    const shift = origCenter - newCenter;
    indexed.forEach((d) => {
      d.y += shift;
    });
  }
  const maxDrift = gap * 1.2;
  indexed.forEach((d) => {
    const diff = d.y - d.orig;
    if (Math.abs(diff) > maxDrift) {
      d.y = d.orig + Math.sign(diff) * maxDrift;
    }
  });
  const [lo, hi] = yBounds;
  const effectiveGap = indexed.length > 1 ? Math.min(gap, (hi - lo) / (indexed.length - 1)) : 0;
  for (let i = 0; i < indexed.length; i++) {
    if (indexed[i].y < lo) indexed[i].y = lo;
    if (i > 0 && indexed[i].y - indexed[i - 1].y < effectiveGap) {
      indexed[i].y = indexed[i - 1].y + effectiveGap;
    }
  }
  for (let i = indexed.length - 1; i >= 0; i--) {
    if (indexed[i].y > hi) indexed[i].y = hi;
    if (i < indexed.length - 1 && indexed[i + 1].y - indexed[i].y < effectiveGap) {
      indexed[i].y = indexed[i + 1].y - effectiveGap;
    }
  }
  const out = new Array(items.length);
  indexed.forEach((d) => {
    out[d.idx] = d.y;
  });
  return out;
}
function renderIndex100Chart() {
  const normSeries = Array.isArray(payload && payload.norm_series) ? payload.norm_series : [];
  const normSummary = payload && payload.norm_summary ? payload.norm_summary : null;
  const chartMeta = payload && payload.chart_meta ? payload.chart_meta : null;
  const summaryEl = document.getElementById("norm-summary-text");
  if (summaryEl && normSummary) {
    summaryEl.textContent = normSummary.summary_text || "";
  }
  if (normSeries.length === 0) {
    const emptyMsg = (normSummary && normSummary.empty_reason)
      || (chartMeta && chartMeta.empty_reason)
      || "Tidak ada data perdagangan pada rentang filter ini.";
    renderChartEmptyState("chart-normalized", emptyMsg);
    return;
  }
  const traces = [];
  const labelItems = [];
  let commodityIdx = 0;
  normSeries.forEach((s) => {
    const isKurs = s.is_kurs === true;
    const styleIdx = isKurs ? 0 : commodityIdx++;
    const lineColor = INDEX100_COLORS[styleIdx % INDEX100_COLORS.length];
    const dashStyle = INDEX100_DASH_PATTERNS[styleIdx % INDEX100_DASH_PATTERNS.length];
    const symbolType = INDEX100_MARKER_SYMBOLS[styleIdx % INDEX100_MARKER_SYMBOLS.length];
    const values = Array.isArray(s.values) ? s.values : [];
    const dates = Array.isArray(s.dates) ? s.dates : [];
    const lastDate = s.last_date || (dates.length > 0 ? dates[dates.length - 1] : null);
    const lastVal = typeof s.last_val === "number" ? s.last_val : (values.length > 0 ? values[values.length - 1] : null);
    const rawValues = Array.isArray(s.raw_values) ? s.raw_values : null;
    const baseRaw = rawValues && rawValues.length > 0 && Number(rawValues[0]) > 0 ? Number(rawValues[0]) : null;
    const customDataArray = values.map((v, i) => {
      const raw = rawValues != null && rawValues[i] != null && Number.isFinite(Number(rawValues[i]))
        ? Number(rawValues[i])
        : null;
      const d = baseRaw !== null && raw !== null ? ((raw / baseRaw) - 1) * 100 : (Number(v) - 100);
      const absTxt = Math.abs(d).toLocaleString("id-ID", {
        minimumFractionDigits: 1,
        maximumFractionDigits: 1,
      });
      const deltaStr = d > 0 ? "+" + absTxt + "%" : (d < 0 ? "-" + absTxt + "%" : "0,0%");
      return [deltaStr, raw];
    });
    const rawLabel = isKurs
      ? "Kurs: Rp %{customdata[1]:,.2f}"
      : "Harga: Rp %{customdata[1]:,.0f}";
    traces.push({
      x: dates,
      y: values,
      customdata: customDataArray,
      name: s.name,
      legendgroup: s.name,
      type: "scatter",
      mode: "lines+markers",
      cliponaxis: false,
      line: {
        color: lineColor,
        width: isKurs ? 2.5 : 2.2,
        dash: dashStyle,
        shape: "linear",
      },
      marker: {
        size: 5,
        symbol: symbolType,
        color: lineColor,
        line: { color: "#FFFFFF", width: 1 },
      },
      hovertemplate: rawValues != null
        ? "<b>%{fullData.name}</b><br>Tanggal: %{x|%d/%m/%Y}<br>Indeks: %{y:,.1f} (%{customdata[0]})<br>" + rawLabel + "<extra></extra>"
        : "<b>%{fullData.name}</b><br>Tanggal: %{x|%d/%m/%Y}<br>Indeks: %{y:,.1f} (%{customdata[0]})<extra></extra>",
    });
    if (lastDate !== null && lastVal !== null) {
      labelItems.push({
        lastVal,
        color: lineColor,
        text: fmtIndex100Value(lastVal) + " (" + fmtIndex100Pct(s.delta_pct || (lastVal - 100)) + ")",
      });
    }
  });
  const lineTraces = traces.filter((t) => Array.isArray(t.y) && t.mode === "lines+markers");
  const allValues = lineTraces.map((t) => t.y);
  const yRange = computeDynamicYRange(allValues, 0.02);
  const ySpan = Math.max(10, yRange[1] - yRange[0]);
  const labelPad = Math.max(3, ySpan * 0.04);
  const nudgedYs = computeNonOverlappingLabelPositions(
    labelItems,
    ySpan,
    [yRange[0] + labelPad, yRange[1] - labelPad]
  );
  const annotations = [];
  labelItems.forEach((item, idx) => {
    const labelY = nudgedYs[idx];
    const shifted = Math.abs(labelY - item.lastVal) > ySpan * 0.015;
    annotations.push({
      xref: "paper",
      x: 1.02,
      xanchor: "left",
      yref: "y",
      y: labelY,
      axref: "paper",
      ax: 1.0,
      ayref: "y",
      ay: item.lastVal,
      text: item.text,
      showarrow: shifted,
      arrowhead: 2,
      arrowsize: 0.8,
      arrowwidth: 1,
      arrowcolor: item.color,
      font: { family: "Plus Jakarta Sans, Inter, sans-serif", size: 10, color: item.color },
      bgcolor: "rgba(255,255,255,0.85)",
      bordercolor: item.color,
      borderwidth: 1,
      borderpad: 2,
    });
  });
  const normXaxis = {
    type: "date",
    showgrid: true,
    gridcolor: "#F1F5F9",
    zeroline: false,
    hoverformat: "%d/%m/%Y",
    tickfont: { size: 10, color: "#64748B" },
    minallowed: payload.dual_axis && payload.dual_axis.axis_start ? payload.dual_axis.axis_start : null,
    maxallowed: payload.dual_axis && payload.dual_axis.axis_end ? payload.dual_axis.axis_end : null,
  };
  if (payload.dual_axis && payload.dual_axis.axis_start && payload.dual_axis.axis_end) {
    normXaxis.range = [payload.dual_axis.axis_start, payload.dual_axis.axis_end];
    normXaxis.autorange = false;
  }
  if (
    payload.dual_axis
    && Array.isArray(payload.dual_axis.x_tickvals)
    && Array.isArray(payload.dual_axis.x_ticktext)
  ) {
    normXaxis.tickmode = "array";
    normXaxis.tickvals = payload.dual_axis.x_tickvals;
    normXaxis.ticktext = payload.dual_axis.x_ticktext;
  } else {
    normXaxis.nticks = 6;
  }
  const normLayout = {
    margin: { t: 30, r: 140, b: 50, l: 50 },
    paper_bgcolor: "#FFFFFF",
    plot_bgcolor: "#FFFFFF",
    font: { family: "Plus Jakarta Sans, Inter, sans-serif", size: 11, color: "#2D3436" },
    separators: ",.",
    dragmode: "pan",
    hovermode: "x unified",
    hoverlabel: {
      bgcolor: "#FFFFFF",
      bordercolor: "#CBD5E1",
      font: { family: "Plus Jakarta Sans, Inter, sans-serif", size: 11, color: "#2D3436" },
    },
    showlegend: true,
    legend: {
      orientation: "h",
      y: -0.18,
      x: 0.5,
      xanchor: "center",
      font: { size: 11, color: "#2D3436" },
      bgcolor: "rgba(255,255,255,0)",
      bordercolor: "rgba(255,255,255,0)",
      itemclick: "toggle",
      itemdoubleclick: "toggleothers",
      itemsizing: "constant",
      itemwidth: 25,
    },
    shapes: [
      {
        type: "line",
        xref: "paper",
        x0: 0,
        x1: 1,
        yref: "y",
        y0: 100,
        y1: 100,
        line: { color: "#94A3B8", width: 1.5, dash: "dot" },
      },
    ],
    annotations,
    xaxis: {
      ...normXaxis,
      showgrid: true,
      gridcolor: "#F1F5F9",
    },
    yaxis: {
      range: yRange,
      autorange: false,
      showgrid: true,
      gridcolor: "#F1F5F9",
      zeroline: false,
      tickformat: ",.0f",
      tickfont: { size: 10, color: "#64748B" },
      title: {
        text: "Indeks (Awal = 100)",
        font: { size: 11, color: "#64748B" },
      },
    },
  };
  const normCfg = {
    responsive: true,
    displayModeBar: false,
    scrollZoom: false,
    doubleClick: false,
  };
  const chartEl = document.getElementById("chart-normalized");
  if (!chartEl) return;
  Plotly.newPlot("chart-normalized", traces, normLayout, normCfg).then(() => {
    const normSeriesYList = lineTraces.map((t) => ({ dates: t.x, values: t.y }));
    const normDates = normSeriesYList.length > 0 ? normSeriesYList[0].dates : [];
    if (typeof attachScrollZoom === "function") {
      attachScrollZoom("chart-normalized", {
        isDateAxis: true,
        isDualAxis: false,
        initialXRange: payload.dual_axis && payload.dual_axis.axis_start && payload.dual_axis.axis_end
          ? [payload.dual_axis.axis_start, payload.dual_axis.axis_end]
          : null,
        initialYRange: yRange,
        dates: normDates,
        seriesYList: normSeriesYList,
        seriesY2List: [],
        baseTickvals: payload.dual_axis && Array.isArray(payload.dual_axis.x_tickvals)
          ? payload.dual_axis.x_tickvals
          : [],
        baseTicktext: payload.dual_axis && Array.isArray(payload.dual_axis.x_ticktext)
          ? payload.dual_axis.x_ticktext
          : [],
      });
    }
  });
  chartEl.setAttribute("data-initialized", "true");
}
function renderChartEmptyState(elId, message) {
  const el = document.getElementById(elId);
  if (!el) return;
  if (el.data && typeof Plotly !== "undefined") {
    Plotly.purge(el);
  }
  while (el.firstChild) {
    el.removeChild(el.firstChild);
  }
  const box = document.createElement("div");
  box.className = "h-full flex items-center justify-center text-xs font-medium text-slate-500 text-center px-4";
  box.textContent = message || "Tidak ada data untuk ditampilkan.";
  el.appendChild(box);
}
if (typeof payload !== "undefined") {
  renderIndex100Chart();
}
