# ARCHITECTURE.md

## 1. Ringkasan & Tech Stack
- **Proyek**: MacroKurs Analitik — dashboard analitik hubungan kurs USD/IDR terhadap 4 komoditas global (Emas, Minyak Mentah WTI, Minyak Nabati/Soybean Oil, Tembaga).
- **Backend**: Python + Django, Pandas, NumPy (`config/`, `dashboard/`).
- **Database**: SQLite (`db.sqlite3`) untuk tabel `KomoditasKurs` dan `BeritaKomoditas`.
- **Frontend**: Django Templates, Tailwind CSS v4 (`@tailwindcss/cli`), Plotly.js `2.35.3` (`static/js/plotly.min.js`), Vanilla JS.
- **Menjalankan**:
  - Backend: `DJANGO_DEBUG=True .venv/bin/python manage.py runserver`
  - Seed data: `DJANGO_DEBUG=True .venv/bin/python manage.py init_data`
  - Test: `DJANGO_DEBUG=True .venv/bin/python manage.py test dashboard.tests`
  - Build aset: `npm run build` (copy Plotly + minify `static/css/output.css`)

## 2. Struktur Folder & Peta File
- `config/` — `settings.py` (konfigurasi Django, keamanan env `DJANGO_SECRET_KEY`/`DJANGO_DEBUG`), `urls.py` (routing utama ke `dashboard.urls`).
- `dashboard/models.py` — Definisi model `KomoditasKurs` dan `BeritaKomoditas`.
- `dashboard/urls.py` — Routing seluruh halaman, API berita, sync, upload, dan export.
- `dashboard/views/`
  - `common.py` — Filter query bersama (`_get_filtered_dataframe`), pembatasan tanggal `<= hari ini`, re-anchor indeks.
  - `home.py` — View dashboard utama (`/`), sinkronisasi data terbaru (`POST /sync-latest/`), dan endpoint JSON analisis berita (`/api/analyze-news/`).
  - `pages.py` — View halaman Analisis EDA (`/eda/`), Insight (`/insight/`), Tentang Data (`/about/`).
  - `data_io.py` — Upload CSV (staff-only) serta export CSV & PDF.
  - `auth.py` — Login & logout.
- `dashboard/services/repository.py` — Upsert dataframe komoditas bersih ke database.
- `dashboard/services/market_common.py` — Konstanta kanonik komoditas dan utilitas pasar bersama.
- `dashboard/services/data_pipeline/`
  - `core.py` — `COMMODITY_META`, `LEGACY_KATEGORI` (`normalize_kategori`), formatter angka Indonesia (`fmt_id`, `fmt_id_signed`).
  - `cleaning.py` — `clean_raw_dataframe`, `enrich_dataframe`, `reanchor_norm_index` (normalisasi Base=100 per komoditas & return harian).
  - `kpis.py` — Perhitungan KPI ringkasan dan korelasi Pearson level/return.
  - `bento.py` — Ringkasan kartu bento dan alokasi sektor.
  - `chart_axis.py` — Rentang sumbu padded, batas tanggal, dan generator tick tanggal Indonesia.
  - `chart_timeseries.py` — Seri dual-axis hero (komoditas tunggal & indeks gabungan Base=100) + batang volatilitas absolut.
  - `chart_yoy.py` — Seri pertumbuhan YoY kalender/periode.
  - `charts.py` — Orkestrator `build_charts_payload` untuk dual-axis, Indeks Base=100 (`norm_series`), YoY, scatter+regresi, boxplot, dan histogram.
  - `eda.py`, `insights.py` — Matriks korelasi/statistik EDA dan narasi insight otomatis.
