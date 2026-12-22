function openChartModal(chartId, title, subtitle) {
  if (typeof shouldSuppressChartModalClick === "function" && shouldSuppressChartModalClick(chartId)) return;
  const sourceEl = document.getElementById(chartId);
  const modalEl = document.getElementById("chart-fullscreen-modal");
  const canvasEl = document.getElementById("fullscreen-chart-canvas");
  if (!sourceEl || !Array.isArray(sourceEl.data) || sourceEl.data.length === 0 || !modalEl || !canvasEl) return;

  document.getElementById("fullscreen-chart-title").textContent = title || "Detail Grafik";
  if (subtitle) {
    document.getElementById("fullscreen-chart-subtitle").textContent = subtitle;
  }

  modalEl.classList.remove("hidden");
  document.body.classList.add("overflow-hidden");

  const clonedData = JSON.parse(JSON.stringify(sourceEl.data));
  const clonedLayout = JSON.parse(JSON.stringify(sourceEl.layout || {}));

  delete clonedLayout.width;
  delete clonedLayout.height;
  clonedLayout.autosize = true;
  clonedLayout.showlegend = chartId !== "chart-boxplot";
  clonedLayout.dragmode = (chartId === "chart-overview-main" || chartId === "chart-normalized" || chartId === "chart-scatter") ? "pan" : false;
  clonedLayout.paper_bgcolor = "#FFFFFF";
  clonedLayout.plot_bgcolor = "#FFFFFF";

  if (chartId === "chart-overview-main") {
    if (clonedData[0] && clonedData[0].line) {
      clonedData[0].line.color = "#0F172A";
      clonedData[0].fillcolor = "rgba(15, 23, 42, 0.06)";
    }
    if (clonedData[1] && clonedData[1].line) {
      clonedData[1].line.color = "#0072B2";
    }
    if (clonedData[3]) {
      if (clonedData[3].marker) {
        clonedData[3].marker.color = "#0F172A";
        clonedData[3].marker.line = { color: "#FFFFFF", width: 1.5 };
      }
      if (clonedData[3].textfont) {
        clonedData[3].textfont.color = "#0F172A";
      }
    }
    if (clonedData[4]) {
      if (clonedData[4].marker) {
        clonedData[4].marker.color = "#0072B2";
        clonedData[4].marker.line = { color: "#FFFFFF", width: 1.5 };
      }
      if (clonedData[4].textfont) {
        clonedData[4].textfont.color = "#0072B2";
      }
    }
    if (Array.isArray(clonedLayout.annotations)) {
      if (clonedLayout.annotations[0]) {
        clonedLayout.annotations[0].bgcolor = "#0F172A";
        clonedLayout.annotations[0].bordercolor = "#0F172A";
        clonedLayout.annotations[0].font = {
          family: "Plus Jakarta Sans, sans-serif",
          size: 11,
          color: "#FFFFFF",
          weight: "bold"
        };
      }
      if (clonedLayout.annotations[1]) {
        clonedLayout.annotations[1].bgcolor = "#0072B2";
        clonedLayout.annotations[1].bordercolor = "#0072B2";
        clonedLayout.annotations[1].font = {
          family: "Plus Jakarta Sans, sans-serif",
          size: 11,
          color: "#FFFFFF",
          weight: "bold"
        };
      }
    }
    clonedLayout.hoverlabel = {
      bgcolor: "#FFFFFF",
      bordercolor: "#CBD5E1",
      font: { family: "Plus Jakarta Sans, sans-serif", size: 12, color: "#0F172A" }
    };
  } else if (Array.isArray(clonedLayout.annotations)) {
    clonedLayout.annotations = clonedLayout.annotations.map((ann) => {
      const next = Object.assign({}, ann);
      next.font = Object.assign({}, ann.font || {}, {
        family: (ann.font && ann.font.family) || "Plus Jakarta Sans, sans-serif",
        size: 12
      });
      return next;
    });
  }

  if (clonedLayout.xaxis) {
    clonedLayout.xaxis.fixedrange = (chartId === "chart-overview-main" || chartId === "chart-normalized" || chartId === "chart-scatter") ? false : true;
    clonedLayout.xaxis.tickfont = { size: 12, color: "#1E293B" };
    clonedLayout.xaxis.gridcolor = "#E2E8F0";
  }
  if (clonedLayout.yaxis) {
    clonedLayout.yaxis.fixedrange = (chartId === "chart-overview-main" || chartId === "chart-normalized" || chartId === "chart-scatter") ? false : true;
    clonedLayout.yaxis.tickfont = {
      size: 12,
      color: chartId === "chart-overview-main" ? "#0F172A" : "#1E293B"
    };
    clonedLayout.yaxis.gridcolor = "#E2E8F0";
  }
  if (clonedLayout.yaxis2) {
    clonedLayout.yaxis2.fixedrange = (chartId === "chart-overview-main" || chartId === "chart-normalized" || chartId === "chart-scatter") ? false : true;
    clonedLayout.yaxis2.showticklabels = true;
    clonedLayout.yaxis2.tickfont = { size: 12, color: "#0369A1" };
  }

  const marginMap = {
    "chart-overview-main": { t: 36, r: 88, b: 72, l: 76 },
    "chart-normalized": { t: 36, r: 132, b: 84, l: 72 },
    "chart-bar-yoy": { t: 44, r: 48, b: 84, l: 72 },
    "chart-scatter": { t: 36, r: 48, b: 88, l: 84 },
    "chart-boxplot": { t: 44, r: 48, b: 76, l: 72 },
    "chart-histogram": { t: 36, r: 48, b: 84, l: 72 }
  };
  const legendY = (chartId === "chart-scatter" || chartId === "chart-histogram") ? -0.2 : -0.15;

  clonedLayout.font = { family: "Plus Jakarta Sans, Inter, sans-serif", size: 13, color: "#0F172A" };
  clonedLayout.margin = marginMap[chartId] || {
    t: 36,
    r: clonedLayout.yaxis2 ? 88 : 64,
    b: 76,
    l: 76
  };
  clonedLayout.legend = {
    orientation: "h",
    y: legendY,
    font: { size: 12, color: "#0F172A" },
    itemclick: "toggle",
    itemdoubleclick: "toggleothers"
  };

  Plotly.purge(canvasEl);
  const zoomableModal = chartId === "chart-overview-main" || chartId === "chart-normalized" || chartId === "chart-scatter";
  Plotly.newPlot(canvasEl, clonedData, clonedLayout, {
    responsive: true,
    displayModeBar: false,
    scrollZoom: zoomableModal,
    doubleClick: zoomableModal ? false : undefined
  }).then(() => {
    if (zoomableModal) {
      attachScrollZoom("fullscreen-chart-canvas", {
        isDateAxis: chartId === "chart-overview-main" || chartId === "chart-normalized",
        isDualAxis: chartId === "chart-overview-main",
        initialXRange: clonedLayout.xaxis && clonedLayout.xaxis.range ? clonedLayout.xaxis.range : null,
        initialYRange: clonedLayout.yaxis && clonedLayout.yaxis.range ? clonedLayout.yaxis.range : null,
        initialY2Range: clonedLayout.yaxis2 && clonedLayout.yaxis2.range ? clonedLayout.yaxis2.range : null,
        dates: [],
        seriesY: [],
        seriesY2: [],
        baseTickvals: clonedLayout.xaxis && clonedLayout.xaxis.tickvals ? clonedLayout.xaxis.tickvals : [],
        baseTicktext: clonedLayout.xaxis && clonedLayout.xaxis.ticktext ? clonedLayout.xaxis.ticktext : []
      });
    }
  });
}

function closeChartModal() {
  const modalEl = document.getElementById("chart-fullscreen-modal");
  const canvasEl = document.getElementById("fullscreen-chart-canvas");
  const resetBtn = document.getElementById("btn-reset-zoom-modal");
  if (modalEl) modalEl.classList.add("hidden");
  document.body.classList.remove("overflow-hidden");
  if (canvasEl) Plotly.purge(canvasEl);
  if (resetBtn) resetBtn.classList.add("hidden");
}

document.addEventListener("keydown", function (e) {
  if (e.key === "Escape") {
    closeChartModal();
    closeNewsAnalysisModal();
    if (typeof closeUploadModal === "function") {
      closeUploadModal();
    }
  }
});

window.addEventListener("resize", function () {
  const modalEl = document.getElementById("chart-fullscreen-modal");
  const canvasEl = document.getElementById("fullscreen-chart-canvas");
  if (modalEl && !modalEl.classList.contains("hidden") && canvasEl && canvasEl.data) {
    Plotly.Plots.resize(canvasEl);
  }
});
