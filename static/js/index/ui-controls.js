function toggleFilterDrawer() {
  const el = document.getElementById("filter-drawer");
  if (el) el.classList.toggle("hidden");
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

function switchAnalysisTab(tabKey) {
  const tabs = ["norm", "yoy", "scatter", "dist"];
  const activeBtnClass = "px-3 py-1.5 rounded-xl bg-white text-[#0072B2] shadow-2xs text-xs font-bold transition cursor-pointer";
  const inactiveBtnClass = "px-3 py-1.5 rounded-xl text-slate-700 hover:text-[#0F172A] text-xs font-bold transition cursor-pointer";

  tabs.forEach((key) => {
    const panel = document.getElementById("tab-panel-" + key);
    const btn = document.getElementById("tab-btn-" + key);
    if (!panel || !btn) return;

    if (key === tabKey) {
      panel.classList.remove("hidden");
      btn.className = activeBtnClass;
    } else {
      panel.classList.add("hidden");
      btn.className = inactiveBtnClass;
    }
  });

  if (tabKey === "norm") {
    const el = document.getElementById("chart-normalized");
    if (el && el.data) Plotly.Plots.resize(el);
  } else if (tabKey === "yoy") {
    const el = document.getElementById("chart-bar-yoy");
    if (el && el.data) Plotly.Plots.resize(el);
  } else if (tabKey === "scatter") {
    const el = document.getElementById("chart-scatter");
    if (el && el.data) Plotly.Plots.resize(el);
  } else if (tabKey === "dist") {
    const isHist = !document.getElementById("chart-histogram").classList.contains("hidden");
    const el = document.getElementById(isHist ? "chart-histogram" : "chart-boxplot");
    if (el && el.data) Plotly.Plots.resize(el);
  }
}

function switchDistChart(mode) {
  const boxEl = document.getElementById("chart-boxplot");
  const histEl = document.getElementById("chart-histogram");
  const btnBox = document.getElementById("btn-dist-box");
  const btnHist = document.getElementById("btn-dist-hist");
  if (!boxEl || !histEl || !btnBox || !btnHist) return;

  if (mode === "box") {
    boxEl.classList.remove("hidden");
    histEl.classList.add("hidden");
    btnBox.className = "px-3 py-0.5 rounded-full bg-white text-[#0F172A] shadow-2xs cursor-pointer";
    btnHist.className = "px-3 py-0.5 rounded-full text-slate-600 cursor-pointer";
    if (boxEl.data) Plotly.Plots.resize(boxEl);
  } else {
    histEl.classList.remove("hidden");
    boxEl.classList.add("hidden");
    btnHist.className = "px-3 py-0.5 rounded-full bg-white text-[#0F172A] shadow-2xs cursor-pointer";
    btnBox.className = "px-3 py-0.5 rounded-full text-slate-600 cursor-pointer";
    if (histEl.data) Plotly.Plots.resize(histEl);
  }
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

document.querySelectorAll("[data-bg]").forEach((el) => {
  el.style.backgroundColor = el.dataset.bg;
});