- `dashboard/services/news_ml/` — `config.py`, `lexicon.py`, `text.py`, `analysis.py` (skor kemiripan TF-IDF/heuristik), `sync.py` (sinkronisasi harga & berita).
- `dashboard/templates/dashboard/` — `base.html`, `index.html` (+ partial `index/hero.html`, `bento_*.html`, `explorer.html`, `modals.html`), `eda.html`, `insight.html`, `about.html`, `login.html`.
- `static/js/index/` — `chart-zoom.js` (bounded zoom/pan engine), `charts-main.js` (hero dual-axis), `charts-compare.js` (Indeks Base=100, YoY, scatter, boxplot, histogram), `chart-modal.js` (layar penuh), `ui-controls.js` (tab/filter/sessionStorage), `news-modal.js`.
- `static/js/eda.js` — Heatmap korelasi dan modal layar penuh EDA.
- `data/komoditas_kurs_2021_2026.csv` — Dataset pasar utama; `fetch_data.py` untuk pengambilan data.
- `dashboard/tests/` — `test_pipeline.py`, `test_views.py`, `test_news.py`.

## 3. Alur Data Utama
1. Request halaman (`/` atau `/eda/`, `/insight/`) masuk ke `dashboard/urls.py` → view terkait.
2. View memanggil `_get_filtered_dataframe()` (`views/common.py`) yang membaca `KomoditasKurs` (`tanggal <= today`), menjalankan `enrich_dataframe()`, memfilter rentang/sektor/komoditas, lalu `reanchor_norm_index()`.
3. View meneruskan DataFrame ke `data_pipeline` (`compute_kpis`, `compute_bento_summary`, `build_charts_payload`).
4. Payload dikirim via `json_script:"charts-data"` di `index.html` ke Plotly (`charts-main.js`, `charts-compare.js`, `chart-modal.js`) dengan kontrol zoom terbatas dari `chart-zoom.js`.
5. Mutasi data (`POST /sync-latest/` atau `/upload-csv/`) → `clean_raw_dataframe()` → `repository.upsert_komoditas_dataframe()` → `KomoditasKurs` / `BeritaKomoditas`.

## 4. Entry Points & File Kritis
- **Server & Routing**: `manage.py`, `config/settings.py`, `config/urls.py`, `dashboard/urls.py`.
- **Pipeline → UI Contract**: `dashboard/services/data_pipeline/charts.py` ↔ `static/js/index/charts-main.js` & `charts-compare.js` (kunci `dual_axis`, `norm_series` termasuk `raw_values`, `scatter_series`, `dist_series`, `bar_series`).
- **Urutan Script Global**: `dashboard/templates/dashboard/index.html` wajib memuat `chart-zoom.js` sebelum `chart-modal.js`, `charts-main.js`, dan `charts-compare.js` (bukan ES module).

## 5. Konvensi, Batasan & Catatan Teknis
- **Env wajib**: `DJANGO_DEBUG=True` saat lokal; tanpa itu `settings.py` mewajibkan `DJANGO_SECRET_KEY` ≥ 50 karakter.
- **Kategori legacy**: Baris lama `"Logam"` dinormalisasi ke `"Logam Mulia"` / `"Logam Industri"` melalui `normalize_kategori()` agar filter sektor tidak memotong riwayat.
- **Indeks Base=100**: Selalu di-reanchor ke `100.0` pada awal rentang filter aktif. `raw_values` tetap ada di `norm_series` hanya untuk konteks sekunder tooltip dan diuji oleh `test_pipeline.py`.
- **Volatilitas Hero**: Batang `daily_return_komoditas_pct` pada `chart_timeseries.py` wajib non-negatif (`.abs()`) karena `volatility_range` dimulai dari `0`; return bertanda disimpan di `sec_return_pct`.
- **Zoom Grafik**: `scrollZoom` bawaan Plotly dinonaktifkan (`false`). `chart-zoom.js` menangani `wheel` & `plotly_relayout` (termasuk format `range[0]`/`range[1]`) dengan batas zoom out = rentang data penuh, `minallowed`/`maxallowed`, dan parsing tanggal UTC.
- **Tailwind CSS**: Setelah menambah class baru di template, rebuild dengan `npm run build:css` agar masuk ke `static/css/output.css`.
- **Template vs Linter CSS**: Hindari tag Django (`{% %}` / `{{ }}`) di dalam atribut inline `style="..."` agar tidak memicu diagnostik CSS; gunakan class Tailwind atau `data-*`.
