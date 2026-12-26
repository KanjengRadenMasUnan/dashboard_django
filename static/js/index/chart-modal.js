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
  const zoomableModal = chartId === "chart-overview-main" || chartId === "chart-normalized" || chartId === "chart-scatter";
  const sourceZoomState = zoomableModal && typeof chartZoomState !== "undefined" ? chartZoomState.get(chartId) : null;
  const isDateModal = chartId === "chart-overview-main" || chartId === "chart-normalized";
  const modalXRange = sourceZoomState && sourceZoomState.xBounds
    ? [formatAxisBound(sourceZoomState.xBounds[0], isDateModal), formatAxisBound(sourceZoomState.xBounds[1], isDateModal)]
    : (clonedLayout.xaxis && clonedLayout.xaxis.range ? clonedLayout.xaxis.range : null);
  const modalYRange = sourceZoomState && sourceZoomState.yBounds
    ? [sourceZoomState.yBounds[0], sourceZoomState.yBounds[1]]
    : (clonedLayout.yaxis && clonedLayout.yaxis.range ? clonedLayout.yaxis.range : null);
  const modalY2Range = sourceZoomState && sourceZoomState.y2Bounds
    ? [sourceZoomState.y2Bounds[0], sourceZoomState.y2Bounds[1]]
    : (clonedLayout.yaxis2 && clonedLayout.yaxis2.range ? clonedLayout.yaxis2.range : null);
  if (clonedLayout.xaxis) {
    clonedLayout.xaxis.fixedrange = !zoomableModal;
    if (zoomableModal && modalXRange) {
      clonedLayout.xaxis.range = modalXRange;
      clonedLayout.xaxis.autorange = false;
      clonedLayout.xaxis.minallowed = modalXRange[0];
      clonedLayout.xaxis.maxallowed = modalXRange[1];
      if (isDateModal && sourceZoomState && sourceZoomState.baseTickvals.length > 0) {
        clonedLayout.xaxis.tickmode = "array";
        clonedLayout.xaxis.tickvals = sourceZoomState.baseTickvals.slice();
        clonedLayout.xaxis.ticktext = sourceZoomState.baseTicktext.slice();
      }
    }
    clonedLayout.xaxis.tickfont = { size: 12, color: "#1E293B" };
    clonedLayout.xaxis.gridcolor = "#E2E8F0";
  }
  if (clonedLayout.yaxis) {
    clonedLayout.yaxis.fixedrange = !zoomableModal;
    if (zoomableModal && modalYRange) {
      clonedLayout.yaxis.range = modalYRange;
      clonedLayout.yaxis.autorange = false;
      clonedLayout.yaxis.minallowed = modalYRange[0];
      clonedLayout.yaxis.maxallowed = modalYRange[1];
    }
    clonedLayout.yaxis.tickfont = {
      size: 12,
      color: chartId === "chart-overview-main" ? "#0F172A" : "#1E293B"
    };
    clonedLayout.yaxis.gridcolor = "#E2E8F0";
  }
  if (clonedLayout.yaxis2) {
    clonedLayout.yaxis2.fixedrange = !zoomableModal;
    if (zoomableModal && modalY2Range) {
      clonedLayout.yaxis2.range = modalY2Range;
      clonedLayout.yaxis2.autorange = false;
      clonedLayout.yaxis2.minallowed = modalY2Range[0];
      clonedLayout.yaxis2.maxallowed = modalY2Range[1];
    }
    clonedLayout.yaxis2.showticklabels = true;
    clonedLayout.yaxis2.tickfont = { size: 12, color: "#0369A1" };
  }
  if (clonedLayout.yaxis3) {
    clonedLayout.yaxis3.fixedrange = true;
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
  if (typeof detachChartZoom === "function") {
    detachChartZoom("fullscreen-chart-canvas");
  }
  Plotly.purge(canvasEl);
  Plotly.newPlot(canvasEl, clonedData, clonedLayout, {
    responsive: true,
    displayModeBar: false,
    scrollZoom: false,
    doubleClick: zoomableModal ? false : undefined
  }).then(() => {
    if (zoomableModal) {
      const modalSeriesYList = sourceZoomState
        ? sourceZoomState.seriesYList.map((s) => ({
          dates: s.datesMs.map(formatPlotlyDate),
          values: s.values
        }))
        : [];
      const modalSeriesY2List = sourceZoomState
        ? sourceZoomState.seriesY2List.map((s) => ({
          dates: s.datesMs.map(formatPlotlyDate),
          values: s.values
        }))
        : [];
      attachScrollZoom("fullscreen-chart-canvas", {
        isDateAxis: isDateModal,
        isDualAxis: chartId === "chart-overview-main",
        initialXRange: modalXRange,
        initialYRange: modalYRange,
        initialY2Range: modalY2Range,
        dates: sourceZoomState ? sourceZoomState.dates : [],
        seriesYList: modalSeriesYList,
        seriesY2List: modalSeriesY2List,
        baseTickvals: sourceZoomState ? sourceZoomState.baseTickvals : (clonedLayout.xaxis && clonedLayout.xaxis.tickvals ? clonedLayout.xaxis.tickvals : []),
        baseTicktext: sourceZoomState ? sourceZoomState.baseTicktext : (clonedLayout.xaxis && clonedLayout.xaxis.ticktext ? clonedLayout.xaxis.ticktext : [])
      });
    }
  });
}
function closeChartModal() {
  const modalEl = document.getElementById("chart-fullscreen-modal");
  const canvasEl = document.getElementById("fullscreen-chart-canvas");
  const resetBtn = document.getElementById("btn-reset-zoom-modal");
  if (typeof detachChartZoom === "function") {
    detachChartZoom("fullscreen-chart-canvas");
  }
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