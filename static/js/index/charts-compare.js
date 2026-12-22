if (payload.norm_series && payload.norm_series.length > 0) {
  const cleanDashPatterns = ["solid", "8px,4px", "14px,4px,3px,4px", "4px,4px"];
  const normTraces = [];
  let commodityIdx = 0;

  payload.norm_series.forEach((s) => {
    const styleIdx = s.is_kurs ? 0 : commodityIdx++;
    const lineColor = s.is_kurs ? "#0F172A" : okabeItoColors[styleIdx % okabeItoColors.length];
    const dashStyle = s.is_kurs ? "10px,5px" : cleanDashPatterns[styleIdx % cleanDashPatterns.length];
    const symbolType = s.is_kurs ? "diamond" : markerSymbols[styleIdx % markerSymbols.length];
    const lastDate = s.last_date || (s.dates && s.dates[s.dates.length - 1]);
    const lastVal = typeof s.last_val === "number" ? s.last_val : (s.values && s.values[s.values.length - 1]);

    normTraces.push({
      x: s.dates,
      y: s.values,
      name: s.name,
      legendgroup: s.name,
      type: "scatter",
      mode: "lines",
      line: {
        color: lineColor,
        width: s.is_kurs ? 2.8 : 2.3,
        dash: dashStyle,
        shape: "spline",
        smoothing: 0.65
      },
      hovertemplate: "<b>%{y:,.1f}</b><extra>" + s.name + "</extra>"
    });

    if (lastDate !== undefined && typeof lastVal === "number") {
      normTraces.push({
        x: [lastDate],
        y: [lastVal],
        name: s.name,
        legendgroup: s.name,
        showlegend: false,
        type: "scatter",
        mode: "markers+text",
        cliponaxis: false,
        text: [" " + lastVal.toLocaleString("id-ID", { minimumFractionDigits: 1, maximumFractionDigits: 1 })],
        textposition: "middle right",
        textfont: { family: "Plus Jakarta Sans, sans-serif", size: 11, color: lineColor },
        marker: {
          color: lineColor,
          symbol: symbolType,
          size: 8,
          line: { color: "#FFFFFF", width: 1.5 }
        },
        hoverinfo: "skip"
      });
    }
  });

  const normXaxis = {
    type: "date",
    showgrid: false,
    zeroline: false,
    hoverformat: "%d/%m/%Y",
    tickfont: { size: 11, color: "#1E293B" }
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
    normXaxis.nticks = 8;
  }

  Plotly.newPlot("chart-normalized", normTraces, {
    margin: { t: 16, r: 68, b: 64, l: 54 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: sharedFont,
    separators: ",.",
    hovermode: "x unified",
    hoverlabel: floatingTooltip,
    legend: {
      orientation: "h",
      y: -0.24,
      font: { size: 12, color: "#0F172A" },
      itemclick: "toggle",
      itemdoubleclick: "toggleothers"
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
        line: { color: "#64748B", width: 1.4, dash: "dot" }
      }
    ],
    xaxis: normXaxis,
    yaxis: { gridcolor: "#E2E8F0", zeroline: false, tickformat: ",.0f", tickfont: { size: 11, color: "#1E293B" } }
  }, cfg);
}

if (payload.bar_series && payload.bar_series.length > 0) {
  Plotly.newPlot("chart-bar-yoy", payload.bar_series.map((s, idx) => ({
    x: s.years,
    y: s.values,
    name: s.name,
    type: "bar",
    marker: {
      color: okabeItoColors[idx % okabeItoColors.length],
      line: { color: "#FFFFFF", width: 1 }
    },
    hovertemplate: "%{y:+,.2f}%<extra>" + s.name + "</extra>"
  })), {
    margin: { t: 14, r: 20, b: 54, l: 54 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: sharedFont,
    separators: ",.",
    barmode: "group",
    bargap: 0.25,
    hoverlabel: floatingTooltip,
    legend: { orientation: "h", y: -0.2, font: { size: 12, color: "#0F172A" } },
    xaxis: { showgrid: false, tickfont: { size: 11, color: "#1E293B" } },
    yaxis: { gridcolor: "#E2E8F0", zerolinecolor: "#64748B", ticksuffix: "%", tickfont: { size: 11, color: "#1E293B" } }
  }, cfg);
} else {
  const barEl = document.getElementById("chart-bar-yoy");
  if (barEl) {
    if (barEl.data) Plotly.purge(barEl);
    barEl.innerHTML = '<div class="h-full flex items-center justify-center text-xs font-medium text-slate-500 text-center px-4">Tidak ada tahun pembanding sebelumnya untuk menghitung pertumbuhan YoY pada periode ini.</div>';
  }
}

if (payload.scatter_series) {
  Plotly.newPlot("chart-scatter", payload.scatter_series.map((s, idx) => ({
    x: s.x,
    y: s.y,
    name: s.name,
    mode: "markers",
    type: "scatter",
    marker: {
      color: okabeItoColors[idx % okabeItoColors.length],
      symbol: markerSymbols[idx % markerSymbols.length],
      size: 6,
      opacity: 0.78,
      line: { color: "#FFFFFF", width: 0.5 }
    },
    hovertemplate: "Kurs: Rp %{x:,.2f}<br>Harga: Rp %{y:,.0f}<extra>" + s.name + "</extra>"
  })), {
    margin: { t: 14, r: 20, b: 56, l: 68 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: sharedFont,
    separators: ",.",
    hoverlabel: floatingTooltip,
    legend: { orientation: "h", y: -0.2, font: { size: 12, color: "#0F172A" } },
    xaxis: { gridcolor: "#E2E8F0", tickformat: ",.0f", tickfont: { size: 11, color: "#1E293B" }, title: { text: "Kurs USD/IDR (Rp)", font: { size: 11, color: "#1E293B" } } },
    yaxis: { gridcolor: "#E2E8F0", tickformat: ",.0f", tickfont: { size: 11, color: "#1E293B" } }
  }, cfg);
}

if (payload.dist_series) {
  Plotly.newPlot("chart-boxplot", payload.dist_series.map((s, idx) => ({
    y: s.returns,
    name: s.name,
    type: "box",
    boxpoints: "outliers",
    marker: {
      color: okabeItoColors[idx % okabeItoColors.length],
      symbol: markerSymbols[idx % markerSymbols.length],
      size: 5
    }
  })), {
    margin: { t: 14, r: 20, b: 48, l: 54 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: sharedFont,
    separators: ",.",
    showlegend: false,
    hoverlabel: floatingTooltip,
    xaxis: { tickfont: { size: 11, color: "#1E293B" } },
    yaxis: { gridcolor: "#E2E8F0", ticksuffix: "%", tickfont: { size: 11, color: "#1E293B" } }
  }, cfg);

  Plotly.newPlot("chart-histogram", payload.dist_series.map((s, idx) => ({
    x: s.returns,
    name: s.name,
    type: "histogram",
    opacity: 0.65,
    nbinsx: 45,
    marker: {
      color: okabeItoColors[idx % okabeItoColors.length],
      line: { color: "#FFFFFF", width: 0.6 }
    }
  })), {
    margin: { t: 14, r: 20, b: 54, l: 54 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: sharedFont,
    separators: ",.",
    barmode: "overlay",
    hoverlabel: floatingTooltip,
    legend: { orientation: "h", y: -0.2, font: { size: 12, color: "#0F172A" } },
    xaxis: { ticksuffix: "%", tickfont: { size: 11, color: "#1E293B" } },
    yaxis: { gridcolor: "#E2E8F0", tickfont: { size: 11, color: "#1E293B" } }
  }, cfg);
}
