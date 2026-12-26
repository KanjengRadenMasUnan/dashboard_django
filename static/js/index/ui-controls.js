const TAB_STORAGE_KEY = "macrokurs_active_analysis_tab";
const DIST_STORAGE_KEY = "macrokurs_active_dist_mode";
const SCATTER_STORAGE_KEY = "macrokurs_active_scatter_mode";
const VALID_ANALYSIS_TABS = ["norm", "yoy", "scatter", "dist"];
const VALID_DIST_MODES = ["box", "hist"];
const VALID_SCATTER_MODES = ["idr", "usd", "return"];
function safeStorageGet(key) {
  try {
    return window.sessionStorage ? window.sessionStorage.getItem(key) : null;
  } catch (err) {
    return null;
  }
}
function safeStorageSet(key, val) {
  try {
    if (window.sessionStorage) {
      window.sessionStorage.setItem(key, val);
    }
  } catch (err) {
  }
}
function resizeChartById(id) {
  if (typeof Plotly === "undefined" || !Plotly.Plots || typeof Plotly.Plots.resize !== "function") {
    return;
  }
  const el = document.getElementById(id);
  if (el && Array.isArray(el.data) && el.data.length > 0) {
    Plotly.Plots.resize(el);
  }
}
function getActiveExplorerChartId() {
  const normPanel = document.getElementById("tab-panel-norm");
  if (normPanel && !normPanel.classList.contains("hidden")) {
    return "chart-normalized";
  }
  const yoyPanel = document.getElementById("tab-panel-yoy");
  if (yoyPanel && !yoyPanel.classList.contains("hidden")) {
    return "chart-bar-yoy";
  }
  const scatterPanel = document.getElementById("tab-panel-scatter");
  if (scatterPanel && !scatterPanel.classList.contains("hidden")) {
    return "chart-scatter";
  }
  const distPanel = document.getElementById("tab-panel-dist");
  if (distPanel && !distPanel.classList.contains("hidden")) {
    const histEl = document.getElementById("chart-histogram");
    return histEl && !histEl.classList.contains("hidden") ? "chart-histogram" : "chart-boxplot";
  }
  return null;
}
function updateScatterAriaPressed(activeMode) {
  const map = {
    idr: "btn-scatter-idr",
    usd: "btn-scatter-usd",
    return: "btn-scatter-return"
  };
  Object.keys(map).forEach((key) => {
    const btn = document.getElementById(map[key]);
    if (btn) {
      btn.setAttribute("aria-pressed", key === activeMode ? "true" : "false");
    }
  });
}
function openFilterPopup() {
  const backdrop = document.getElementById("filter-popup-backdrop");
  const popup = document.getElementById("filter-popup");
  if (backdrop) backdrop.classList.remove("hidden");
  if (popup) {
    popup.classList.remove("hidden");
    requestAnimationFrame(() => {
      popup.classList.remove("scale-95", "opacity-0");
      popup.classList.add("scale-100", "opacity-100");
    });
  }
  document.body.classList.add("overflow-hidden");
}
function closeFilterPopup() {
  const backdrop = document.getElementById("filter-popup-backdrop");
  const popup = document.getElementById("filter-popup");
  if (popup) {
    popup.classList.remove("scale-100", "opacity-100");
    popup.classList.add("scale-95", "opacity-0");
    setTimeout(() => {
      popup.classList.add("hidden");
      if (backdrop) backdrop.classList.add("hidden");
      document.body.classList.remove("overflow-hidden");
    }, 300);
  } else {
    if (backdrop) backdrop.classList.add("hidden");
    document.body.classList.remove("overflow-hidden");
  }
}
const filterTahunEl = document.getElementById("filter-tahun");
const filterStartEl = document.getElementById("filter-start-date");
const filterEndEl = document.getElementById("filter-end-date");
if (filterTahunEl && filterStartEl && filterEndEl) {
  filterTahunEl.addEventListener("change", () => {
    filterStartEl.value = "";
    filterEndEl.value = "";
  });
  filterStartEl.addEventListener("change", () => {
    filterTahunEl.value = "Semua";
  });
  filterEndEl.addEventListener("change", () => {
    filterTahunEl.value = "Semua";
  });
}
function openUploadModal() {
  const modalEl = document.getElementById("upload-modal");
  if (!modalEl) return;
  modalEl.classList.remove("hidden");
  document.body.classList.add("overflow-hidden");
}
function closeUploadModal() {
  const modalEl = document.getElementById("upload-modal");
  if (!modalEl) return;
  modalEl.classList.add("hidden");
  document.body.classList.remove("overflow-hidden");
}
function switchObsTab(mode) {
  const recentList = document.getElementById("obs-list-recent");
  const extremeList = document.getElementById("obs-list-extreme");
  const btnRecent = document.getElementById("btn-obs-recent");
  const btnExtreme = document.getElementById("btn-obs-extreme");
  if (!recentList || !extremeList || !btnRecent || !btnExtreme) return;
  if (mode === "recent") {
    recentList.classList.remove("hidden");
    extremeList.classList.add("hidden");
    btnRecent.className = "py-1 rounded-full bg-white text-[#0F172A] shadow-2xs transition cursor-pointer";
    btnExtreme.className = "py-1 rounded-full text-slate-600 hover:text-[#0F172A] transition cursor-pointer";
  } else {
    extremeList.classList.remove("hidden");
    recentList.classList.add("hidden");
    btnExtreme.className = "py-1 rounded-full bg-white text-[#0F172A] shadow-2xs transition cursor-pointer";
    btnRecent.className = "py-1 rounded-full text-slate-600 hover:text-[#0F172A] transition cursor-pointer";
  }
}
function switchAnalysisTab(tabKey, options) {
  const activeKey = VALID_ANALYSIS_TABS.indexOf(tabKey) !== -1 ? tabKey : "norm";
  const activeBtnClass = "px-3 py-1.5 rounded-xl bg-white text-[#0072B2] shadow-2xs text-xs font-bold transition cursor-pointer";
  const inactiveBtnClass = "px-3 py-1.5 rounded-xl text-slate-700 hover:text-[#0F172A] text-xs font-bold transition cursor-pointer";
  const shouldPersist = !(options && options.persist === false);
  VALID_ANALYSIS_TABS.forEach((key) => {
    const panel = document.getElementById("tab-panel-" + key);
    const btn = document.getElementById("tab-btn-" + key);
    if (!panel || !btn) return;
    const isActive = key === activeKey;
    if (isActive) {
      panel.classList.remove("hidden");
      btn.className = activeBtnClass;
      btn.setAttribute("aria-selected", "true");
      btn.setAttribute("tabindex", "0");
    } else {
      panel.classList.add("hidden");
      btn.className = inactiveBtnClass;
      btn.setAttribute("aria-selected", "false");
      btn.setAttribute("tabindex", "-1");
    }
  });
  if (shouldPersist) {
    safeStorageSet(TAB_STORAGE_KEY, activeKey);
    if (window.history && typeof window.history.replaceState === "function") {
      const base = window.location.pathname + window.location.search;
      const nextUrl = activeKey === "norm" ? base : base + "#" + activeKey;
      window.history.replaceState(null, "", nextUrl);
    }
  }
  let targetId = "chart-normalized";
  if (activeKey === "yoy") {
    targetId = "chart-bar-yoy";
  } else if (activeKey === "scatter") {
    targetId = "chart-scatter";
  } else if (activeKey === "dist") {
    const histEl = document.getElementById("chart-histogram");
    targetId = histEl && !histEl.classList.contains("hidden") ? "chart-histogram" : "chart-boxplot";
  }
  const targetEl = document.getElementById(targetId);
  if (targetEl && !targetEl.getAttribute("data-initialized")) {
    if (activeKey === "yoy" && typeof renderYoyChart === "function") {
      renderYoyChart();
    } else if (activeKey === "scatter" && typeof renderScatterChart === "function") {
      renderScatterChart(currentScatterMode || "idr");
    } else if (activeKey === "dist" && typeof renderDistCharts === "function") {
      renderDistCharts();
    }
  }
  window.requestAnimationFrame(() => {
    resizeChartById(targetId);
  });
}
function switchDistChart(mode, options) {
  const activeMode = VALID_DIST_MODES.indexOf(mode) !== -1 ? mode : "box";
  const boxEl = document.getElementById("chart-boxplot");
  const histEl = document.getElementById("chart-histogram");
  const btnBox = document.getElementById("btn-dist-box");
  const btnHist = document.getElementById("btn-dist-hist");
  const shouldPersist = !(options && options.persist === false);
  if (!boxEl || !histEl || !btnBox || !btnHist) return;
  if (activeMode === "box") {
    boxEl.classList.remove("hidden");
    histEl.classList.add("hidden");
    btnBox.className = "px-3 py-0.5 rounded-full bg-white text-[#0F172A] shadow-2xs cursor-pointer";
    btnHist.className = "px-3 py-0.5 rounded-full text-slate-600 cursor-pointer";
    btnBox.setAttribute("aria-pressed", "true");
    btnHist.setAttribute("aria-pressed", "false");
  } else {
    histEl.classList.remove("hidden");
    boxEl.classList.add("hidden");
    btnHist.className = "px-3 py-0.5 rounded-full bg-white text-[#0F172A] shadow-2xs cursor-pointer";
    btnBox.className = "px-3 py-0.5 rounded-full text-slate-600 cursor-pointer";
    btnHist.setAttribute("aria-pressed", "true");
    btnBox.setAttribute("aria-pressed", "false");
  }
  const targetEl = document.getElementById(activeMode === "box" ? "chart-boxplot" : "chart-histogram");
  if (targetEl && !targetEl.getAttribute("data-initialized") && typeof renderDistCharts === "function") {
    renderDistCharts(activeMode);
  }
  if (shouldPersist) {
    safeStorageSet(DIST_STORAGE_KEY, activeMode);
  }
  const targetId = activeMode === "box" ? "chart-boxplot" : "chart-histogram";
  window.requestAnimationFrame(() => {
    resizeChartById(targetId);
  });
}
function openActiveDistModal() {
  const histEl = document.getElementById("chart-histogram");
  const isHistVisible = histEl && !histEl.classList.contains("hidden");
  if (isHistVisible) {
    openChartModal(
      "chart-histogram",
      "Fluktuasi Harga Harian — Histogram (Daily Return %)",
      "Frekuensi perubahan persentase harga harian antar komoditas."
    );
  } else {
    openChartModal(
      "chart-boxplot",
      "Fluktuasi Harga Harian — Boxplot (Daily Return %)",
      "Sebaran kuartil dan lonjakan ekstrem harian antar komoditas."
    );
  }
}
function restoreExplorerState() {
  const rawHash = (window.location.hash || "").replace(/^#/, "");
  const storedTab = safeStorageGet(TAB_STORAGE_KEY);
  const savedTab = VALID_ANALYSIS_TABS.indexOf(rawHash) !== -1
    ? rawHash
    : (VALID_ANALYSIS_TABS.indexOf(storedTab) !== -1 ? storedTab : "norm");
  const storedDist = safeStorageGet(DIST_STORAGE_KEY);
  const savedDist = VALID_DIST_MODES.indexOf(storedDist) !== -1 ? storedDist : "box";
  switchDistChart(savedDist, { persist: false });
  const scatterBtnMap = {
    idr: "btn-scatter-idr",
    usd: "btn-scatter-usd",
    return: "btn-scatter-return"
  };
  Object.keys(scatterBtnMap).forEach((modeKey) => {
    const btn = document.getElementById(scatterBtnMap[modeKey]);
    if (btn) {
      btn.addEventListener("click", () => {
        safeStorageSet(SCATTER_STORAGE_KEY, modeKey);
        updateScatterAriaPressed(modeKey);
      });
    }
  });
  const storedScatter = safeStorageGet(SCATTER_STORAGE_KEY);
  if (VALID_SCATTER_MODES.indexOf(storedScatter) !== -1 && typeof switchScatterMode === "function") {
    switchScatterMode(storedScatter);
    updateScatterAriaPressed(storedScatter);
  } else {
    updateScatterAriaPressed("idr");
  }
  switchAnalysisTab(savedTab, { persist: false });
}
document.addEventListener("DOMContentLoaded", restoreExplorerState);
window.addEventListener("resize", () => {
  const activeChartId = getActiveExplorerChartId();
  if (activeChartId) {
    resizeChartById(activeChartId);
  }
});
document.querySelectorAll("[data-bg]").forEach((el) => {
  el.style.backgroundColor = el.dataset.bg;
});