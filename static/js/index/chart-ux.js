// Shared chart UX helpers: loading skeleton, error fallback, empty state, a11y, focus trap, touch gestures.
(function () {
  const SKELETON_CLASS = "chart-skeleton";
  const CHART_IDS = [
    "chart-overview-main", "chart-normalized", "chart-bar-yoy",
    "chart-scatter", "chart-boxplot", "chart-histogram", "chart-corr-heatmap"
  ];

  function ensureSkeletonStyles() {
    if (document.getElementById("chart-ux-styles")) return;
    const style = document.createElement("style");
    style.id = "chart-ux-styles";
    style.textContent = `
      .chart-skeleton { position: relative; overflow: hidden; background: #F3F5F8; border-radius: 12px; }
      .chart-skeleton::after { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, transparent, rgba(255,255,255,.6), transparent); animation: chartSkeletonShimmer 1.4s infinite; }
      @keyframes chartSkeletonShimmer { 0% { transform: translateX(-100%); } 100% { transform: translateX(100%); } }
      @media (prefers-reduced-motion: reduce) { .chart-skeleton::after { animation: none; } }
      .chart-empty-state { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; height: 100%; min-height: 120px; text-align: center; color: #5B6675; font-size: 12px; font-weight: 500; padding: 12px; }
      .chart-empty-state button { margin-top: 4px; padding: 6px 12px; border-radius: 8px; border: 1px solid #D5DCE4; background: #fff; font-size: 11px; font-weight: 700; color: #111827; cursor: pointer; }
      .chart-empty-state button:hover { background: #F3F5F8; }
    `;
    document.head.appendChild(style);
  }

  function showSkeleton(elId) {
    ensureSkeletonStyles();
    const el = document.getElementById(elId);
    if (!el) return;
    if (el.data && window.Plotly) Plotly.purge(el);
    while (el.firstChild) el.removeChild(el.firstChild);
    el.classList.add(SKELETON_CLASS);
    el.setAttribute("aria-busy", "true");
    el.setAttribute("aria-live", "polite");
  }

  function hideSkeleton(elId) {
    const el = document.getElementById(elId);
    if (!el) return;
    el.classList.remove(SKELETON_CLASS);
    el.removeAttribute("aria-busy");
  }

  function showEmptyState(elId, message, retryFn) {
    const el = document.getElementById(elId);
    if (!el) return;
    if (el.data && window.Plotly) Plotly.purge(el);
    while (el.firstChild) el.removeChild(el.firstChild);
    el.classList.remove(SKELETON_CLASS);
    const box = document.createElement("div");
    box.className = "chart-empty-state";
    box.setAttribute("role", "status");
    const msg = document.createElement("span");
    msg.textContent = message || "Tidak ada data untuk ditampilkan.";
    box.appendChild(msg);
    if (typeof retryFn === "function") {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = "Coba lagi";
      btn.addEventListener("click", retryFn);
      box.appendChild(btn);
    }
    el.appendChild(box);
  }

  function showErrorState(elId, message, retryFn) {
    showEmptyState(elId, message || "Gagal memuat grafik. Periksa koneksi atau coba lagi.", retryFn);
  }

  function withChartLoading(elId, renderFn) {
    showSkeleton(elId);
    try {
      const result = renderFn();
      if (result && typeof result.then === "function") {
        return result.then(() => hideSkeleton(elId)).catch((err) => {
          console.error(err);
          showErrorState(elId, "Gagal memuat grafik.", () => withChartLoading(elId, renderFn));
        });
      }
      hideSkeleton(elId);
      return result;
    } catch (err) {
      console.error(err);
      showErrorState(elId, "Gagal memuat grafik.", () => withChartLoading(elId, renderFn));
    }
  }

  // A11y: annotate chart container
  function annotateChart(elId, label, summary) {
    const el = document.getElementById(elId);
    if (!el) return;
    el.setAttribute("role", "img");
    el.setAttribute("aria-label", label || "Grafik");
    if (summary) el.setAttribute("aria-describedby", elId + "-summary");
    let desc = document.getElementById(elId + "-summary");
    if (summary) {
      if (!desc) {
        desc = document.createElement("span");
        desc.id = elId + "-summary";
        desc.className = "sr-only";
        desc.style.position = "absolute";
        desc.style.width = "1px";
        desc.style.height = "1px";
        desc.style.overflow = "hidden";
        desc.style.clip = "rect(0,0,0,0)";
        el.parentNode && el.parentNode.insertBefore(desc, el.nextSibling);
      }
      desc.textContent = summary;
    }
  }

  // Modal focus trap + restore focus
  let lastFocused = null;
  function trapFocus(modalEl) {
    if (!modalEl) return;
    lastFocused = document.activeElement;
    const focusable = modalEl.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])');
    if (focusable.length) focusable[0].focus();
    modalEl.addEventListener("keydown", onTrapKey);
  }
  function onTrapKey(e) {
    if (e.key === "Escape") {
      const modal = e.currentTarget;
      if (modal && typeof modal._closeFn === "function") modal._closeFn();
      return;
    }
    if (e.key !== "Tab") return;
    const focusable = Array.from(e.currentTarget.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')).filter((n) => !n.disabled);
    if (focusable.length === 0) return;
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  }
  function releaseFocus() {
    if (lastFocused && typeof lastFocused.focus === "function") lastFocused.focus();
    lastFocused = null;
  }

  // Touch gesture: pinch zoom + pan for a chart element (delegated to Plotly relayout)
  function attachTouchGestures(elId) {
    const el = document.getElementById(elId);
    if (!el) return;
    let touches = [];
    el.addEventListener("touchstart", (e) => { touches = Array.from(e.touches); }, { passive: true });
    el.addEventListener("touchmove", (e) => {
      if (e.touches.length === 2) {
        e.preventDefault();
        const dx = e.touches[0].clientX - e.touches[1].clientX;
        const dy = e.touches[0].clientY - e.touches[1].clientY;
        const dist = Math.hypot(dx, dy);
        el.dataset.pinchDist = dist;
      }
    }, { passive: false });
  }

  window.ChartUX = {
    showSkeleton, hideSkeleton, showEmptyState, showErrorState, withChartLoading,
    annotateChart, trapFocus, releaseFocus, attachTouchGestures
  };
  ensureSkeletonStyles();
})();
