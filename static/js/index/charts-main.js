const chartsDataEl = document.getElementById("charts-data");
const payload = JSON.parse(chartsDataEl ? chartsDataEl.textContent || "{}" : "{}");
const heroModalSubtitle = "Sumbu kiri (biru) menampilkan skala Kurs USD/IDR, sumbu kanan (hitam) menampilkan skala harga/indeks komoditas, dan batang bawah menunjukkan volatilitas harian.";

const okabeItoColors = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00"];
const markerSymbols = ["circle", "square", "diamond", "triangle-up", "cross"];

const sharedFont = { family: "Plus Jakarta Sans, Inter, sans-serif", size: 12, color: "#1E293B" };
const floatingTooltip = {
  bgcolor: "#FFFFFF",
  bordercolor: "#CBD5E1",
  font: { family: "Plus Jakarta Sans, sans-serif", size: 12, color: "#0F172A" }
};
const cfg = { responsive: true, displayModeBar: false };

if (payload.dual_axis) {
  const totalPoints = payload.dual_axis.dates.length || 1;
  const secPeakPos = payload.dual_axis.peak_sec_idx > totalPoints * 0.82 ? "top left" : "top center";
  const kursPeakPos = payload.dual_axis.peak_kurs_idx > totalPoints * 0.82 ? "bottom left" : "top center";

  Plotly.newPlot("chart-overview-main", [
    {
      x: payload.dual_axis.dates,
      y: payload.dual_axis.secondary,
      name: payload.dual_axis.secondary_title,
      type: "scatter",
      mode: "lines",
      line: { color: "#F8FAFC", width: 2.3, shape: "spline", smoothing: 0.7 },
      fill: "tozeroy",
      fillcolor: "rgba(248, 250, 252, 0.05)",
      hovertemplate: payload.dual_axis.is_single_commodity
        ? "<b>Rp %{y:,.0f}</b><extra>" + payload.dual_axis.secondary_title + "</extra>"
        : "<b>%{y:,.1f}</b><extra>" + payload.dual_axis.secondary_title + "</extra>"
    },
    {
      x: payload.dual_axis.dates,
      y: payload.dual_axis.kurs,
      name: "Kurs USD/IDR",
      yaxis: "y2",
      type: "scatter",
      mode: "lines",
      line: { color: "#38BDF8", width: 2.1, shape: "spline", smoothing: 0.7, dash: "6px,4px" },
      hovertemplate: "<b>Rp %{y:,.2f}</b><extra>Kurs USD/IDR</extra>"
    },
    {
      x: payload.dual_axis.dates,
      y: payload.dual_axis.volatility,
      name: "Volatilitas Harian (%)",
      yaxis: "y3",
      type: "bar",
      marker: { color: "rgba(148, 163, 184, 0.25)" },
      hovertemplate: "%{y:,.2f}%<extra>Volatilitas</extra>"
    },
    {
      x: [payload.dual_axis.peak_sec_date],
      y: [payload.dual_axis.peak_sec_val],
      name: "Puncak " + payload.dual_axis.secondary_title,
      showlegend: false,
      type: "scatter",
      mode: "markers+text",
      cliponaxis: false,
      text: ["▲ Puncak: " + payload.dual_axis.peak_sec_fmt],
      textposition: secPeakPos,
      textfont: { family: "Plus Jakarta Sans, sans-serif", size: 10, color: "#F8FAFC" },
      marker: { color: "#F8FAFC", size: 7, line: { color: "#121418", width: 1.5 } },
      hoverinfo: "skip"
    },
    {
      x: [payload.dual_axis.peak_kurs_date],
      y: [payload.dual_axis.peak_kurs_val],
      name: "Puncak Kurs USD/IDR",
      yaxis: "y2",
      showlegend: false,
      type: "scatter",
      mode: "markers+text",
      cliponaxis: false,
      text: ["▲ Puncak Kurs: " + payload.dual_axis.peak_kurs_fmt],
      textposition: kursPeakPos,
      textfont: { family: "Plus Jakarta Sans, sans-serif", size: 10, color: "#38BDF8" },
      marker: { color: "#38BDF8", size: 7, symbol: "diamond", line: { color: "#121418", width: 1.5 } },
      hoverinfo: "skip"
    }
  ], {
    margin: { t: 18, r: 78, b: 36, l: 64 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { family: "Plus Jakarta Sans, Inter, sans-serif", size: 11, color: "#94A3B8" },
    separators: ",.",
    showlegend: false,
    bargap: 0.35,
    hovermode: "x unified",
    hoverlabel: {
      bgcolor: "#1E222B",
      bordercolor: "#334155",
      font: { family: "Plus Jakarta Sans, sans-serif", size: 12, color: "#F8FAFC" }
    },
    annotations: [
      {
        xref: "paper",
        x: 1.005,
        xanchor: "left",
        yref: "y",
        y: payload.dual_axis.last_secondary,
        text: " " + payload.dual_axis.last_secondary_fmt + " ",
        showarrow: false,
        bgcolor: "#F8FAFC",
        bordercolor: "#F8FAFC",
        borderpad: 3,
        font: { family: "Plus Jakarta Sans, sans-serif", size: 10, color: "#121418", weight: "bold" }
      },
      {
        xref: "paper",
        x: -0.005,
        xanchor: "right",
        yref: "y2",
        y: payload.dual_axis.last_kurs,
        text: " " + payload.dual_axis.last_kurs_fmt + " ",
        showarrow: false,
        bgcolor: "#38BDF8",
        bordercolor: "#38BDF8",
        borderpad: 3,
        font: { family: "Plus Jakarta Sans, sans-serif", size: 10, color: "#121418", weight: "bold" }
      }
    ],
    xaxis: {
      type: "date",
      range: [payload.dual_axis.axis_start, payload.dual_axis.axis_end],
      autorange: false,
      showgrid: false,
      zeroline: false,
      tickmode: "array",
      tickvals: payload.dual_axis.x_tickvals,
      ticktext: payload.dual_axis.x_ticktext,
      hoverformat: "%d/%m/%Y",
      tickfont: { size: 11, color: "#CBD5E1" }
    },
    yaxis: {
      range: payload.dual_axis.secondary_range,
      side: "right",
      gridcolor: "rgba(148, 163, 184, 0.08)",
      zeroline: false,
      tickformat: ",.0f",
      tickfont: { size: 10, color: "#CBD5E1" }
    },
    yaxis2: {
      range: payload.dual_axis.kurs_range,
      overlaying: "y",
      side: "left",
      showgrid: false,
      zeroline: false,
      showticklabels: true,
      tickformat: ",.0f",
      tickfont: { size: 10, color: "#38BDF8" }
    },
    yaxis3: {
      range: payload.dual_axis.volatility_range,
      overlaying: "y",
      side: "right",
      showgrid: false,
      zeroline: false,
      showticklabels: false
    }
  }, cfg);
}[]
