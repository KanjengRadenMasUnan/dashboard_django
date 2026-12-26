const FILTER_SYNC_KEYS = ["tahun", "start-date", "end-date"];

function initFilterSync(prefix) {
  const tahunEl = document.getElementById(`${prefix}-tahun`);
  const startEl = document.getElementById(`${prefix}-start-date`);
  const endEl = document.getElementById(`${prefix}-end-date`);
  if (!tahunEl || !startEl || !endEl) return;

  tahunEl.addEventListener("change", () => {
    startEl.value = "";
    endEl.value = "";
  });
  startEl.addEventListener("change", () => {
    tahunEl.value = "Semua";
  });
  endEl.addEventListener("change", () => {
    tahunEl.value = "Semua";
  });
}

document.querySelectorAll("[id$='-tahun']").forEach((el) => {
  const prefix = el.id.replace(/-tahun$/, "");
  initFilterSync(prefix);
});
