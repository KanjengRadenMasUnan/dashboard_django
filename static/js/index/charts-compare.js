function renderChartEmptyState(elId, message) {
  const el = document.getElementById(elId);
  if (!el) return;
  if (el.data) Plotly.purge(el);
  while (el.firstChild) {
    el.removeChild(el.firstChild);
  }
  const box = document.createElement("div");
  box.className = "h-full flex items-center justify-center text-xs font-medium text-slate-500 text-center px-4";
  box.textContent = message || "Tidak ada data untuk ditampilkan.";
  el.appendChild(box);
}
function setOptionalText(elId, text) {
  const el = document.getElementById(elId);
  if (!el) return;
  el.textContent = text || "";
}
function computeNudgedLabelPositions(items, minGap, yBounds) {
  if (!Array.isArray(items) || items.length === 0) return [];
  const gap = Math.max(0.5, Number(minGap) || 2);
  const indexed = items.map((item, idx) => ({
    idx,
    orig: Number(item.lastVal) || 0,
    y: Number(item.lastVal) || 0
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
  const maxDrift = gap * 2.5;
  indexed.forEach((d) => {
    const diff = d.y - d.orig;
    if (Math.abs(diff) > maxDrift) {
      d.y = d.orig + Math.sign(diff) * maxDrift;
    }
  });
  if (Array.isArray(yBounds) && yBounds.length === 2 && Number.isFinite(yBounds[0]) && Number.isFinite(yBounds[1])) {
    const lo = yBounds[0];
    const hi = yBounds[1];
    const maxSpan = hi - lo;
    const effectiveGap = indexed.length > 1 ? Math.min(gap, maxSpan / (indexed.length - 1)) : 0;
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
  }
  const out = new Array(items.length);
  indexed.forEach((d) => {
    out[d.idx] = d.y;
  });
  return out;
}
function formatNormDeltaText(lastVal, deltaPctFmt) {
  const valTxt = Number(lastVal).toLocaleString("id-ID", {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1
  });
  let deltaTxt = deltaPctFmt;
  if (!deltaTxt) {
    const delta = Number(lastVal) - 100;
    const absTxt = Math.abs(delta).toLocaleString("id-ID", {
      minimumFractionDigits: 1,
      maximumFractionDigits: 1
    });
    deltaTxt = delta > 0 ? "+" + absTxt : (delta < 0 ? "-" + absTxt : "0,0");
  }
  return valTxt + " (" + deltaTxt + "%)";
}
function formatSignedPctId(val, decimals) {
  const num = Number(val);
  if (!Number.isFinite(num) || Math.abs(num) < 1e-9) {
    return (0).toLocaleString("id-ID", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals
    }) + "%";
  }
  const absTxt = Math.abs(num).toLocaleString("id-ID", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals
  });
  return (num > 0 ? "+" : "-") + absTxt + "%";
}
function renderYoyChart() {
  const barSeries = payload && Array.isArray(payload.bar_series) ? payload.bar_series : [];
  const yoyMeta = payload && payload.yoy_meta ? payload.yoy_meta : null;
  setOptionalText("yoy-comparison-note", (yoyMeta && yoyMeta.comparison_note) || "");
  setOptionalText("yoy-mode-badge", (yoyMeta && yoyMeta.label) || "");
  if (barSeries.length === 0) {
    const emptyMsg = (yoyMeta && yoyMeta.empty_reason)
      || "Tidak ada tahun pembanding sebelumnya untuk menghitung pertumbuhan YoY pada periode ini.";
    renderChartEmptyState("chart-bar-yoy", emptyMsg);
    return;
  }
  let yMin = 0;
  let yMax = 0;
  const labelsSet = new Set();
  const traces = barSeries.map((s, idx) => {
    const years = Array.isArray(s.years) ? s.years : [];
    const values = Array.isArray(s.values) ? s.values : [];
    years.forEach((lbl) => labelsSet.add(lbl));
    const texts = values.map((v) => {
      const n = Number(v);
      if (Number.isFinite(n)) {
        if (n < yMin) yMin = n;
        if (n > yMax) yMax = n;
      }
      return formatSignedPctId(n, 1);
    });
    return {
      x: years,
      y: values,
      text: texts,
      textposition: "outside",
      cliponaxis: false,
      textfont: { family: "Plus Jakarta Sans, sans-serif", size: 10, color: "#1E293B" },
      name: s.name,
      type: "bar",
      marker: {
        color: okabeItoColors[idx % okabeItoColors.length],
        line: { color: "#FFFFFF", width: 1 }
      },
      hovertemplate: "%{x}<br>Perubahan rata-rata: <b>%{text}</b><extra>%{fullData.name}</extra>"
    };
  });
  const isSinglePeriod = labelsSet.size <= 1;
  const span = Math.max(4, yMax - yMin);
  const pad = span * 0.2;
  const yLow = yMin < 0 ? yMin - pad : Math.min(0, yMin);
  const yHigh = yMax > 0 ? yMax + pad : Math.max(1, yMax + pad * 0.5);
  Plotly.newPlot("chart-bar-yoy", traces, {
    margin: { t: 28, r: 24, b: 60, l: 56 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: sharedFont,
    separators: ",.",
    barmode: "group",
    bargap: isSinglePeriod ? 0.45 : 0.25,
    bargroupgap: isSinglePeriod ? 0.14 : 0.08,
    hoverlabel: floatingTooltip,
    legend: { orientation: "h", y: -0.22, font: { size: 12, color: "#0F172A" } },
    shapes: [
      {
        type: "line",
        xref: "paper",
        x0: 0,
        x1: 1,
        yref: "y",
        y0: 0,
        y1: 0,
        line: { color: "#475569", width: 1.5 }
      }
    ],
    xaxis: { showgrid: false, tickfont: { size: 11, color: "#1E293B" } },
    yaxis: {
      gridcolor: "#E2E8F0",
      zeroline: true,
      zerolinewidth: 1.5,
      zerolinecolor: "#475569",
      ticksuffix: "%",
      range: [yLow, yHigh],
      tickfont: { size: 11, color: "#1E293B" }
    }
  }, { responsive: true, displayModeBar: false, scrollZoom: false, doubleClick: "reset" });
  document.getElementById("chart-bar-yoy")?.setAttribute("data-initialized", "true");
}
const scatterMeta = payload && payload.scatter_meta ? payload.scatter_meta : null;
const defaultScatterMode = (scatterMeta && scatterMeta.default_idr_mode) || "idr";
let currentScatterMode = defaultScatterMode;
function resolveScatterMode(mode) {
  if (mode === "idr" && scatterMeta && scatterMeta.is_multi_commodity) {
    return "idr_index";
  }
  if (mode === "idr" || mode === "idr_index" || mode === "usd" || mode === "return") {
    return mode;
  }
  return defaultScatterMode;
}
function getScatterConfig(effectiveMode) {
  if (effectiveMode === "idr_index") {
    return {
      xTitle: "Kurs USD/IDR (Rp)",
      yTitle: "Indeks Harga (Awal = 100)",
      xFmt: ",.0f",
      yFmt: ",.0f",
      ySuffix: "",
      xSuffix: "",
      hover: "Tanggal: %{customdata}<br>Kurs: Rp %{x:,.2f}<br>Indeks: %{y:,.1f}<extra>%{fullData.name}</extra>"
    };
  }
  if (effectiveMode === "usd") {
    return {
      xTitle: "Kurs USD/IDR (Rp)",
      yTitle: "Harga Global (USD)",
      xFmt: ",.0f",
      yFmt: ",.2f",
      ySuffix: "",
      xSuffix: "",
      hover: "Tanggal: %{customdata}<br>Kurs: Rp %{x:,.2f}<br>Harga: $%{y:,.2f}<extra>%{fullData.name}</extra>"
    };
  }
  if (effectiveMode === "return") {
    return {
      xTitle: "Return Harian Kurs (%)",
      yTitle: "Return Harian Komoditas (%)",
      xFmt: ",.1f",
      yFmt: ",.1f",
      ySuffix: "%",
      xSuffix: "%",
      hover: "Tanggal: %{customdata}<br>Return Kurs: %{x:+,.2f}%<br>Return Komoditas: %{y:+,.2f}%<extra>%{fullData.name}</extra>"
    };
  }
  return {
    xTitle: "Kurs USD/IDR (Rp)",
    yTitle: "Harga Komoditas (Rp)",
    xFmt: ",.0f",
    yFmt: ",.0f",
    ySuffix: "",
    xSuffix: "",
    hover: "Tanggal: %{customdata}<br>Kurs: Rp %{x:,.2f}<br>Harga: Rp %{y:,.0f}<extra>%{fullData.name}</extra>"
  };
}
function updateScatterModeButtons(effectiveMode) {
  const activeKey = effectiveMode === "idr_index" ? "idr" : effectiveMode;
  const map = {
    idr: "btn-scatter-idr",
    usd: "btn-scatter-usd",
    return: "btn-scatter-return"
  };
  Object.keys(map).forEach((k) => {
    const btn = document.getElementById(map[k]);
    if (!btn) return;
    if (k === activeKey) {
      btn.className = "px-2.5 py-0.5 rounded-full bg-white text-[#0F172A] shadow-2xs cursor-pointer";
    } else {
      btn.className = "px-2.5 py-0.5 rounded-full text-slate-600 cursor-pointer";
    }
  });
}
function renderScatterChart(mode) {
  const effectiveMode = resolveScatterMode(mode || currentScatterMode);
  currentScatterMode = effectiveMode;
  updateScatterModeButtons(effectiveMode);
  const scatterSeries = payload && Array.isArray(payload.scatter_series) ? payload.scatter_series : [];
  const chartMeta = payload && payload.chart_meta ? payload.chart_meta : null;
  if (scatterSeries.length === 0) {
    const emptyMsg = (chartMeta && chartMeta.empty_reason)
      || "Tidak ada data untuk menampilkan scatter plot pada rentang ini.";
    renderChartEmptyState("chart-scatter", emptyMsg);
    setOptionalText("scatter-summary-text", "");
    return;
  }
  const mCfg = getScatterConfig(effectiveMode);
  const traces = [];
  const statSummaries = [];
  let hasAnyValidPoint = false;
  let hasRepresentative = false;
  let hasDownsampled = false;
  scatterSeries.forEach((s, idx) => {
    const color = okabeItoColors[idx % okabeItoColors.length];
    const symbol = markerSymbols[idx % markerSymbols.length];
    const rawX = effectiveMode === "return" ? (s.x_ret || []) : (s.x || []);
    const rawY = effectiveMode === "idr_index"
      ? (s.y_index || s.y || [])
      : (effectiveMode === "usd" ? (s.y_usd || []) : (effectiveMode === "return" ? (s.y_ret || []) : (s.y || [])));
    const datesFmt = Array.isArray(s.dates_fmt) ? s.dates_fmt : (Array.isArray(s.dates) ? s.dates : []);
    const xs = [];
    const ys = [];
    const cds = [];
    const len = Math.min(rawX.length, rawY.length);
    for (let i = 0; i < len; i++) {
      const xv = rawX[i];
      const yv = rawY[i];
      if (xv === null || xv === undefined || yv === null || yv === undefined) continue;
      if (!Number.isFinite(Number(xv)) || !Number.isFinite(Number(yv))) continue;
      xs.push(xv);
      ys.push(yv);
      cds.push(datesFmt[i] || "");
    }
    if (xs.length > 0) hasAnyValidPoint = true;
    if (s.is_downsampled) hasDownsampled = true;
    traces.push({
      x: xs,
      y: ys,
      customdata: cds,
      name: s.name,
      legendgroup: s.name,
      mode: "markers",
      type: "scatter",
      marker: {
        color,
        symbol,
        size: 6,
        opacity: 0.78,
        line: { color: "#FFFFFF", width: 0.5 }
      },
      hovertemplate: mCfg.hover
    });
    const st = s.stats && s.stats[effectiveMode];
    if (st && st.is_representative && Array.isArray(st.x_line) && st.x_line.length === 2) {
      hasRepresentative = true;
      traces.push({
        x: st.x_line,
        y: st.y_line,
        name: s.name,
        legendgroup: s.name,
        showlegend: false,
        mode: "lines",
        type: "scatter",
        line: { color, width: 2, dash: "6px,4px" },
        hoverinfo: "skip"
      });
    }
    if (st) {
      statSummaries.push({
        name: s.name,
        rFmt: st.r_fmt || "0,000",
        strength: st.strength || "",
        n: st.n || xs.length,
        isRep: !!st.is_representative
      });
    }
  });
  if (!hasAnyValidPoint) {
    const msg = effectiveMode === "return"
      ? "Minimal dibutuhkan 2 hari perdagangan untuk menghitung return harian pada scatter plot."
      : "Tidak ada titik data valid untuk ditampilkan pada rentang ini.";
    renderChartEmptyState("chart-scatter", msg);
    setOptionalText("scatter-summary-text", msg);
    return;
  }
  let summaryText = "";
  if (!hasRepresentative) {
    summaryText = "Sampel terlalu sedikit (< 5 titik) untuk menarik garis tren linear yang representatif.";
  } else if (statSummaries.length === 1) {
    const st = statSummaries[0];
    summaryText = "r = " + st.rFmt + " (" + st.strength + ") • n = " + st.n + " hari • Garis putus-putus menunjukkan arah tren linear.";
  } else {
    summaryText = statSummaries.map((st) => st.name + ": r = " + st.rFmt).join(" • ");
  }
  if (hasDownsampled) {
    summaryText += " (Titik visual disampel maks. 450; korelasi dihitung dari data penuh.)";
  }
  setOptionalText("scatter-summary-text", summaryText);
  const shapes = [];
  if (effectiveMode === "return") {
    shapes.push(
      {
        type: "line",
        xref: "paper",
        x0: 0,
        x1: 1,
        yref: "y",
        y0: 0,
        y1: 0,
        line: { color: "#94A3B8", width: 1.1, dash: "dot" }
      },
      {
        type: "line",
        xref: "x",
        x0: 0,
        x1: 0,
        yref: "paper",
        y0: 0,
        y1: 1,
        line: { color: "#94A3B8", width: 1.1, dash: "dot" }
      }
    );
  }
  const scatterXBounds = computeNumericBounds(traces.map((t) => t.x), 0.05, effectiveMode === "return" ? [0] : []);
  const scatterYBounds = computeNumericBounds(traces.map((t) => t.y), 0.06, effectiveMode === "return" ? [0] : []);
  const scatterLayout = {
    margin: { t: 16, r: 20, b: 64, l: 72 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: sharedFont,
    separators: ",.",
    dragmode: "pan",
    hoverlabel: floatingTooltip,
    legend: {
      orientation: "h",
      y: -0.24,
      font: { size: 12, color: "#0F172A" },
      itemclick: "toggle",
      itemdoubleclick: "toggleothers"
    },
    shapes,
    xaxis: {
      range: scatterXBounds,
      autorange: false,
      minallowed: scatterXBounds[0],
      maxallowed: scatterXBounds[1],
      gridcolor: "#E2E8F0",
      zeroline: false,
      tickformat: mCfg.xFmt,
      ticksuffix: mCfg.xSuffix,
      tickfont: { size: 11, color: "#1E293B" },
      title: { text: mCfg.xTitle, font: { size: 11, color: "#1E293B" } }
    },
    yaxis: {
      range: scatterYBounds,
      autorange: false,
      minallowed: scatterYBounds[0],
      maxallowed: scatterYBounds[1],
      gridcolor: "#E2E8F0",
      zeroline: false,
      tickformat: mCfg.yFmt,
      ticksuffix: mCfg.ySuffix,
      tickfont: { size: 11, color: "#1E293B" },
      title: { text: mCfg.yTitle, font: { size: 11, color: "#475569" } }
    }
  };
  const scatterCfg = { responsive: true, displayModeBar: false, scrollZoom: false, doubleClick: false };
  Plotly.newPlot("chart-scatter", traces, scatterLayout, scatterCfg).then(() => {
    attachScrollZoom("chart-scatter", {
      isDateAxis: false,
      isDualAxis: false,
      initialXRange: scatterXBounds,
      initialYRange: scatterYBounds,
      dates: [],
      seriesYList: [],
      seriesY2List: [],
      baseTickvals: [],
      baseTicktext: []
    });
  });
  document.getElementById("chart-scatter")?.setAttribute("data-initialized", "true");
}
function switchScatterMode(mode) {
  currentScatterMode = resolveScatterMode(mode);
  renderScatterChart(currentScatterMode);
}
function renderDistCharts(mode) {
  const distSeries = payload && Array.isArray(payload.dist_series) ? payload.dist_series : [];
  const distMeta = payload && payload.dist_meta ? payload.dist_meta : null;
  const renderBox = !mode || mode === "box";
  const renderHist = mode === "hist";
  const nonEmptyCount = distSeries.reduce((acc, s) => acc + (Array.isArray(s.returns) ? s.returns.length : 0), 0);
  const totalObs = distMeta && typeof distMeta.total_obs === "number" ? distMeta.total_obs : nonEmptyCount;
  let summaryText = (distMeta && distMeta.summary_text) || "";
  if (totalObs > 0 && distMeta && distMeta.has_enough_samples === false && summaryText.indexOf("sampel") === -1) {
    summaryText = (summaryText ? summaryText + " " : "") + "Catatan: jumlah sampel masih kecil (< 5 hari), baca sebaran dengan hati-hati.";
  }
  setOptionalText("dist-summary-text", summaryText);
  if (distSeries.length === 0 || totalObs === 0) {
    const emptyMsg = (distMeta && distMeta.empty_reason)
      || "Belum cukup hari perdagangan untuk menghitung perubahan harian (minimal 2 hari).";
    if (renderBox) renderChartEmptyState("chart-boxplot", emptyMsg);
    if (renderHist) renderChartEmptyState("chart-histogram", emptyMsg);
    return;
  }
  const boxAnnotations = [];
  const showVolatileBadge = distSeries.length >= 2 && distMeta && distMeta.has_enough_samples && distMeta.most_volatile_name;
  if (renderBox) {
    const boxTraces = distSeries.map((s, idx) => {
      const rets = Array.isArray(s.returns) ? s.returns : [];
      const nVal = (s.stats && typeof s.stats.n === "number") ? s.stats.n : rets.length;
      const xLabel = s.name + " (n=" + nVal + ")";
      if (showVolatileBadge && s.name === distMeta.most_volatile_name && rets.length > 0) {
        let maxRet = -Infinity;
        rets.forEach((v) => {
          const num = Number(v);
          if (Number.isFinite(num) && num > maxRet) maxRet = num;
        });
        if (Number.isFinite(maxRet)) {
          boxAnnotations.push({
            xref: "x",
            x: xLabel,
            yref: "y",
            y: maxRet,
            yshift: 14,
            text: "Paling Fluktuatif",
            showarrow: false,
            bgcolor: "#FEF3C7",
            bordercolor: "#F59E0B",
            borderwidth: 1,
            borderpad: 2,
            font: { family: "Plus Jakarta Sans, sans-serif", size: 10, color: "#92400E" }
          });
        }
      }
      return {
        y: rets,
        name: xLabel,
        type: "box",
        boxmean: true,
        boxpoints: "outliers",
        hovertemplate: "%{y:+,.2f}%<extra>%{fullData.name}</extra>",
        marker: {
          color: okabeItoColors[idx % okabeItoColors.length],
          symbol: markerSymbols[idx % markerSymbols.length],
          size: 5
        }
      };
    });
    Plotly.newPlot("chart-boxplot", boxTraces, {
      margin: { t: 28, r: 20, b: 54, l: 60 },
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: sharedFont,
      separators: ",.",
      showlegend: false,
      hoverlabel: floatingTooltip,
      shapes: [
        {
          type: "line",
          xref: "paper",
          x0: 0,
          x1: 1,
          yref: "y",
          y0: 0,
          y1: 0,
          line: { color: "#64748B", width: 1.2, dash: "dot" }
        }
      ],
      annotations: boxAnnotations,
      xaxis: { tickfont: { size: 10.5, color: "#1E293B" } },
      yaxis: {
        gridcolor: "#E2E8F0",
        zeroline: false,
        ticksuffix: "%",
        hoverformat: "+.2f",
        tickfont: { size: 11, color: "#1E293B" },
        title: { text: "Perubahan Harian (%)", font: { size: 11, color: "#475569" } }
      }
    }, { responsive: true, displayModeBar: false, scrollZoom: false, doubleClick: "reset" });
    document.getElementById("chart-boxplot")?.setAttribute("data-initialized", "true");
  }
  if (renderHist) {
    const histNbins = (distMeta && typeof distMeta.nbins === "number" && distMeta.nbins >= 2) ? distMeta.nbins : 15;
    const histOpacity = distSeries.length >= 2 ? 0.42 : 0.78;
    const histTraces = distSeries.map((s, idx) => ({
      x: Array.isArray(s.returns) ? s.returns : [],
      name: s.name,
      type: "histogram",
      opacity: histOpacity,
      nbinsx: histNbins,
      hovertemplate: "Rentang: %{x}%<br>Frekuensi: %{y} hari<extra>%{fullData.name}</extra>",
      marker: {
        color: okabeItoColors[idx % okabeItoColors.length],
        line: { color: "#FFFFFF", width: 0.6 }
      }
    }));
    Plotly.newPlot("chart-histogram", histTraces, {
      margin: { t: 24, r: 20, b: 64, l: 60 },
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: sharedFont,
      separators: ",.",
      barmode: "overlay",
      hoverlabel: floatingTooltip,
      legend: { orientation: "h", y: -0.24, font: { size: 12, color: "#0F172A" } },
      shapes: [
        {
          type: "line",
          xref: "x",
          x0: 0,
          x1: 0,
          yref: "paper",
          y0: 0,
          y1: 1,
          line: { color: "#475569", width: 1.3, dash: "dot" }
        }
      ],
      annotations: [
        {
          xref: "x",
          x: 0,
          yref: "paper",
          y: 1.0,
          yshift: 6,
          text: "0% (Tetap)",
          showarrow: false,
          font: { family: "Plus Jakarta Sans, sans-serif", size: 10, color: "#475569" }
        }
      ],
      xaxis: {
        ticksuffix: "%",
        tickfont: { size: 11, color: "#1E293B" },
        title: { text: "Perubahan Harian (%)", font: { size: 11, color: "#475569" } }
      },
      yaxis: {
        gridcolor: "#E2E8F0",
        tickfont: { size: 11, color: "#1E293B" },
        title: { text: "Jumlah Hari Perdagangan", font: { size: 11, color: "#475569" } }
      }
    }, { responsive: true, displayModeBar: false, scrollZoom: false, doubleClick: "reset" });
    document.getElementById("chart-histogram")?.setAttribute("data-initialized", "true");
  }
}