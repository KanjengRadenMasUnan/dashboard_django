# Rencana Perbaikan Struktur UI — Dashboard Django MacroKurs

## Gambaran Arsitektur Saat Ini

```
base.html (shell: sidebar, nav, user menu, search)
├── index.html
│   ├── bento_commodities.html
│   ├── hero.html
│   ├── bento_observations.html
│   ├── bento_summary.html
│   ├── explorer.html
│   └── modals.html
├── eda.html
├── insight.html
├── about.html
└── login.html (standalone, tidak extend base)
```

JS terpencar: `shell.js`, `eda.js`, `index/*.js` (8 file). CSS: Tailwind v4 + `input.css` dengan custom classes `mk-*`.

---

## Masalah Struktur & Pola Inkonsisten

### 1. Duplikasi Form Filter (HIGH impact, LOW risk)
Form filter identik di `index.html`, `eda.html`, `insight.html` — hanya beda ID prefix (`filter-`, `eda-filter-`, `insight-filter-`). ~60 baris duplikat per halaman.

**Sebelum** (`index.html`):
```html
<div class="lg:col-span-2">
  <label for="filter-start-date" ...>Dari Tanggal</label>
  <input id="filter-start-date" type="date" name="start_date" ... />
</div>
<!-- diulang 5x dengan ID berbeda di eda.html & insight.html -->
```

**Sesudah** — buat `dashboard/templates/dashboard/partials/filter_form.html`:
```html
{% with prefix=filter_prefix|default:"filter" %}
<div class="lg:col-span-2">
  <label for="{{ prefix }}-start-date" ...>Dari Tanggal</label>
  <input id="{{ prefix }}-start-date" type="date" name="start_date" ... />
</div>
<!-- ... -->
{% endwith %}
```
Panggil: `{% include "dashboard/partials/filter_form.html" with filter_prefix="eda" %}`

### 2. Login Standalone (MEDIUM impact, LOW risk)
`login.html` tidak extend `base.html`, duplikasi head/font/css. Tidak konsisten dengan shell.

**Sebelum**: full HTML document sendiri.
**Sesudah**: `{% extends "dashboard/base.html" %}` + `{% block content %}` dengan layout centered. Hapus duplikasi `<head>`.

### 3. Inline JS di Template (MEDIUM impact, MEDIUM risk)
`insight.html` dan `index.html` punya `<script>` inline untuk filter sync. `eda.js` dan `ui-controls.js` duplikasi logika filter tahun/tanggal.

**Sebelum** (`insight.html` baris 117-133):
```html
<script>
  const insightTahunEl = document.getElementById("insight-filter-tahun");
  ...
</script>
```

**Sesudah**: pindah ke `static/js/index/filter-sync.js`, include di base.html. Hapus inline script.

### 4. Kartu Tidak Konsisten (LOW impact, LOW risk)
`mk-bento-card`, `mk-bento-card-compact`, `mk-portfolio-strip`, `mk-kurs-card` — 4 varian kartu dengan padding/border berbeda. Beberapa pakai `p-5`, `p-4`, `p-6` tanpa pola.

**Sebelum**: `<div class="mk-bento-card p-5">` vs `<div class="mk-bento-card-compact">` vs `<div class="mk-portfolio-strip p-3 sm:p-4">`
**Sesudah**: standarisasi ke 2 varian: `mk-card` (default p-5) dan `mk-card-compact` (p-3). Ganti semua `mk-portfolio-strip` → `mk-card`.

### 5. Warna Hardcoded (MEDIUM impact, LOW risk)
Warna hex (`#14191F`, `#0F9D6B`, `#111827`) tersebar di template alih-alih pakai CSS variable. Dark mode (`html.dark`) sudah didefinisikan di `input.css` tapi template tidak pakai variable.

**Sebelum**: `class="bg-[#14191F] text-white"`
**Sesudah**: `class="bg-[var(--surface-dark)] text-white"` atau buat utility class `.bg-surface-dark`.

### 6. JS Modal Duplikasi (HIGH impact, MEDIUM risk)
`chart-modal.js`, `eda.js` (openEdaChartModal), `news-modal.js` — 3 implementasi modal dengan pola sama (clone data, purge, newPlot). ~200 baris duplikat.

**Sebelum**: 3 fungsi modal terpisah.
**Sesudah**: satu `modal-chart.js` dengan parameter `chartId, title, subtitle, options`. Hapus `eda.js` modal part.

### 7. Filter Query String Duplikasi (MEDIUM impact, LOW risk)
URL filter query string dibangun manual di 5+ tempat di template (`hero.html`, `bento_commodities.html`, `bento_observations.html`, `bento_summary.html`, `explorer.html`).

**Sebelum** (`hero.html`):
```html
<a href="?range=1M&kategori={{ filters.kategori|urlencode }}&komoditas={{ filters.komoditas|urlencode }}">
```

**Sesudah**: buat template tag `{% filter_url range="1M" %}` di `dashboard/templatetags/filter_tags.py`.

### 8. Aksesibilitas (LOW impact, LOW risk)
Beberapa button tanpa `aria-label`, modal tanpa focus trap konsisten. `chart-modal.js` sudah ada `ChartUX.trapFocus` tapi tidak dipakai di `eda.js` modal.

**Sebelum**: `eda.js` modal tidak trap focus.
**Sesudah**: panggil `ChartUX.trapFocus(modalEl)` di `openEdaChartModal`.

---

## Rencana Perbaikan Bertahap (Prioritas)

### Fase 1 — Quick Wins (risiko rendah, dampak tinggi)
1. Ekstrak form filter ke partial template
2. Standarisasi kartu (mk-card / mk-card-compact)
3. Pindah inline JS ke file terpisah
4. Login extend base.html

### Fase 2 — Konsistensi (risiko sedang)
5. Ganti warna hardcoded dengan CSS variable
6. Buat template tag filter_url
7. Unifikasi modal chart (satu fungsi)

### Fase 3 — Polish (risiko rendah)
8. Focus trap di semua modal
9. Hapus dead code / unused classes
10. Dokumentasi komponen di `docs/ui-components.md`

---

## File yang Akan Diubah

| File | Perubahan |
|------|-----------|
| `dashboard/templates/dashboard/partials/filter_form.html` | BARU |
| `dashboard/templates/dashboard/index.html` | include partial |
| `dashboard/templates/dashboard/eda.html` | include partial |
| `dashboard/templates/dashboard/insight.html` | include partial |
| `dashboard/templates/dashboard/login.html` | extend base |
| `static/src/input.css` | tambah utility classes |
| `static/js/index/filter-sync.js` | BARU |
| `static/js/index/chart-modal.js` | refactor unifikasi |
| `dashboard/templatetags/filter_tags.py` | BARU |

---

## Catatan

- Tidak ada perubahan backend/logic.
- Semua perubahan backward-compatible (template tag baru, partial baru).
- Test: jalankan `python manage.py test` setelah setiap fase.
- Dark mode: pastikan variable CSS dipakai agar dark mode berfungsi penuh.
