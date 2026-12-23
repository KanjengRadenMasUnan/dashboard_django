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

  cleanupModalZoomState();
  Plotly.purge(canvasEl);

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
    if (clonedData[0] && clonedData[0].marker) {
      clonedData[0].marker.color = "#0F172A";
    }
    if (clonedData[1] && clonedData[1].line) {
      clonedData[1].line.color = "#0072B2";
    }
    if (clonedData[1] && clonedData[1].marker) {
      clonedData[1].marker.color = "#0072B2";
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

  const zoomableModal = chartId === "chart-overview-main" || chartId === "chart-normalized" || chartId === "chart-scatter";
  const modalBaseAnnotations = Array.isArray(clonedLayout.annotations) ? clonedLayout.annotations.map((ann) => {
    const copy = Object.assign({}, ann);
    copy.opacity = 1;
    return copy;
  }) : [];

  Plotly.newPlot(canvasEl, clonedData, clonedLayout, {
    responsive: true,
    displayModeBar: false,
    scrollZoom: zoomableModal,
    doubleClick: zoomableModal ? false : undefined
  }).then(() => {
    if (zoomableModal) {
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
      attachScrollZoom("fullscreen-chart-canvas", {
        isDateAxis: chartId === "chart-overview-main" || chartId === "chart-normalized",
        isDualAxis: chartId === "chart-overview-main",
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
      });
    }
  });
}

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

function closeChartModal() {
  const modalEl = document.getElementById("chart-fullscreen-modal");
  const canvasEl = document.getElementById("fullscreen-chart-canvas");
  const resetBtn = document.getElementById("btn-reset-zoom-modal");
  if (modalEl) modalEl.classList.add("hidden");
  document.body.classList.remove("overflow-hidden");
  cleanupModalZoomState();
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
