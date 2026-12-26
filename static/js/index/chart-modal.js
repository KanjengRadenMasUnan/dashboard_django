function cloneRange(r) {
  return [r[0], r[1]];
}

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
<<<<<<< HEAD
=======
  if (window.ChartUX) {
    modalEl._closeFn = closeChartModal;
    ChartUX.trapFocus(modalEl);
  }

  cleanupModalZoomState();
  Plotly.purge(canvasEl);

>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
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
      clonedData[0].line.color = "#0F9D6B";
      clonedData[0].fillcolor = "rgba(15, 157, 107, 0.08)";
    }
    if (clonedData[0] && clonedData[0].marker) {
      clonedData[0].marker.color = "#0F9D6B";
    }
    if (clonedData[1] && clonedData[1].line) {
      clonedData[1].line.color = "#2563EB";
    }
    if (clonedData[1] && clonedData[1].marker) {
      clonedData[1].marker.color = "#2563EB";
    }
    if (clonedData[3]) {
      if (clonedData[3].marker) {
        clonedData[3].marker.color = "#0F9D6B";
        clonedData[3].marker.line = { color: "#FFFFFF", width: 1.5 };
      }
      if (clonedData[3].textfont) {
        clonedData[3].textfont.color = "#0B7A53";
      }
    }
    if (clonedData[4]) {
      if (clonedData[4].marker) {
        clonedData[4].marker.color = "#2563EB";
        clonedData[4].marker.line = { color: "#FFFFFF", width: 1.5 };
      }
      if (clonedData[4].textfont) {
        clonedData[4].textfont.color = "#2563EB";
      }
    }
    if (Array.isArray(clonedLayout.annotations)) {
      if (clonedLayout.annotations[0]) {
        clonedLayout.annotations[0].bgcolor = "#14191F";
        clonedLayout.annotations[0].bordercolor = "#14191F";
        clonedLayout.annotations[0].font = {
          family: "Plus Jakarta Sans, sans-serif",
          size: 11,
          color: "#FFFFFF",
          weight: "bold"
        };
      }
      if (clonedLayout.annotations[1]) {
        clonedLayout.annotations[1].bgcolor = "#2563EB";
        clonedLayout.annotations[1].bordercolor = "#2563EB";
        clonedLayout.annotations[1].font = {
          family: "Plus Jakarta Sans, sans-serif",
          size: 11,
          color: "#FFFFFF",
          weight: "bold"
        };
      }
    }
    clonedLayout.hoverlabel = {
      bgcolor: "#14191F",
      bordercolor: "#14191F",
      font: { family: "Plus Jakarta Sans, sans-serif", size: 12, color: "#FFFFFF" }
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
<<<<<<< HEAD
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
=======

  const isDateZoomable = chartId === "chart-overview-main" || chartId === "chart-normalized";
  if (clonedLayout.xaxis) {
    clonedLayout.xaxis.fixedrange = (isDateZoomable || chartId === "chart-scatter") ? false : true;
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
    clonedLayout.xaxis.tickfont = { size: 12, color: "#1E293B" };
    clonedLayout.xaxis.gridcolor = "#EEF1F5";
  }
  if (clonedLayout.yaxis) {
<<<<<<< HEAD
    clonedLayout.yaxis.fixedrange = !zoomableModal;
    if (zoomableModal && modalYRange) {
      clonedLayout.yaxis.range = modalYRange;
      clonedLayout.yaxis.autorange = false;
      clonedLayout.yaxis.minallowed = modalYRange[0];
      clonedLayout.yaxis.maxallowed = modalYRange[1];
    }
=======
    clonedLayout.yaxis.fixedrange = (chartId === "chart-scatter") ? false : true;
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
    clonedLayout.yaxis.tickfont = {
      size: 12,
      color: chartId === "chart-overview-main" ? "#0B7A53" : "#111827"
    };
    clonedLayout.yaxis.gridcolor = "#ECEFF3";
  }
  if (clonedLayout.yaxis2) {
<<<<<<< HEAD
    clonedLayout.yaxis2.fixedrange = !zoomableModal;
    if (zoomableModal && modalY2Range) {
      clonedLayout.yaxis2.range = modalY2Range;
      clonedLayout.yaxis2.autorange = false;
      clonedLayout.yaxis2.minallowed = modalY2Range[0];
      clonedLayout.yaxis2.maxallowed = modalY2Range[1];
    }
=======
    clonedLayout.yaxis2.fixedrange = true;
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
    clonedLayout.yaxis2.showticklabels = true;
    clonedLayout.yaxis2.tickfont = { size: 12, color: "#2563EB" };
  }
  if (clonedLayout.yaxis3) {
    clonedLayout.yaxis3.fixedrange = true;
  }
  if (clonedLayout.yaxis3) {
    clonedLayout.yaxis3.fixedrange = true;
  }
  const marginMap = {
    "chart-overview-main": { t: 40, r: 112, b: 68, l: 84 },
    "chart-normalized": { t: 36, r: 162, b: 84, l: 72 },
    "chart-bar-yoy": { t: 44, r: 48, b: 84, l: 72 },
    "chart-scatter": { t: 36, r: 48, b: 88, l: 84 },
    "chart-boxplot": { t: 48, r: 48, b: 76, l: 72 },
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
<<<<<<< HEAD
  if (typeof detachChartZoom === "function") {
    detachChartZoom("fullscreen-chart-canvas");
  }
  Plotly.purge(canvasEl);
=======

  const zoomableModal = chartId === "chart-overview-main" || chartId === "chart-normalized" || chartId === "chart-scatter";
  const modalBaseAnnotations = Array.isArray(clonedLayout.annotations) ? clonedLayout.annotations.map((ann) => {
    const copy = Object.assign({}, ann);
    copy.opacity = 1;
    return copy;
  }) : [];

>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
  Plotly.newPlot(canvasEl, clonedData, clonedLayout, {
    responsive: true,
    displayModeBar: false,
    scrollZoom: false,
    doubleClick: zoomableModal ? false : undefined
  }).then(() => {
    if (zoomableModal) {
<<<<<<< HEAD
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
=======
      let dates = [];
      let seriesY = [];
      let seriesY2 = [];
      let computedXRange = null;
      let computedYRange = null;
      let initialXRange = clonedLayout.xaxis && clonedLayout.xaxis.range ? cloneRange(clonedLayout.xaxis.range) : null;
      let initialYRange = clonedLayout.yaxis && clonedLayout.yaxis.range ? cloneRange(clonedLayout.yaxis.range) : null;
      let initialY2Range = clonedLayout.yaxis2 && clonedLayout.yaxis2.range ? cloneRange(clonedLayout.yaxis2.range) : null;
      if (chartId === "chart-overview-main") {
        dates = clonedData[0] && Array.isArray(clonedData[0].x) ? clonedData[0].x : [];
        seriesY = clonedData[0] && Array.isArray(clonedData[0].y) ? [clonedData[0].y] : [];
        seriesY2 = clonedData[1] && Array.isArray(clonedData[1].y) ? [clonedData[1].y] : [];
      } else if (chartId === "chart-normalized") {
        const lineTraces = clonedData.filter((t) => t && t.type === "scatter" && typeof t.mode === "string" && t.mode.indexOf("lines") !== -1 && t.showlegend !== false);
        dates = lineTraces.length > 0 && Array.isArray(lineTraces[0].x) ? lineTraces[0].x : [];
        seriesY = lineTraces.map((t) => Array.isArray(t.y) ? t.y : []);
      } else if (chartId === "chart-scatter") {
        const markerTraces = clonedData.filter((t) => t && t.type === "scatter" && t.mode === "markers");
        let allX = [];
        let allY = [];
        markerTraces.forEach((t) => {
          if (Array.isArray(t.x)) {
            t.x.forEach((v) => {
              if (v !== null && v !== undefined && v !== "" && Number.isFinite(Number(v))) {
                allX.push(Number(v));
              }
            });
          }
          if (Array.isArray(t.y)) {
            t.y.forEach((v) => {
              if (v !== null && v !== undefined && v !== "" && Number.isFinite(Number(v))) {
                allY.push(Number(v));
              }
            });
          }
        });
        let minX = allX[0];
        let maxX = allX[0];
        for (let i = 1; i < allX.length; i++) {
          if (allX[i] < minX) {
            minX = allX[i];
          }
          if (allX[i] > maxX) {
            maxX = allX[i];
          }
        }
        let minY = allY[0];
        let maxY = allY[0];
        for (let i = 1; i < allY.length; i++) {
          if (allY[i] < minY) {
            minY = allY[i];
          }
          if (allY[i] > maxY) {
            maxY = allY[i];
          }
        }
        computedXRange = allX.length > 0 ? [minX, maxX] : null;
        computedYRange = allY.length > 0 ? [minY, maxY] : null;
        dates = [];
        seriesY = [];
        seriesY2 = [];
      }
      const inherited = chartZoomState.get(chartId);
      if (chartId === "chart-scatter") {
        initialXRange = (inherited && inherited.initialXRangeMs) ? cloneRange(inherited.initialXRangeMs) : computedXRange;
        initialYRange = (inherited && inherited.initialYRangeNum) ? cloneRange(inherited.initialYRangeNum) : computedYRange;
      } else {
        initialXRange = (inherited && inherited.initialXRangeMs) ? cloneRange(inherited.initialXRangeMs) : (clonedLayout.xaxis && clonedLayout.xaxis.range ? cloneRange(clonedLayout.xaxis.range) : null);
        initialYRange = (inherited && inherited.initialYRangeNum) ? cloneRange(inherited.initialYRangeNum) : (clonedLayout.yaxis && clonedLayout.yaxis.range ? cloneRange(clonedLayout.yaxis.range) : null);
      }
      initialY2Range = (inherited && inherited.initialY2RangeNum) ? cloneRange(inherited.initialY2RangeNum) : (clonedLayout.yaxis2 && clonedLayout.yaxis2.range ? cloneRange(clonedLayout.yaxis2.range) : null);
      const initialIsZoomed = !!(inherited && inherited.isZoomed);
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
      attachScrollZoom("fullscreen-chart-canvas", {
        isDateAxis: isDateModal,
        isDualAxis: chartId === "chart-overview-main",
<<<<<<< HEAD
        initialXRange: modalXRange,
        initialYRange: modalYRange,
        initialY2Range: modalY2Range,
        dates: sourceZoomState ? sourceZoomState.dates : [],
        seriesYList: modalSeriesYList,
        seriesY2List: modalSeriesY2List,
        baseTickvals: sourceZoomState ? sourceZoomState.baseTickvals : (clonedLayout.xaxis && clonedLayout.xaxis.tickvals ? clonedLayout.xaxis.tickvals : []),
        baseTicktext: sourceZoomState ? sourceZoomState.baseTicktext : (clonedLayout.xaxis && clonedLayout.xaxis.ticktext ? clonedLayout.xaxis.ticktext : [])
=======
        initialXRange: initialXRange,
        initialYRange: initialYRange,
        initialY2Range: initialY2Range,
        dates: dates,
        seriesY: seriesY,
        seriesY2: seriesY2,
        baseTickvals: (inherited && inherited.baseTickvals && inherited.baseTickvals.length > 0) ? inherited.baseTickvals.slice() : (clonedLayout.xaxis && clonedLayout.xaxis.tickvals ? clonedLayout.xaxis.tickvals.slice() : []),
        baseTicktext: (inherited && inherited.baseTicktext && inherited.baseTicktext.length > 0) ? inherited.baseTicktext.slice() : (clonedLayout.xaxis && clonedLayout.xaxis.ticktext ? clonedLayout.xaxis.ticktext.slice() : []),
        baseAnnotations: modalBaseAnnotations,
        initialIsZoomed: initialIsZoomed
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
      });
    }
  });
}
<<<<<<< HEAD
=======

function cleanupModalZoomState() {
  const canvasEl = document.getElementById("fullscreen-chart-canvas");
  if (canvasEl && chartZoomState.has("fullscreen-chart-canvas")) {
    const state = chartZoomState.get("fullscreen-chart-canvas");
    if (state && typeof state.cleanupFn === "function") {
      state.cleanupFn();
      chartZoomState.delete("fullscreen-chart-canvas");
    }
  }
}

>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
function closeChartModal() {
  const modalEl = document.getElementById("chart-fullscreen-modal");
  const canvasEl = document.getElementById("fullscreen-chart-canvas");
  const resetBtn = document.getElementById("btn-reset-zoom-modal");
  if (typeof detachChartZoom === "function") {
    detachChartZoom("fullscreen-chart-canvas");
  }
  if (modalEl) modalEl.classList.add("hidden");
  document.body.classList.remove("overflow-hidden");
  cleanupModalZoomState();
  if (canvasEl) Plotly.purge(canvasEl);
  if (resetBtn) resetBtn.classList.add("hidden");
  if (window.ChartUX) ChartUX.releaseFocus();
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