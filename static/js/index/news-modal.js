function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}
function safeHttpUrl(url) {
  try {
    const u = new URL(url);
    return u.protocol === "http:" || u.protocol === "https:" ? url : "";
  } catch {
    return "";
  }
}
function openNewsAnalysisModal(komoditas, tanggalIso) {
  const modalEl = document.getElementById("news-analysis-modal");
  const titleEl = document.getElementById("news-modal-title");
  const subEl = document.getElementById("news-modal-subtitle");
  const bodyEl = document.getElementById("news-modal-body");
  const metaEl = document.getElementById("news-modal-meta");
  if (!modalEl || !titleEl || !subEl || !bodyEl || !metaEl) return;
  titleEl.textContent = komoditas;
  subEl.textContent = tanggalIso ? "Observasi tanggal " + tanggalIso : "Observasi terbaru";
  bodyEl.innerHTML = '<p class="text-xs font-medium text-slate-600 py-8 text-center">Menganalisis berita dan pergerakan kurs...</p>';
  metaEl.textContent = "Memproses TF-IDF Cosine Similarity...";
  modalEl.classList.remove("hidden");
  document.body.classList.add("overflow-hidden");
  const params = new URLSearchParams({ komoditas: komoditas });
  if (tanggalIso) params.set("tanggal", tanggalIso);
  fetch(analyzeNewsEndpoint + "?" + params.toString(), {
    headers: { "X-Requested-With": "XMLHttpRequest" }
  })
    .then(async (resp) => {
      const contentType = resp.headers.get("content-type") || "";
      if (!contentType.includes("application/json")) {
        throw new Error("Respons server tidak valid. Pastikan sesi login masih aktif.");
      }
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.error || "Gagal memuat analisis berita.");
      return data;
    })
    .then((data) => {
      titleEl.textContent = data.komoditas + " — " + data.arah_label;
      subEl.textContent =
        data.tanggal +
        " • Rp " + data.harga_idr +
        " ($" + data.harga_usd +
        ") • Kurs Rp " + data.kurs_usd_idr;
      metaEl.textContent =
        "Dianalisis dari " + data.jumlah_berita_dianalisis +
        " artikel (total " + data.total_berita_db + " berita di database).";
      const badgeBg = data.is_flat ? "#f1f5f9" : (data.is_up ? "#dcfce7" : "#fee2e2");
      const badgeColor = data.is_flat ? "#334155" : (data.is_up ? "#166534" : "#991b1b");
      const barColor = data.is_flat ? "#64748b" : (data.is_up ? "#16a34a" : "#dc2626");
      let html =
        '<div class="p-3.5 rounded-xl border" style="background-color: #f8fafc; border-color: #e2e8f0;">' +
        '<div class="flex flex-wrap items-center gap-2 mb-2 text-[11px] font-extrabold tabular-nums">' +
        '<span class="px-2.5 py-0.5 rounded-full" style="background-color:' + badgeBg + '; color:' + badgeColor + ';">IDR ' + escapeHtml(data.ret_idr) + '</span>' +
        '<span class="px-2.5 py-0.5 rounded-full" style="background-color: #ffffff; border: 1px solid #cbd5e1; color: #0f172a;">USD ' + escapeHtml(data.ret_usd) + '</span>' +
        '<span class="px-2.5 py-0.5 rounded-full" style="background-color: #ffffff; border: 1px solid #cbd5e1; color: #0f172a;">Kurs ' + escapeHtml(data.ret_kurs) + '</span>' +
        '</div>' +
        '<p class="text-xs font-medium text-slate-700 leading-relaxed">' + escapeHtml(data.ringkasan) + '</p>' +
        '</div>';
      html += '<div class="space-y-3">';
      (data.kemungkinan || []).forEach((item) => {
        html +=
          '<div class="p-3.5 rounded-xl border border-slate-200 bg-white">' +
          '<div class="flex items-center justify-between gap-2 mb-1.5">' +
          '<p class="text-xs sm:text-sm font-extrabold text-[#0F172A]">' + escapeHtml(item.tema) + '</p>' +
          '<span class="text-xs font-extrabold tabular-nums shrink-0" style="color:' + barColor + ';">' + escapeHtml(item.probabilitas) + '%</span>' +
          '</div>' +
          '<div class="w-full rounded-full" style="height: 6px; background-color: #e2e8f0; overflow: hidden;">' +
          '<div style="height: 6px; width:' + Math.min(100, Math.max(0, Number(item.probabilitas) || 0)) + '%; background-color:' + barColor + ';"></div>' +
          '</div>' +
          '<p class="text-xs font-medium text-slate-600 mt-2 leading-relaxed">' + escapeHtml(item.penjelasan) + '</p>';
        if (item.berita && item.berita.length > 0) {
          html += '<div class="mt-2.5 space-y-1.5 pt-2 border-t border-slate-100">';
          item.berita.forEach((art) => {
            html +=
              '<a href="' + escapeHtml(safeHttpUrl(art.url)) + '" target="_blank" rel="noopener noreferrer" ' +
              'class="block p-2 rounded-lg hover:bg-slate-100 transition" style="background-color: #f8fafc;">' +
              '<p class="text-xs font-bold text-[#0F172A] leading-snug">' + escapeHtml(art.judul) + '</p>' +
              '<p class="text-[10px] font-medium text-slate-500 mt-0.5">' +
              escapeHtml(art.penerbit) + ' • ' + escapeHtml(art.tanggal) + ' • ' +
              escapeHtml(art.sentimen) + ' • Relevansi ' + escapeHtml(art.relevansi) + '%</p>' +
              '</a>';
          });
          html += '</div>';
        }
        html += '</div>';
      });
      html += '</div>';
      if (data.sentimen_kontra && data.sentimen_kontra.length > 0) {
        html +=
          '<div class="p-3.5 rounded-xl border border-slate-200" style="background-color: #f8fafc;">' +
          '<p class="text-xs font-extrabold text-[#0F172A] mb-2">Berita dengan Arah Berlawanan (Sentimen Kontra)</p>' +
          '<div class="space-y-1.5">';
        data.sentimen_kontra.forEach((art) => {
          html +=
            '<a href="' + escapeHtml(safeHttpUrl(art.url)) + '" target="_blank" rel="noopener noreferrer" ' +
            'class="block p-2 rounded-lg bg-white border border-slate-200 hover:bg-slate-50 transition">' +
            '<p class="text-xs font-bold text-[#0F172A] leading-snug">' + escapeHtml(art.judul) + '</p>' +
            '<p class="text-[10px] font-medium text-slate-500 mt-0.5">' +
            escapeHtml(art.penerbit) + ' • ' + escapeHtml(art.tanggal) + ' • ' + escapeHtml(art.sentimen) + '</p>' +
            '</a>';
        });
        html += '</div></div>';
      }
      bodyEl.innerHTML = html;
    })
    .catch((err) => {
      bodyEl.innerHTML =
        '<div class="p-4 rounded-xl border border-rose-200" style="background-color: #fff1f2; color: #9f1239;">' +
        '<p class="text-xs font-bold">' + escapeHtml(err.message) + '</p></div>';
      metaEl.textContent = "Terjadi kesalahan saat menganalisis berita.";
    });
}
function closeNewsAnalysisModal() {
  const modalEl = document.getElementById("news-analysis-modal");
  if (modalEl) modalEl.classList.add("hidden");
  document.body.classList.remove("overflow-hidden");
}
document.querySelectorAll(".sync-latest-form").forEach((formEl) => {
  const btn = formEl.querySelector('button[type="submit"]');
  if (btn && !btn.dataset.originalText) {
    btn.dataset.originalText = btn.textContent.trim();
  }
  formEl.addEventListener("submit", () => {
    if (btn) {
      btn.disabled = true;
      btn.textContent = "Menyinkronkan...";
    }
  });
});
window.addEventListener("pageshow", () => {
  document.querySelectorAll('.sync-latest-form button[type="submit"]').forEach((btn) => {
    btn.disabled = false;
    if (btn.dataset.originalText) {
      btn.textContent = btn.dataset.originalText;
    }
  });
});