const edaTahunEl = document.getElementById("eda-filter-tahun");
const edaStartEl = document.getElementById("eda-filter-start-date");
const edaEndEl = document.getElementById("eda-filter-end-date");
if (edaTahunEl && edaStartEl && edaEndEl) {
  edaTahunEl.addEventListener("change", () => {
    edaStartEl.value = "";
    edaEndEl.value = "";
  });
  edaStartEl.addEventListener("change", () => {
    edaTahunEl.value = "Semua";
  });
  edaEndEl.addEventListener("change", () => {
    edaTahunEl.value = "Semua";
  });
}
function openEdaChartModal(chartId, title, subtitle) {
  const sourceEl = document.getElementById(chartId);
  const modalEl = document.getElementById("eda-fullscreen-modal");
  const canvasEl = document.getElementById("eda-fullscreen-canvas");
  if (!sourceEl || !sourceEl.data || !modalEl || !canvasEl) return;
  document.getElementById("eda-fullscreen-title").textContent = title || "Detail Matriks Korelasi";
  if (subtitle) document.getElementById("eda-fullscreen-subtitle").textContent = subtitle;
  modalEl.classList.remove("hidden");
  document.body.classList.add("overflow-hidden");
<<<<<<< HEAD
=======
  if (window.ChartUX) {
    modalEl._closeFn = closeEdaChartModal;
    ChartUX.trapFocus(modalEl);
  }

>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
  const clonedData = JSON.parse(JSON.stringify(sourceEl.data));
  const clonedLayout = JSON.parse(JSON.stringify(sourceEl.layout || {}));
  delete clonedLayout.width;
  delete clonedLayout.height;
  clonedLayout.autosize = true;
  clonedLayout.dragmode = false;
  if (clonedLayout.xaxis) clonedLayout.xaxis.fixedrange = true;
  if (clonedLayout.yaxis) clonedLayout.yaxis.fixedrange = true;
  clonedLayout.font = { family: "Plus Jakarta Sans, Inter, sans-serif", size: 13, color: "#0F172A" };
  clonedLayout.margin = { t: 24, r: 40, b: 110, l: 210 };
  if (clonedData[0] && clonedData[0].textfont) clonedData[0].textfont.size = 15;
  Plotly.purge(canvasEl);
  Plotly.newPlot(canvasEl, clonedData, clonedLayout, { responsive: true, displayModeBar: false, scrollZoom: false });
}
function closeEdaChartModal() {
  const modalEl = document.getElementById("eda-fullscreen-modal");
  const canvasEl = document.getElementById("eda-fullscreen-canvas");
  if (modalEl) modalEl.classList.add("hidden");
  document.body.classList.remove("overflow-hidden");
  if (window.ChartUX) ChartUX.releaseFocus();
  if (canvasEl) Plotly.purge(canvasEl);
}
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeEdaChartModal(); });
window.addEventListener("resize", () => {
  const modalEl = document.getElementById("eda-fullscreen-modal");
  const canvasEl = document.getElementById("eda-fullscreen-canvas");
  if (modalEl && !modalEl.classList.contains("hidden") && canvasEl && canvasEl.data) {
    Plotly.Plots.resize(canvasEl);
  }
});
function formatCorrValue(v) {
  if (v === null || v === undefined || !Number.isFinite(v)) return "-";
  const rounded = Number(v.toFixed(2));
  return (rounded === 0 ? 0 : rounded).toFixed(2).replace(".", ",");
}
const corrDataEl = document.getElementById("corr-data");
const corr = JSON.parse(corrDataEl ? corrDataEl.textContent || "{}" : "{}");
if (corr && corr.z) {
  Plotly.newPlot("chart-corr-heatmap", [{
    z: corr.z,
    x: corr.labels,
    y: corr.labels,
    type: "heatmap",
    colorscale: [
      [0.0, "#D63B4D"],
      [0.25, "#F9C5CC"],
      [0.5, "#F8FAFC"],
      [0.75, "#A7E3CC"],
      [1.0, "#0F9D6B"]
    ],
    zmin: -1,
    zmax: 1,
    text: corr.z.map(row => row.map(formatCorrValue)),
    texttemplate: "%{text}",
    textfont: { family: "Plus Jakarta Sans, sans-serif", size: 12, color: "#111827" },
    showscale: true,
    colorbar: { tickformat: "+.1f", tickfont: { size: 11, color: "#111827" } },
    hovertemplate: "%{y} vs %{x}<br>Korelasi (r): <b>%{text}</b><extra></extra>",
    hoverlabel: { bgcolor: "#14191F", bordercolor: "#14191F", font: { family: "Plus Jakarta Sans, sans-serif", size: 12, color: "#FFFFFF" } }
  }], {
    margin: { t: 10, r: 20, b: 92, l: 165 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    separators: ",.",
    font: { family: "Plus Jakarta Sans, sans-serif", size: 11, color: "#111827" },
    xaxis: { tickangle: -20 },
    yaxis: { autorange: "reversed" }
  }, { responsive: true, displayModeBar: false });
}