const chartsDataEl = document.getElementById("charts-data");
const payload = JSON.parse(chartsDataEl ? chartsDataEl.textContent || "{}" : "{}");
<<<<<<< HEAD
const heroModalSubtitle = "Sumbu kiri (biru) menampilkan skala Kurs USD/IDR, sumbu kanan (hitam) menampilkan skala harga/indeks komoditas, dan batang bawah menunjukkan volatilitas harian.";
const okabeItoColors = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00"];
const markerSymbols = ["circle", "square", "diamond", "triangle-up", "cross"];
const sharedFont = { family: "Plus Jakarta Sans, Inter, sans-serif", size: 12, color: "#1E293B" };
=======
const heroModalSubtitle = "Sumbu kiri (biru) menampilkan skala Kurs USD/IDR, sumbu kanan (hijau emerald) menampilkan skala harga/indeks komoditas, dan batang bawah menunjukkan volatilitas harian.";

const okabeItoColors = ["#0F9D6B", "#2563EB", "#D97706", "#334155", "#D63B4D"];
const markerSymbols = ["circle", "square", "diamond", "triangle-up", "cross"];

const sharedFont = { family: "Plus Jakarta Sans, Inter, sans-serif", size: 12, color: "#111827" };
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
const floatingTooltip = {
  bgcolor: "#14191F",
  bordercolor: "#14191F",
  font: { family: "Plus Jakarta Sans, sans-serif", size: 11.5, color: "#FFFFFF" }
};
const cfg = { responsive: true, displayModeBar: false, scrollZoom: false, doubleClick: false };
function fmtPctIdNoNegZero(val, decimals) {
  if (val === null || val === undefined || val === "") return "-";
  const n = Number(val);
  if (!Number.isFinite(n)) return "-";
  const d = decimals == null ? 2 : decimals;
  let s = Math.abs(n).toFixed(d).replace(".", ",");
  const zeroStr = "0" + "," + "0".repeat(d);
  if (s === zeroStr) return s + "%";
  const sign = n > 0 ? "+" : n < 0 ? "\u2212" : "";
  return sign + s + "%";
}
<<<<<<< HEAD
if (payload.dual_axis) {
  const totalPoints = payload.dual_axis.dates.length || 1;
  const secPeakPos = payload.dual_axis.peak_sec_idx > totalPoints * 0.82 ? "top left" : "top center";
  const kursPeakPos = payload.dual_axis.peak_kurs_idx > totalPoints * 0.82 ? "bottom left" : "top center";
=======

function formatCompactAxisBadge(rawFmt, isSingle) {
  if (!isSingle) return String(rawFmt || "");
  return String(rawFmt || "");
}

function computeDynamicRightMargin(labelText) {
  const len = String(labelText || "").length;
  return Math.max(92, Math.min(132, 34 + len * 7.6));
}

function computeDynamicLeftMargin(labelText) {
  const len = String(labelText || "").length;
  return Math.max(72, Math.min(100, 28 + len * 7.2));
}

if (!payload.dual_axis || !Array.isArray(payload.dual_axis.dates) || payload.dual_axis.dates.length === 0) {
  if (window.ChartUX) ChartUX.showEmptyState("chart-overview-main", "Tidak ada data perdagangan pada rentang filter ini.");
} else {
  if (window.ChartUX) ChartUX.annotateChart("chart-overview-main", "Grafik pergerakan harga komoditas vs kurs USD/IDR", "Grafik garis ganda menampilkan harga komoditas (kanan) dan kurs USD/IDR (kiri) dengan volatilitas harian di bawah.");
  const da = payload.dual_axis;
  const totalPoints = da.dates.length || 1;
  const secXFrac = da.peak_sec_idx / totalPoints;
  const kursXFrac = da.peak_kurs_idx / totalPoints;
  const secPeakPos = secXFrac > 0.78 ? "top left" : (secXFrac < 0.22 ? "top right" : "top center");
  const kursPeakPos = kursXFrac > 0.78 ? "bottom left" : (kursXFrac < 0.22 ? "bottom right" : "top center");

  const volVals = Array.isArray(da.volatility) ? da.volatility : [];
  const maxVol = volVals.length > 0 ? Math.max(...volVals.map((v) => Number(v) || 0)) : 1;
  const calmVolRange = [0, Math.max(12, maxVol * 5.2)];

  const secBadgeText = formatCompactAxisBadge(da.last_secondary_fmt, da.is_single_commodity);
  const kursBadgeText = String(da.last_kurs_fmt || "");
  const rightMargin = computeDynamicRightMargin(secBadgeText);
  const leftMargin = computeDynamicLeftMargin(kursBadgeText);

  const secPeakXAnchor = secXFrac > 0.72 ? "right" : (secXFrac < 0.25 ? "left" : "center");
  const kursPeakXAnchor = kursXFrac > 0.72 ? "right" : (kursXFrac < 0.25 ? "left" : "center");
  const peaksClose = Math.abs(secXFrac - kursXFrac) < 0.22;

>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
  Plotly.newPlot("chart-overview-main", [
    {
      x: da.dates,
      y: da.secondary,
      name: da.secondary_title,
      type: "scatter",
      mode: "lines",
<<<<<<< HEAD
      line: { color: "#F8FAFC", width: 2.3, shape: "linear" },
      fill: "tozeroy",
      fillcolor: "rgba(248, 250, 252, 0.05)",
      customdata: payload.dual_axis.is_single_commodity
        ? payload.dual_axis.sec_return_pct.map((r, i) => [fmtPctIdNoNegZero(r), payload.dual_axis.harga_usd[i] || null])
        : payload.dual_axis.sec_return_pct.map((r) => [fmtPctIdNoNegZero(r), null]),
      hovertemplate: payload.dual_axis.is_single_commodity
        ? "<b>Rp %{y:,.0f}</b><br>Global: $%{customdata[1]:,.2f}<br>Return: %{customdata[0]}<extra>" + payload.dual_axis.secondary_title + "</extra>"
        : "<b>Indeks: %{y:,.1f}</b><br>Return: %{customdata[0]}<extra>" + payload.dual_axis.secondary_title + "</extra>"
=======
      line: { color: "#0F9D6B", width: 1.9, shape: "spline" },
      fill: "tozeroy",
      fillcolor: "rgba(15, 157, 107, 0.055)",
      customdata: da.is_single_commodity
        ? da.sec_return_pct.map((r, i) => [fmtPctIdNoNegZero(r), da.harga_usd[i] != null ? da.harga_usd[i] : null])
        : da.sec_return_pct.map((r) => [fmtPctIdNoNegZero(r), null]),
      hovertemplate: da.is_single_commodity
        ? (da.harga_usd && da.harga_usd.length > 0 ? "<b>Rp %{y:,.0f}</b><br>USD: $%{customdata[1]:,.2f}<br>Return: %{customdata[0]}<extra>" + da.secondary_title + "</extra>" : "<b>Rp %{y:,.0f}</b><br>Return: %{customdata[0]}<extra>" + da.secondary_title + "</extra>")
        : "<b>%{y:,.1f}</b><br>Return: %{customdata[0]}<extra>" + da.secondary_title + "</extra>"
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
    },
    {
      x: da.dates,
      y: da.kurs,
      name: "Kurs USD/IDR",
      yaxis: "y2",
      type: "scatter",
      mode: "lines",
<<<<<<< HEAD
      line: { color: "#38BDF8", width: 2.1, shape: "linear", dash: "6px,4px" },
      customdata: payload.dual_axis.kurs_return_pct.map((r) => [fmtPctIdNoNegZero(r)]),
=======
      line: { color: "#2563EB", width: 1.5, shape: "spline", dash: "4px,3px" },
      customdata: da.kurs_return_pct.map((r) => [fmtPctIdNoNegZero(r)]),
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
      hovertemplate: "<b>Rp %{y:,.2f}</b><br>Return Kurs: %{customdata[0]}<extra>Kurs USD/IDR</extra>"
    },
    {
      x: da.dates,
      y: da.volatility,
      name: "Volatilitas Harian (%)",
      yaxis: "y3",
      type: "bar",
      marker: { color: "rgba(148, 163, 184, 0.20)" },
      hovertemplate: "%{y:,.2f}%<extra>Volatilitas</extra>"
    },
    {
      x: [da.peak_sec_date],
      y: [da.peak_sec_val],
      name: "Puncak " + da.secondary_title,
      showlegend: false,
      type: "scatter",
      mode: "markers",
      cliponaxis: false,
      marker: { color: "#0F9D6B", size: 7, line: { color: "#FFFFFF", width: 1.5 } },
      hoverinfo: "skip"
    },
    {
      x: [da.peak_kurs_date],
      y: [da.peak_kurs_val],
      name: "Puncak Kurs USD/IDR",
      yaxis: "y2",
      showlegend: false,
      type: "scatter",
      mode: "markers",
      cliponaxis: false,
      marker: { color: "#2563EB", size: 6.5, symbol: "diamond", line: { color: "#FFFFFF", width: 1.5 } },
      hoverinfo: "skip"
    }
  ], {
    margin: { t: 40, r: rightMargin, b: 42, l: leftMargin },
    paper_bgcolor: "#FFFFFF",
    plot_bgcolor: "#FFFFFF",
    font: { family: "Plus Jakarta Sans, Inter, sans-serif", size: 11, color: "#5B6675" },
    separators: ",.",
    showlegend: false,
    bargap: 0.35,
    dragmode: "pan",
    hovermode: "x unified",
    hoverlabel: floatingTooltip,
    annotations: [
      {
        xref: "paper",
        x: 1.008,
        xanchor: "left",
        yref: "y",
        y: da.last_secondary,
        text: " " + secBadgeText + " ",
        showarrow: false,
        bgcolor: "#14191F",
        bordercolor: "#14191F",
        borderpad: 3,
        font: { family: "Plus Jakarta Sans, sans-serif", size: 10, color: "#FFFFFF" }
      },
      {
        xref: "paper",
        x: -0.008,
        xanchor: "right",
        yref: "y2",
        y: da.last_kurs,
        text: " " + kursBadgeText + " ",
        showarrow: false,
        bgcolor: "#2563EB",
        bordercolor: "#2563EB",
        borderpad: 3,
        font: { family: "Plus Jakarta Sans, sans-serif", size: 10, color: "#FFFFFF" }
      },
      {
        xref: "x",
        x: da.peak_sec_date,
        xanchor: secPeakXAnchor,
        yref: "y",
        y: da.peak_sec_val,
        yshift: 14,
        text: "Puncak " + da.peak_sec_fmt,
        showarrow: false,
        bgcolor: "rgba(255,255,255,0.92)",
        bordercolor: "#B6E3D2",
        borderwidth: 1,
        borderpad: 2,
        font: { family: "Plus Jakarta Sans, sans-serif", size: 9.5, color: "#0B7A53" }
      },
      {
        xref: "x",
        x: da.peak_kurs_date,
        xanchor: kursPeakXAnchor,
        yref: "y2",
        y: da.peak_kurs_val,
        yshift: peaksClose ? -24 : 14,
        text: "Kurs " + da.peak_kurs_fmt,
        showarrow: false,
        bgcolor: "rgba(255,255,255,0.92)",
        bordercolor: "#BFDBFE",
        borderwidth: 1,
        borderpad: 2,
        font: { family: "Plus Jakarta Sans, sans-serif", size: 9.5, color: "#1D4ED8" }
      }
    ],
    xaxis: {
      type: "date",
      range: [da.axis_start, da.axis_end],
      autorange: false,
      fixedrange: false,
      showgrid: true,
      gridcolor: "#F1F4F7",
      gridwidth: 1,
      zeroline: false,
      tickmode: "array",
      tickvals: da.x_tickvals,
      ticktext: da.x_ticktext,
      hoverformat: "%d/%m/%Y",
<<<<<<< HEAD
      tickfont: { size: 11, color: "#CBD5E1" },
      minallowed: payload.dual_axis.axis_start,
      maxallowed: payload.dual_axis.axis_end
    },
    yaxis: {
      range: payload.dual_axis.secondary_range,
      minallowed: payload.dual_axis.secondary_range ? payload.dual_axis.secondary_range[0] : undefined,
      maxallowed: payload.dual_axis.secondary_range ? payload.dual_axis.secondary_range[1] : undefined,
=======
      tickfont: { size: 10.5, color: "#64748B" }
    },
    yaxis: {
      range: da.secondary_range,
      fixedrange: true,
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
      side: "right",
      gridcolor: "#EEF1F5",
      zeroline: false,
      tickformat: ",.0f",
      tickfont: { size: 9.5, color: "#0B7A53" },
      automargin: false
    },
    yaxis2: {
<<<<<<< HEAD
      range: payload.dual_axis.kurs_range,
      minallowed: payload.dual_axis.kurs_range ? payload.dual_axis.kurs_range[0] : undefined,
      maxallowed: payload.dual_axis.kurs_range ? payload.dual_axis.kurs_range[1] : undefined,
=======
      range: da.kurs_range,
      fixedrange: true,
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
      overlaying: "y",
      side: "left",
      showgrid: false,
      zeroline: false,
      showticklabels: true,
      tickformat: ",.0f",
      tickfont: { size: 10, color: "#2563EB" },
      automargin: false
    },
    yaxis3: {
<<<<<<< HEAD
      range: payload.dual_axis.volatility_range,
=======
      range: calmVolRange,
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
      fixedrange: true,
      overlaying: "y",
      side: "right",
      showgrid: false,
      zeroline: false,
      showticklabels: false
    }
  }, cfg).then(() => {
    attachScrollZoom("chart-overview-main", {
      isDateAxis: true,
      isDualAxis: true,
<<<<<<< HEAD
      initialXRange: payload.dual_axis.axis_start && payload.dual_axis.axis_end ? [payload.dual_axis.axis_start, payload.dual_axis.axis_end] : null,
      initialYRange: payload.dual_axis.secondary_range ? [payload.dual_axis.secondary_range[0], payload.dual_axis.secondary_range[1]] : null,
      initialY2Range: payload.dual_axis.kurs_range ? [payload.dual_axis.kurs_range[0], payload.dual_axis.kurs_range[1]] : null,
      dates: payload.dual_axis.dates,
      seriesYList: [{ dates: payload.dual_axis.dates, values: payload.dual_axis.secondary }],
      seriesY2List: [{ dates: payload.dual_axis.dates, values: payload.dual_axis.kurs }],
      baseTickvals: payload.dual_axis.x_tickvals,
      baseTicktext: payload.dual_axis.x_ticktext
=======
      initialXRange: da.axis_start && da.axis_end ? [da.axis_start, da.axis_end] : null,
      initialYRange: da.secondary_range ? [da.secondary_range[0], da.secondary_range[1]] : null,
      initialY2Range: da.kurs_range ? [da.kurs_range[0], da.kurs_range[1]] : null,
      dates: da.dates,
      seriesY: da.secondary,
      seriesY2: da.kurs,
      baseTickvals: da.x_tickvals,
      baseTicktext: da.x_ticktext
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
    });
  });
}