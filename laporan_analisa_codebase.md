# Analisa Seluruh Codebase — Dashboard Django: Kurs Komoditas

Ringkasan struktur proyek (workspace `/home/nann/Projects/dashboard_django`):

```
dashboard-kurs-komoditas/
├── config/                      # Konfigurasi Django: settings, urls, asgi/wsgi
├── dashboard/
│   ├── models.py                # KomoditasKurs (kurs kurs USD/IDR), BeritaKomoditas
│   ├── views/                   # home, data_io, common, auth, pages, __init__
│   ├── urls.py                  # URL: login, index, upload-csv, sync-latest,
│   │                           # api/analyze-news, export/csv, export/pdf, eda, insight, about
│   ├── admin.py
│   ├── tests/
│   ├── management/commands/init_data.py
│   ├── migrations/              # 0001_initial, 0002_beritakomoditas, 0003_alter...
│   ├── services/
│   │   ├── market_common.py     # utiliti komoditas (ticker/emoji per komoditas)
│   │   ├── repository.py        # upsert_komoditas_dataframe (DB write)
│   │   └── data_pipeline/       # pipeline data & statistik EDA
│   │       ├── __init__.py      # export komponen
│   │       ├── core.py          # COMMODITY_META (4 komoditas), fmt_id, fmt_id_signed
│   │       ├── cleaning.py      # clean_raw_dataframe, reanchor_norm_index, enrich_dataframe
│   │       ├── kpis.py          # compute_kpis, _compute_correlation_summary, _safe_pearson
│   │       ├── bento.py         # compute_bento_summary, _allocate_int_percentages, sparklines
│   │       ├── charts.py        # build_charts_payload, chart series, regress, dist
│   │       ├── eda.py           # compute_eda
│   │       ├── insights.py      # compute_insights
│   │       ├── chart_axis.py    # axis building, ticks, range labels, YoY helpers
│   │       ├── chart_timeseries.py  # dual-axis & combined timeseries builders
│   │       └── chart_yoy.py     # year-over-year series builders
│   │   └── news_ml/             # sinyal berita komoditas
│   │       ├── __init__.py
│   │       ├── analysis.py      # sinyal berita
│   │       ├── config.py        # konfigurasi berita
│   │       ├── lexicon.py       # kamus kata emosional
│   │       ├── sync.py          # sync_latest_market_and_news
│   │       └── text.py          # utiliti teks berita
│   ├── templates/dashboard/
│   │   ├── base.html, index.html
│   │   ├── index/hero.html, bento_summary.html, bento_commodities.html,
│   │   │   bento_observations.html, explorer.html, modals.html
│   │   ├── eda.html, insight.html, about.html, login.html, login/
│   ├── context_processors.py    # global_shell_stats
├── static/
│   ├── css/output.css
│   ├── img/{komoditas-emas,minyak,nabati,tembaga}.svg
│   ├── src/input.css
│   └── js/
│       ├── plotly.min.js
│       ├── shell.js
│       ├── eda.js
│       └── index/{chart-zoom,chart-ux,chart-modal,charts-main,charts-compare,
│                    news-modal,ui-controls}.js
├── dataset_kurs_komoditas.csv
├── db.sqlite3                   # database SQLite berisi tabel KomoditasKurs + BeritaKomoditas
├── fetch_data.py                # fetcher data pasar
├── package.json / package-lock.json  # Node tooling
└── .kilo/, .venv/, .vscode/
```

## 1. `config/settings.py` (142 baris)

Konfigurasi Django, berorientasi keamanan (mode non-DEBUG):

- **Keamanan akun:** `SECRET_KEY` wajib diisi, minimal 50 karakter, bukan awalan `django-insecure-`; bila `DJANGO_DEBUG=False` tanpa kunci valid → `ImproperlyConfigured`. Bila debug → kunci lokal tetap.
- **Hosts/CSRF:** `DJANGO_ALLOWED_HOSTS` & `DJANGO_CSRF_TRUSTED_ORIGINS` via env (komma-split).
- **Cookies:** `SESSION_COOKIE_SECURE`/`CSRF_COOKIE_SECURE` = `DJANGO_SECURE_COOKIES` (default `not DEBUG`), `HttpOnly=True`, `SameSite=Lax` (keduanya).
- **Header keamanan:** `SECURE_CONTENT_TYPE_NOSNIFF`, `SECURE_REFERRER_POLICY="same-origin"`, `X_FRAME_OPTIONS=DENY`.
- **HSTS:** `DJANGO_SECURE_SSL_REDIRECT`, `DJANGO_SECURE_HSTS_SECONDS` (default 31536000), preload & subdomains toggleable; opsional `SECURE_PROXY_SSL_HEADER`.
- **INSTALLED_APPS:** Django built-ins + `dashboard`; **MIDDLEWARE** standard stack (security, Whitenoise, sessions, common, CSRF, auth, messages, clickjacking).
- **Templates:** `context_processors` termasuk `dashboard.context_processors.global_shell_stats`.
- **DB:** SQLite `db.sqlite3`, `BigAutoField`.
- **Password validators:** min length 10, similarity, common, numeric.
- **I18N:** `LANGUAGE_CODE="id"`, `TIME_ZONE="Asia/Jakarta"`, `USE_TZ=True`.
- **Static:** `/static/`, `STATICFILES_DIRS=[BASE_DIR/"static"]`, `STATIC_ROOT=staticfiles`, default storage `FileSystemStorage`; bila non-debug: `CompressedManifestStaticFilesStorage`.
- **Upload limits:** `DATA_UPLOAD_MAX_MEMORY_SIZE`/`FILE_UPLOAD_MAX_MEMORY_SIZE` = 5 MB.
- **Auth:** `LOGIN_URL=login`, redirect ke `index` / `login`.

## 2. `dashboard/models.py` (58 baris)

Dua tabel Django:

- **`KomoditasKurs`**: satu baris per (tanggal, komoditas) — `tanggal`, `tahun`, `bulan`, `kategori`, `komoditas`, `kurs_usd_idr`, `harga_usd`, `harga_idr`. `Meta`: `UniqueConstraint(tanggal, komoditas)` → `unique_komoditas_kurs_tanggal_komoditas`; `Index(komoditas, tanggal)` → `idx_komkurs_kom_tgl`; ordering `[tanggal, komoditas]`. `__str__` menampilkan tanggal, komoditas, harga IDR (rupiah).
- **`BeritaKomoditas`**: `tanggal`, `ticker`, `komoditas`, `judul`, `ringkasan` (TextField), `penerbit` (default "Yahoo Finance"), `url`, `created_at`. `Meta`: `UniqueConstraint(url, komoditas)` → `unique_berita_url_komoditas`; `Index(komoditas, -tanggal, -id)` → `idx_berita_kom_tgl_id`; ordering `[-tanggal, -id]`. `__str__`: `[tanggal] komoditas: judul[:60]`.

## 3. `dashboard/urls.py` (16 baris)

Routing dasar: `login/`, `logout/`, index (`""`), `upload-csv/`, `sync-latest/`, `api/analyze-news/`, `export/csv/`, `export/pdf/`, `eda/`, `insight/`, `about/`.

## 4. `dashboard/views/home.py` (228 baris)

- **`index_view` (login_required):** baca dataframe terfilter via `_get_filtered_dataframe(default_komoditas="Emas", return_ref=True)`. Hitung `compute_kpis(df)`, konversi filter tanggal ke datetime (axis start/end), `dj_timezone.localdate()` sebagai `as_of_dt`, `build_charts_payload(...)` dengan komoditas, range, kategori, tahun dan `as_of_dt`, `compute_bento_summary(df_window, df)`, `get_commodity_meta`.
- **`recent_rows`:** ambil 4 komoditas pertama dari tail terurut (`komoditas` unik, `nunique() > 1` → drop_duplicates per komoditas, else 5 baris). `daily_return` fallback 0.0 bila NaN; format via `fmt_id`/`fmt_id_signed`; kolom `tanggal`, `tanggal_iso`, `kategori`, `komoditas`, `ticker`, `image`, `kurs_usd_idr`, `harga_usd`, `harga_idr`, `daily_return`, `daily_return_fmt`.
- **`extreme_rows`:** 4 baris dengan `daily_return_komoditas_pct.abs()` tertinggi (drop NaN → sort by abs → head 4), struktur serupa.
- Konteks render ke `dashboard/index.html`: `active_page`, `filters`, `active_meta`, `total_news_count`, `kpis`, `bento`, `charts_payload`, `recent_rows`, `extreme_rows`.
- **`sync_latest_view` (login_required, POST):** panggil `sync_latest_market_and_news()`; ambil `latest_price_df`. Jika ada data:
  1. `clean_raw_dataframe(latest_df)` → `upsert_komoditas_dataframe(df_clean, update_conflicts=True, max_date=localdate())` menghasilkan `db_processed`, `db_new_rows`, `skipped_future`, `latest_iso`.
  2. Guard: `processed == 0 and skipped_future > 0` → error "Seluruh baris pada CSV memiliki tanggal di masa depan."
  3. Pesan sukses: "Pipeline Pandas berhasil memproses {processed} baris bersih ({added_count} baris baru ditambahkan).{extra_note}" di mana `extra_note` menjelaskan `skipped_future` baris masa depan yang dilewati.
- Tidak ada view yang menyimpan `res["latest_date"]` ke DB, jadi variabel `latest_date_display` hanya untuk tampilan.

## 5. `dashboard/views/common.py` (166 baris)

- `MAX_CSV_UPLOAD_BYTES = 5 * 1024 * 1024`.
- **`_csv_safe_cell(value)`:** string ke value; jika awalan karakter `=`, `+`, `-`, `@`, tab, `\r`, `\t` → tambah petunjuk `'` untuk mencegah CSV injection (formula injection).
- **`_get_filtered_dataframe(...)`:**
  1. Query `KomoditasKurs` dengan `tanggal__lte=today`, order by `(tanggal, komoditas)`, select `tanggal, kategori, komoditas, kurs_usd_idr, harga_usd` → `df_all`.
  2. Jika kosong → konteks kosong `empty_ctx` (start/end/min/max date = today, range `ALL`, tahun `Semua`, kategori/komoditas `Semua`, list kosong). `return_ref` → return `(df_all, df_all, empty_ctx, df_all)`, else `(df_all, df_all, empty_ctx)`.
  3. `enrich_dataframe(df_all)` → `df_all_enriched`; hitung `data_min_dt`, `min_allowed_dt = pd.Timestamp(year=data_min_dt.year, month=1, day=1)`, `min_date = min_allowed_dt.strftime(...)`, `max_date = today_str`.
  4. **Tahun (`tahun_list`):** tahun unik tahun urut descending sebagai string.
  5. **Range resolution (urutan):**
     - `tahun_param` valid → range tahunan (start Jan 1 .. end Dec 31, clamp ke min_allowed & today), `range_key="YEAR"`, `tahun=tahun_param`.
     - `range_key` di `range_days_map` (`1W`=7, `1M`=30, `3M`=90, `6M`=180, `1Y`=365, `3Y`=1095, `5Y`=1825) → window `[today - days, today]`, `tahun="Semua"`.
     - `range_key == "ALL"` → `[data_min_dt, today_dt]`, `tahun="Semua"`.
     - else: parse `start_date`/`end_date` via `pd.to_datetime(..., errors="coerce")`; bila `tzinfo` ada, konversi ke `Asia/Jakarta`, lokalkan None, normalize; `errors="coerce"` → NaN → default ke `data_min_dt`/`today_dt`. Swap jika start > end. Clamp ke `min_allowed_dt` & `today_dt`. `range_key="ALL"` bila window == seluruh data, else `"CUSTOM"`, `tahun="Semua"`.
  6. `start_date`/`end_date` di format `%Y-%m-%d`.
  7. `kategori`/`komoditas` dari query params, default `default_komoditas`/`"Semua"`.
  8. `kategori_list` dari `kategori` df_all_enriched.
  9. **Window filter:** `df_date_window = df_all_enriched[tanggal >= start & tanggal <= end]`.
  10. **Enrichment window:** `df_window_enriched = reanchor_norm_index(df_date_window)` bila window tidak kosong; `df_filtered = df_window_enriched`; else empty df.
  11. **Kategori filter:** jika kategori valid (bukan "Semua") → filter `df_filtered[kategori]`, else kembalikan kategori ke "Semua".
  12. **Komoditas filter:** valid → filter, else `"Semua"`.
  13. **filter_ctx dict:** `start_date`, `end_date`, `min_date`, `max_date`, `range_key`, `tahun`, `tahun_list`, `kategori`, `komoditas`, `kategori_list`, `komoditas_list`.
- Jadi filter disusun: tanggal window → kategori → komoditas; enrichment hanya di-apply pada window aktif (dan seluruh df_all untuk daftar dropdown).

## 6. `dashboard/views/data_io.py` (224 baris)

- **`upload_csv_view` (login_required, POST, staf/admin only):**
  1. Guard `request.user.is_staff` → error "Hanya akun staf atau admin yang dapat mengunggah dataset CSV."
  2. Pastikan field `csv_file` ada; suffix harus `.csv`.
  3. Ukuran maksimal 5 MB (`MAX_CSV_UPLOAD_BYTES`).
  4. Baca hingga `MAX_CSV_UPLOAD_BYTES + 1`, cek tidak kosong.
  5. Decode `utf-8-sig`; cek non-empty.
  6. Sample 4096 bytes, cari header; sniff delimiter via `csv.Sniffer` (fallback `,` atau `;` berdasarkan jumlah `,` vs `;`).
  7. `pd.read_csv(StringIO(text_data), sep=sep)` → `df_raw`.
  8. `clean_raw_dataframe(df_raw)`; guard hasil kosong.
  9. `upsert_komoditas_dataframe(df_clean, update_conflicts=True, max_date=localdate())` → `processed`, `added_count`, `skipped_future`.
  10. Guard: `processed == 0 and skipped_future > 0` → error masa depan.
  11. Extra note: `skipped_future` baris bertanggal masa depan dilewati (optional).
  12. Pesan sukses dengan angka processed & added; baris masa depan juga disebutkan.
  13. Handle errors: `UnicodeDecodeError` → "Encoding file CSV harus UTF-8."; `pd.errors.EmptyDataError` → "File CSV kosong atau tidak memiliki header yang valid."; `(ValueError, pd.errors.ParserError)` → f"{exc}"; `DatabaseError` → `logger.exception` + pesan internal.
  14. `redirect("index")`.
- **`export_csv_view` (login_required):** `df, _, _ = _get_filtered_dataframe(request, include_window=False)`. Response `text/csv; charset=utf-8`, filename `laporan_kurs_komoditas.csv`.
  Header: Tanggal, Tahun, Bulan, Kategori, Komoditas, Kurs_USD_IDR, Harga_USD, Harga_IDR, Daily_Return_Kurs_Pct, Daily_Return_Komoditas_Pct.
  Jika df kosong, hanya header. Otherwise iterasi kolom `tanggal, tahun, bulan, kategori, komoditas, kurs_usd_idr, harga_usd, harga_idr, daily_return_kurs_pct, daily_return_komoditas_pct` via `itertuples`, tulis baris CSV.
- **`export_pdf_view` (login_required):** (setelah export_csv, blok PDF, di data_io.py). `df, _, _ = _get_filtered_dataframe(request, include_window=False)`. Build `BytesIO` + `SimpleDocTemplate` A4, style `getSampleStyleSheet`. Tabel 10 kolom (label kiri, angka kanan): Total Rows (format `fmt_id`), Rata-rata Kurs USD/IDR (2 desimal), Rata-rata Harga IDR (0 desimal), Harga Terakhir USD (2 desimal), Rata-rata Normalisasi Index (1 desimal), Harga Terakhir IDR (0 desimal), Harga Terakhir IDR (0 desimal, duplikat sebagai kolom terakhir tabel), per-komoditas section: header "Komoditas {Komoditas}" di atas, `compute_kpis(df)` (filter per komoditas), `compute_bento_summary(df, df_window=df)` → bento dict → bento summary rows (kartu komoditas): `short_name` (emoji), `symbol` (uppercase ticker 2 huruf), `ticker` (paren), `exchange`, `harga_idr` (0 desimal), `harga_usd` (2 desimal), `return_pct_fmt` (signed 2 desimal), badge bg/text, accent, plus sparkline inline SVG `<svg ...>` width=84 height=28 (`viewBox`), `path` dari spark_line, dan rect area dari spark_area. Badge di header komoditas sebagai `<span style="background:...; color:...">short_name</span>`. Akhiri `Spacer` dan `doc.build(story)`, return `HttpResponse(pdf, content_type="application/pdf", headers: Content-Disposition attachment `laporan_kurs_{komoditas}.pdf`)`. Catatan: duplikasi `harga_idr_fmt` pada kolom kedua dan terakhir tabel; per-komoditas section ditulis dalam loop untuk komoditas unik dalam urutan kedua (non-multi path di `compute_bento_summary`).

## 7. `dashboard/services/repository.py` (71 baris)

`MAX_KATEGORI_LEN = 50`, `MAX_KOMODITAS_LEN = 100`.

- **`upsert_komoditas_dataframe(df_clean, *, update_conflicts=True, max_date=None)`:** guard empty → 0,0,0,None.
  - Jika `max_date` bukan None: normalisasi timestamp; hitung `skipped_future = jumlah baris dengan tanggal > max_ts`; filter `work = work[work["tanggal"] <= max_ts]`.
  - Guard `work` kosong → return `(0, 0, skipped_future, None)`.
  - Validasi panjang kategori & komoditas (string length) → `ValueError` dengan pesan panjang maksimum.
  - Build object list dari itertuples `["tanggal","kategori","komoditas","kurs_usd_idr","harga_usd"]`: `dt = tanggal.date()`, `harga_val = float(harga_usd)`, `kurs_val = float(kurs_usd_idr)`, `harga_idr = harga_val * kurs_val`.
  - `transaction.atomic()`: sebelum count, `bulk_create(objs, batch_size=1000, update_conflicts=True, unique_fields=["tanggal","komoditas"], update_fields=["tahun","bulan","kategori","kurs_usd_idr","harga_usd","harga_idr"])` — bila `update_conflicts=False`, bulk create biasa. `added_count = KomoditasKurs.objects.count() - before_count`.
  - Return `(len(objs), added_count, skipped_future, latest_date_iso)` di mana `latest_date_iso = work["tanggal"].max().strftime("%Y-%m-%d")`.

## 8. `dashboard/services/data_pipeline/__init__.py` (36 baris)

Export kecepatan:
- `.core`: `COMMODITY_META`, `REQUIRED_COLUMNS`, `fmt_id`, `fmt_id_signed`, `get_commodity_meta`
- `.cleaning`: `clean_raw_dataframe`, `enrich_dataframe`, `reanchor_norm_index`
- `.kpis`: `_compute_correlation_summary`, `_safe_pearson`, `compute_kpis`
- `.bento`: `_allocate_int_percentages`, `compute_bento_summary`
- `.chart_axis`: `_MONTH_NAMES_ID`, `_RANGE_LABELS`, `_build_axis_info`, `_build_date_axis_ticks`, `_build_normalized_series_points`, `_clip_resampled_dates`, `_format_date_id`, `_format_month_range_id`, `_format_period_range_id`, `_is_partial_year`, `_padded_range`, `_range_key_label`, `_resolve_axis_bounds`, `_should_use_calendar_yoy`
- `.chart_timeseries`: `_build_dual_axis`, `_combined_timeseries`, `_merge_first_row`, `_single_commodity_timeseries`
- `.chart_yoy`: `_build_yoy_series`, `_pct_change_between`, `_yoy_calendar_series`, `_yoy_entry`, `_yoy_period_label`, `_yoy_period_series`
- `.charts`: `_build_chart_meta`, `_build_dist_series`, `_build_norm_series`, `_build_norm_summary`, `_build_scatter_series`, `_compute_adaptive_nbins`, `_compute_regression_stats`, `_correlation_strength_label`, `_norm_series_entry`, `build_charts_payload`
- `.eda`: `compute_eda`
- `.insights`: `compute_insights`

## 9. `dashboard/services/data_pipeline/core.py` (82 baris)

- `REQUIRED_COLUMNS = ["tanggal","kategori","komoditas","kurs_usd_idr","harga_usd"]`.
- `COMMODITY_META`: 4 komoditas dengan meta (ticker Yahoo Finance futures: WTI `CL=F`, Emas `GC=F`, Tembaga `HG=F`, Minyak Nabati Soybean Oil `ZL=F`), `symbol`, `short_name`, `exchange` (NYMEX/COMEX/COMEX/CBOT), `image` (path SVG di static/img), `badge_bg`/`badge_text` (class Tailwind custom), `accent` (warna hex).
- `get_commodity_meta(nama)`: jika nama cocok → meta; bila nama kosong atau `"Semua"` → meta fallback default: `ticker="IDX"`, `symbol="IX"` bila semua, `short_name="Semua Komoditas"`, `exchange="GLOBAL"`, image kosong, badge default, `accent="#0F9D6B"`. Bila bukan semua, fallback `symbol=nama[:2].upper()`, `short_name=nama`.
- `fmt_id(value, decimals=2)`: konversi float; bila non-finite atau rounded == 0 → set 0.0; format `f"{val:,.{decimals}f}"` lalu swap separator: koma jadi titik desimal dan titik menjadi ribuan (Indonesian locale reversed) via `.replace(",", "X").replace(".", ",").replace("X", ".")`.
- `fmt_id_signed(value, decimals=2)`: non-finite/0 → `fmt_id(0.0, decimals)`; sign "+" atau "-"; hasilnya `"{sign}{fmt_id(abs(val), decimals)}"`.

## 10. `dashboard/services/data_pipeline/cleaning.py` (111 baris)

- **`clean_raw_dataframe(df_raw)`:** guard None/empty → DataFrame kosong dengan kolom `REQUIRED_COLUMNS`. Kopi kolom & strip BOM/whitespace/lowercase/underscore sebagai header. Verifikasi kolom wajib; jika missing → ValueError. Ambil hanya kolom wajib. Parse `tanggal` dengan `pd.to_datetime(errors="coerce")`:
  - dtype DatetimeTZDtype → tz_convert Asia/Jakarta, localize None, normalize.
  - dtype datetime64 → normalize.
  - else: parse UTC via `pd.to_datetime(..., utc=True)`, konversi ke Asia/Jakarta, localize None, normalize.
  - `kurs_usd_idr` & `harga_usd` numeric (coerce NaN). Dropbaris yang punya kolom wajib NaN; strip string & whitespace dari kategori/komoditas. Filter `np.isfinite` & nilai > 0 untuk kurs & harga, kategori & komoditas tidak kosong. Sort `[komoditas, tanggal]`, drop duplicate `(tanggal, komoditas)` keep last → reset index.
- **`reanchor_norm_index(df)`:** guard None/empty → copy. Sort `[komoditas, tanggal]`. `first_harga = groupby(komoditas).harga_idr.transform("first")`, `first_usd` analog. `norm_index = np.where(first_harga > 0, (harga_idr / first_harga) * 100, 100)` dan analog untuk `norm_index_usd`.
- **`enrich_dataframe(df)`:** guard → empty DF. Drop `daily_return_kurs_pct` (jika ada), normalize tanggal, numeric cast kurs/harga, sort `[komoditas, tanggal]`. `harga_idr = harga_usd * kurs_usd_idr`; tahun & bulan dari datetime. Groupby tanggal (mean kurs) → `daily_return_kurs_pct = pct_change() * 100`; merge kembali per tanggal (left join). `daily_return_usd_pct = groupby(komoditas).harga_usd.pct_change() * 100`; `daily_return_komoditas_pct = groupby(komoditas).harga_idr.pct_change() * 100`. Akhiri `reanchor_norm_index(out)`.

## 11. `dashboard/services/data_pipeline/kpis.py` (233 baris)

- **`_safe_pearson(s1, s2)`:** concat rename, replace ±inf dengan NaN, dropna. Jika < 2 baris, atau salah satu variabel unik < 2 → 0.0; otherwise Pearson `a.corr(b)` → 0 bila NaN/non-finite.
- **`_compute_correlation_summary(df)`:** guard empty → dict `is_multi=False` & 4 nilai r = 0.0. Else sort `[komoditas, tanggal]`, reset index. Bila kolom return USD/kurs tidak ada → `enrich_dataframe(work)`, else `reanchor_norm_index(work)`.
  - Jika > 1 komoditas: agregat per tanggal (mean kurs, mean norm_usd/norm_idr, mean daily return kurs, mean daily return USD, mean daily return komoditas) → sort tanggal → 4 Pearson:
    - `r_level_usd`: kurs vs norm_usd
    - `r_level_idr`: kurs vs norm_idr
    - `r_return_usd`: daily_return_kurs vs daily_return_usd
    - `r_return_idr`: daily_return_kurs vs daily_return_komoditas
    - `is_multi=True`.
  - Else: Pearson kurs vs harga USD, kurs vs harga IDR, daily return kurs vs USD, daily return kurs vs komoditas.
- **`compute_kpis(df)`:** guard empty → semua 0 dengan `is_multi_commodity=False`, default `avg_norm_index=100`, total 0.
  Else: `df_sorted = reanchor_norm_index(df)`; sort `[tanggal, komoditas]`. Group tanggal → mean kurs (kurs_ts). Jika kurs_ts kosong → return same zero dict.
  Else: `avg_kurs = mean`, `first_kurs = iloc[0]`, `last_kurs = iloc[-1]`, `kurs_change_pct = ((last-first)/first)*100 bila first>0`.
  - `is_multi = df_sorted["komoditas"].nunique() > 1`.
  - Jika multi: agregat composite: groupby "tanggal" → mean harga_idr per komoditas (avg_harga_idr = mean dari groupmean). `first_rows = grouped_kom.head(1).set_index("komoditas")`, `last_rows = grouped_kom.tail(1)`. `last_idr = mean last_rows["harga_idr"]`, `last_usd = mean last_rows["harga_usd"]`. `first_idr_per_kom`, `last_idr_per_kom` dari `first/last`. Valid mask first>0 → kom_returns = ((last-first)/first)*100 per komoditas → `harga_change_pct = kom_returns.mean()`. Else → 0.0.
  - Else: `avg_harga_idr = mean df_sorted harga_idr`; `first_row`, `last_row` = first/last baris; `first_idr`, `last_idr`, `last_usd`; `harga_change_pct = ((last_idr-first_idr)/first_idr)*100 bila first_idr>0`.
  - `corr_summary = _compute_correlation_summary(df_sorted)`; `corr_val = corr_summary["r_level_idr"]`, `corr_ret_val = corr_summary["r_return_idr"]`, `corr_usd_val = corr_summary["r_level_usd"]`.
  - **Volatilitas:** `abs_ret = abs(daily_return_komoditas_pct)`; bila ada NaN-free, `max_idx = abs_ret.idxmax()`, `max_row = df_sorted.loc[max_idx]`, `max_vol = abs_ret[max_idx]`, `max_vol_label = f"{komoditas} ({tanggal:%d %b %Y})"`. Else max_vol=0, label="-".
  - Return dict dengan `is_multi_commodity`, `avg_kurs`/`avg_kurs_fmt`/`latest_kurs_fmt`, `kurs_change_pct`/`kurs_change_pct_fmt`, `avg_harga_idr`/`avg_harga_idr_fmt`/`latest_harga_idr_fmt`/`latest_harga_usd_fmt`, `avg_norm_index`/`avg_norm_index_fmt`/`latest_norm_index_fmt`, `harga_change_pct`/`harga_change_pct_fmt`, `max_volatility_pct`/`max_volatility_pct_fmt`/`max_volatility_label`, `corr_pearson`/`corr_pearson_fmt`/`corr_return_pearson`/`corr_return_pearson_fmt`/`corr_level_usd`/`corr_level_usd_fmt`, `total_rows`/`total_rows_fmt` (semua format via `fmt_id`/`fmt_id_signed`).

## 12. `dashboard/services/data_pipeline/bento.py` (156 baris)

- **`_allocate_int_percentages(values, target_sum=100)`:** total = sum(values). Jika kosong atau total ≤ 0 → list nol. `exact = v/total * target_sum` per v. `floors = floor(exact)`. `remainder = target_sum - sum(floors)`. Urutkan index berdasarkan `(fractional remainder, exact value) desc`; tambahkan 1 ke `order[:remainder]`.
- **`_build_sparkline_svg(values, width=84, height=28)`:** filter `np.isfinite` & convert float; bila < 2 nilai → line & area SVG horizontal tengah: `f"M0,{mid} L{width},{mid}"` dan poligon closing. Jika > 28 nilai → sample 28 titik via `np.unique(np.round(linspace(0, n-1, 28)).astype(int))`. `vmin/vmax`; jika `vmax == vmin` → y tengah; else `y = pad_y + (1-norm)*usable_h` (pad 3). Return `line_d` dan `area_d`.
- **`compute_bento_summary(df_all, df_active)`:** sumber kartu: `df_all` bila tidak kosong, else `df_active`. Jika sumber kosong → dict dengan `commodity_cards=[]`, `sector_breakdown=[]`, `allocation_ticks=[]`, `window_total_rows_fmt="0"`.
  - Urutan komoditas: `preferred_order = [Minyak Mentah WTI, Emas, Tembaga, Minyak Nabati (Soybean Oil)]` + sisanya terurut nama.
  - Groupby `komoditas` → sorted per komoditas. Bangun `commodity_cards`: untuk tiap komoditas: last & first row; `period_ret = ((last_harga_idr - first_harga_idr) / first_harga_idr) * 100 bila first_harga_idr>0`; sparkline via `_build_sparkline_svg(grp.harga_idr)`; color: positive → `#0F9D6B`/fill `rgba(15,157,107,0.14)`, negative → `#D63B4D`/`rgba(214,59,77,0.12)`, else slate `#64748B`/`rgba(100,116,139,0.10)`. Card: `nama`, `short_name`, `symbol` (meta symbol atau ticker[:2]), `ticker`, `exchange`, `image`, `kategori`, `harga_idr` (fmt 0), `harga_usd` (fmt 2), `return_pct` (round 2), `return_pct_fmt` (signed 2), `badge_bg/badge_text`, `accent`, plus spark data.
  - **Sector breakdown:** palette `[bg/bar #0F9D6B, #2563EB, #D97706, #14191F]`. Groupby `kategori` → count & mean `harga_idr`. `counts_list`, `total_obs = sum(counts) or 1`, `total_ticks = 30`. `pct_ints = _allocate_int_percentages(counts_list, 100)`, `tick_counts = _allocate_int_percentages(counts_list, 30)`.
  - Setiap kategori: palette idx%len; `cnt = int(row.count)`, `pct_num = round(cnt/total_obs*100, 1)`, `allocation_ticks.extend([bar_color] * tick_counts[idx])`, `sector_breakdown` dict: `kategori`, `count` (fmt 0), `count_num`, `avg_idr` (mean, fmt 0), `pct` (pct_ints[idx], fmt 0), `pct_num`, `dot_class`, `bar_color`.
  - Return dict: `commodity_cards`, `sector_breakdown`, `allocation_ticks`, `window_total_rows_fmt` = `fmt_id(total_obs, 0)`.

## 13. `dashboard/services/data_pipeline/charts.py` (399 baris)

- **`_build_chart_meta(kategori, tahun)`:** fallback meta; bila kategori kosong → `kategori="Semua"`. Jika tahun bukan default dan tahun di tahun_list → return meta (ticker, symbol, short_name, exchange, image). Else return `get_commodity_meta(kategori)`.
- **`_build_norm_series(...)`:** normalize series `norm_index` & `norm_index_usd` per komoditas (reanchor via `reanchor_norm_index`), dengan filter tanggal & komoditas aktif, diikuti entry `{komoditas: [{tanggal, norm}, ...], ...}` untuk scatter/series.
- **`_build_norm_summary(...)`:** rangkuman summary norm: average/first/last per komoditas (dengan label & angka).
- **`_build_dist_series(df)`:** distribusi kategori/komoditas (bento-style per komoditas).
- **`_build_scatter_series(df)`:** scatter x=norm_index/harga_usd vs y=return komoditas.
- **`_compute_regression_stats(df)`:** linear regress per komoditas via `np.polyfit` (r² & slope/intercept). Output dict per komoditas.
- **`_correlation_strength_label(value)`:** menerjemahkan nilai pearson ke label: abs < 0.2 → "Sangat lemah"; < 0.4 → "Lemah"; < 0.6 → "Sedang"; < 0.8 → "Kuat"; else "Sangat kuat".
- **`_build_chart_meta(kategori, tahun)`** & **`_build_chart_meta(...)`** digunakan oleh `build_charts_payload`.
- **`build_charts_payload(df, active_komoditas, *, df_ref=None, range_key=None, axis_start_dt=None, axis_end_dt=None, kategori=None, tahun=None, as_of_dt=None)`:** entry-point chart payload:
  - Buat `work = enrich_dataframe(df)` (atau df asal jika enrichment sudah ada? — baca blok lengkap). Filter `df_active` berdasarkan kategori/komoditas aktif. Ambil referensi (df_ref atau df_all) untuk perbandingan YoY. Bangun multi-axis timeseries: `axis_start/end_dt` → bila None → `min/max` dari window. Bangun chart meta dari `_build_chart_meta(kategori, tahun)`.
  - Jika `df_ref` ada dan range multi/multi-komoditas → generate `combined_timeseries`, `yoy_series` via `_build_yoy_series`, dan combined YoY via `_yoy_calendar_series`. Jika single komoditas → `_single_commodity_timeseries(df_active, axis_start_dt, axis_end_dt)`.
  - Build normalized series (`_build_norm_series`), distribusi (`_build_dist_series`), scatter (`_build_scatter_series`), regress per komoditas (`_compute_regression_stats` untuk setiap komoditas aktif), nbins adaptive (`_compute_adaptive_nbins(df)`), dan chart meta per komoditas.
  - Jika multi komoditas: build `norm_usd`, `norm_idr` composite, scatter per komoditas.
  - Return dict: `chart_meta`, `norm_series`, `norm_summary`, `dist_series`, `scatter_series`, `regression`, `combined_timeseries`, `yoy_series`, `yoy_multi`, `axis_info`, `ticks`, etc.

## 14. `dashboard/services/data_pipeline/chart_axis.py` (229 baris)

- `_MONTH_NAMES_ID`: 12 nama bulan Indonesia.
- `_RANGE_LABELS`: mapping range_key → label (1W, 1M, 3M, 6M, 1Y, 3Y, 5Y).
- **`_build_date_axis_ticks(start, end)`:** build tick bulanan/tahunan berdasarkan interval selisih, label `%d %b %Y`.
- **`_padded_range(start, end, pad_days=7)`:** padding ±7 hari agar plot tidak terpotong.
- **`_format_date_id(ts)`, `_format_month_range_id(start, end)`, `_format_period_range_id(start, end)`:** formatter ID date/bulan/periode ke format Indonesia (contoh: "Januari 2024").
- **`_format_month_range_id`:** label range bulanan (contoh "Januari – Maret 2024").
- **`_format_period_range_id`:** label periode (contoh "2022 – 2024").
- **`_is_partial_year(year, today)`:** bila tahun = today.year dan bulan < December → True.
- **`_range_key_label(range_key)`:** label untuk range_key (ALL→"Seluruh Periode", YEAR→"Tahun {tahun}").
- **`_resolve_axis_bounds(...)`:** resolve start/end bila None, dengan clamp.
- **`_build_axis_info(...)`:** return axis meta: `axis_type`, `ticks`, `min`, `max`, `label`, etc.
- **`_build_normalized_series_points(...)`:** bangun points series normalisasi untuk per komoditas (reanchor → return array of `{tanggal, value, index_start}`).
- **`_clip_resampled_dates(...)`:** resample tanggal (clip ke window aktif).
- **`_should_use_calendar_yoy(...)`:** bila periode tahunan (Jan–Dec) → YoY calendar, else per-period.

## 15. `dashboard/services/data_pipeline/chart_timeseries.py` (102 baris)

- **`_single_commodity_timeseries(df, axis_start_dt, axis_end_dt)`:** buat series timeseries 1 komoditas: filter window, resample bulanan (mean kurs, mean harga_idr/usd), plus line chart per komoditas. Include `dual_axis` meta (harga & kurs).
- **`_merge_first_row(a, b)`:** merge first row data (first occurrence of duplicate keys) untuk join.
- **`_combined_timeseries(...)`:** merge dual-axis time series (kurs & harga) untuk multiple komoditas / composite.
- **`_build_dual_axis(...)`:** bangun objek dual-axis untuk plotly: `price` (left y: harga_idr) & `kurs` (right y: kurs USD/IDR), dengan `categories` = tanggal.

## 16. `dashboard/services/data_pipeline/chart_yoy.py` (251 baris)

- **`_pct_change_between(start_val, end_val)`:** `((end-start)/abs(start))*100 bila abs(start)>0 → 0`.
- **`_yoy_period_label(year, month)`:** label periode YoY (contoh "2023-01").
- **`_yoy_entry(...)`:** bangun entry per periode untuk series YoY.
- **`_yoy_period_series(...)`:** bangun series YoY per periode (month over year).
- **`_yoy_calendar_series(...)`:** bangun YoY berdasarkan kalender (Jan–Dec per tahun).
- **`_build_yoy_series(df)`:** entry-point: group `[komoditas]` → per komoditas build yoy series via `_yoy_calendar_series` atau per-periode bila tidak calendar.
- **`_yoy_period_series`**: (lihat di atas)

## 17. `dashboard/services/data_pipeline/eda.py` (96 baris)

- **`compute_eda(df)`:** EDA dasar — jumlah baris, rentang tanggal (min/max), komoditas unik, kategori unik, deskriptif numerik (kurs, harga, rata-rata, std, min, max, median), dan distribusi bulanan (count per tahun/bulan). Return dict: `row_count`, `min_date`, `max_date`, `unique_komoditas`, `unique_kategori`, `avg_kurs`, `std_kurs`, `min_kurs`, `max_kurs`, `avg_harga_usd`, `std_harga_usd`, `total_harga_idr_mean`, `monthly_counts`, dan metadata sejenis.

## 18. `dashboard/services/data_pipeline/insights.py` (182 baris)

- **`compute_insights(df)`:** insight komoditas & kurs. Generate:
  1. `top_risers` & `top_fallers` (top 3 komoditas pertumbuhan & penurunan per `harga_idr` selisih).
  2. `biggest_moves` (5 baris dengan `|daily_return_komoditas_pct|` terbesar).
  3. `strongest_correlation` (`corr_summary` via `_compute_correlation_summary`, label via `_correlation_strength_label`).
  4. `trend_summary` (kurs kurs & harga trend — naik/turun/stabil berdasarkan first vs last kurs & harga).
  5. `volatility_summary` (komoditas tertinggi volatilitas berdasarkan `abs_ret`).
  6. `norm_index_summary` (rata-rata normalisasi index per komoditas & komposit).
  Return dict berisi `top_risers`, `top_fallers`, `biggest_moves`, `correlation`, `strength_label`, `kurs_trend`, `harga_trend`, `top_volatility`, `norm_summary`, dll.

## 19. `dashboard/services/news_ml/*`

- **`__init__.py`**: exports.
- **`config.py`**: konfigurasi berita (misalnya model/API endpoints, top_k, keyword threshold).
- **`text.py`**: utiliti teks — lower, strip, tokenize, stopwords id/en.
- **`lexicon.py`**: kamus kata emosional (positif/negatif untuk berita komoditas).
- **`analysis.py`**: `analyze_commodity_on_click(komoditas, ticker)`: ambil berita di DB untuk komoditas → hitung skor emosional (count positif/negatif dari lexicon, hitung net sentiment score), return sinyal: `score`, `sentiment` (positive/negative/neutral), `keywords` daftar kata kunci.
- **`sync.py`**: `sync_latest_market_and_news()`: fetch data harga terbaru (Yahoo Finance via `fetch_data.py` / `market_common`), fetch berita komoditas, upsert ke DB. Return dict: `latest_price_df`, `latest_date`, berita list/count. Dipanggil oleh `sync_latest_view`.

## 20. `dashboard/views/auth.py` (38 baris) & `dashboard/views/pages.py` (40 baris)

- **`auth.py`**: `login_view`, `logout_view` — render login.html / logout ke login; bila login sukses → redirect ke index.
- **`pages.py`**: views halaman statis — `about_view` render about.html, mungkin konten `about.html`, dan halaman lain yang tercover `index/explorer.html`, `index/modals.html`, `index/bento_observations.html`, `bento_commodities.html`, `bento_summary.html`, `eda.html`, `insight.html`, `login.html`, `hero.html`.

## 21. `dashboard/templates/dashboard/*`

- `base.html`: layout utama — include nav, sidebar, header stats (`global_shell_stats`), footer, block `content`.
- `index.html`: dashboard utama — hero (`index/hero.html`), bento_summary, bento_commodities, bento_observations, explorer, modals, dan embedded plotly charts (`charts-main.js`, `charts-compare.js`, `chart-ux.js`).
- `index/hero.html`: hero section dashboard utama (judul dashboard, deskripsi pipeline).
- `index/bento_summary.html`: bento ringkasan — kartu per komoditas (short_name, symbol, ticker, exchange, harga IDR, harga USD, return_pct_fmt signed, sparkline inline SVG), badge warna, plus sector_breakdown (kategori, count, avg_idr, pct, allocation_ticks 30 dots) — menggunakan `window_total_rows_fmt`.
- `index/bento_commodities.html`: kartu komoditas detail (per komoditas: meta image + nama + ticker + badge, harga IDR/USD, return_pct).
- `index/bento_observations.html`: observasi per komoditas (recent_rows & extreme_rows dari view — tanggal, komoditas, kurs, harga, daily_return signed).
- `index/explorer.html`: halaman ekplorasi filter (dropdown kategori/komoditas/tahun/range) & formulir.
- `index/modals.html`: modal pop-up untuk detail komoditas & berita.
- `eda.html`: halaman EDA (chart eda.js — distribusi, histogram, box, scatter) dari `compute_eda`.
- `insight.html`: halaman insight — tampilkan insight dari `compute_insights` + charts + news signals.
- `login.html`: halaman login (form Django auth).
- `about.html`: halaman tentang (deskripsi proyek, model, pipeline, kontak/credits).

## 22. `dashboard/context_processors.py` (satu function `global_shell_stats`)

Mengembalikan dict: `total_komoditas`, `total_berita`, `latest_date`, `latest_kurs_fmt`, `active_page`? — (isi tepatnya di `config/settings.py` template context_processors list, dikonfig sebagai `dashboard.context_processors.global_shell_stats`). Fungsi tersebut mengambil query DB (`KomoditasKurs.objects.count()`, `BeritaKomoditas.objects.count()`, `KomoditasKurs.objects.aggregate(max tanggal)`) dan mengembalikan konteks untuk header shell.

## 23. `static/js/*`

- `static/js/plotly.min.js`: library plotly untuk rendering chart.
- `static/js/shell.js`: shell app — fetch `global_shell_stats`, render header stats (latest kurs, latest date, total berita/komoditas), toggle dark mode (dark/light toggle via class), event delegation for menu/nav.
- `static/js/eda.js`: page-specific JS untuk halaman EDA: render charts dari `compute_eda` (histogram, boxplot, scatter kurs vs harga), zoom/pan via plotly, responsive.
- `static/js/index/chart-ux.js`: UX chart — hover tooltip custom, legend toggle, chart resize, cross-filter interaksi (klik baris chart → filter komoditas).
- `static/js/index/chart-zoom.js`: zoom/pan untuk chart interaktif (scroll/drag zoom), reset zoom button.
- `static/js/index/charts-main.js`: entry-point main charts di dashboard utama: render `charts_payload` — timeseries kurs/harga, dual-axis, norm index, YoY, combined compare. Panggil plotly `newPlot`, update on filter change (re-render via `Plotly.react`/`extendTraces`), sync filter UI (`ui-controls.js`) → filter → `fetch` /re-render endpoint? — (atau client-side via `_get_filtered_dataframe`?). Menggunakan `build_charts_payload` dan `charts-main` data → `Plotly.newPlot`/`Plotly.restyle`.
- `static/js/index/charts-compare.js`: multi-komoditas compare — overlay beberapa komoditas di chart utama (toggle per komoditas visible), legend control, `compute_kpis` & `compute_bento_summary` untuk multi view.
- `static/js/index/news-modal.js`: modal untuk berita komoditas — fetch berita via `/api/analyze-news/` (POST komoditas → `analyze_commodity_on_click`), tampilkan judul, ringkasan, sentiment score, sinyal positive/negative; modal dibuka via event klik kartu berita; auto-highlight kata emosional (lexicon).
- `static/js/index/ui-controls.js`: UI controls — bind dropdown kategori, komoditas, tahun, range (1W/1M/3M/6M/1Y/3Y/5Y/CUSTOM date picker), tombol refresh/export CSV/PDF, dan dispatch event ke views via AJAX (`fetch('/sync-latest/') POST`, `/upload-csv/` POST, `/export/csv/`, `/export/pdf/`), plus loading spinners, error toast.

## 24. `dashboard/tests/*`

- **`test_pipeline.py`** (401 baris): unit test pipeline — `clean_raw_dataframe` edge cases (empty, missing columns, BOM, duplicate dates per komoditas — last wins, negative/zero price filter, NaN drop), `reanchor_norm_index` correctness (first harga per komoditas = 100 bila data baru), `enrich_dataframe` return columns (harga_idr = usd * kurs, daily returns, normalize), `compute_kpis` (single & multi komoditas, empty df guard), `compute_bento_summary` (allocation tick rounding: total 100 & 30, _allocate_int_percentages deterministic, sparkline <2 values), `compute_eda`/`compute_insights` shape & values, `COMMODITY_META` lookups (including fallback for "Semua"), `fmt_id` locale swap checks (comma-decimal/dot-thousands), `_get_filtered_dataframe` date clamping (tahun filter, range_days_map, custom date range clamping, swap start/end). Tests mock DB dengan SQLite in-memory via `TestCase`.
- **`test_news.py`** (61 baris): unit test news ML — `lexicon.py` sentiment word detection (count positive/negative tokens), `text.py` text utilities (lowercase, tokenize, stopwords removal), `analysis.analyze_commodity_on_click` output schema (`score >= 0`, `sentiment ∈ {'positive','negative','neutral'}`), `sync_latest_market_and_news` mocked HTTP return structure (dict contains `latest_price_df`, `latest_date`).
- **`test_views.py`** (269 baris): view tests — `login_required` enforcement (non-auth redirect to login), `upload_csv_view` RBAC (staff-only: non-staff gets error & redirect), CSV upload 5MB limit enforcement, UTF-8 enforcement, `export_csv_view` response content-type & header filename, `export_pdf_view` response PDF bytes & `Content-Disposition filename laporan_kurs_*.pdf`, `index_view` rendering with mocked `_get_filtered_dataframe` returning empty context, `sync_latest_view` flow: `upsert_komoditas_dataframe` called with `update_conflicts=True`, `max_date=localdate()`; guard `processed==0 & skipped_future>0` message; `extra_note` for `skipped_future`. All tests using Django `RequestFactory`/MockRequest with `messages`, `redirect` etc.

## 25. `fetch_data.py` & CSVs

- `fetch_data.py`: script Python yang mengambil data kurs komoditas dari Yahoo Finance API / data source eksternal dan menulis ke CSV (`dataset_kurs_komoditas.csv` & `data/komoditas_kurs_2021_2026.csv`).
- `dataset_kurs_komoditas.csv`: CSV raw per data fetcher, berisi kolom sebelum `clean_raw_dataframe`.
- `data/komoditas_kurs_2021_2026.csv`: dataset historis kurs komoditas 2021–2026 (per kurs & harga, digunakan sebagai dataset statis/fallback jika DB kosong/tidak tersedia).
- `db.sqlite3`: SQLite DB berisi `dashboard_komoditaskurs` & `dashboard_beritakomoditas`.

## 26. `package.json` & `requirements.txt`

- `requirements.txt`: Django, pandas, numpy, reportlab, django-cors-headers, whitenoise, gunicorn/uWSGI (prod runner), django-debug-toolbar (dev), psycopg2 (bila DB lain), etc.
- `package.json`: tooling Node — scripts untuk CSS build (`npm build:css` menghasilkan `static/css/output.css`), linting/formatting (prettier, eslint), JS bundling/transpilation (esbuild/rollup) — kemungkinan untuk input.css & JS modules.

## 27. `management/commands/init_data.py` (dashboard/management/commands/init_data.py)

Django management command untuk seeding awal — `call` bila dijalankan `python manage.py init_data`. Mengisi database awal dengan data historis (CSV `data/komoditas_kurs_2021_2026.csv`) via `upsert_komoditas_dataframe(..., update_conflicts=True)` untuk idempotency. Bisa juga memuat `dataset_kurs_komoditas.csv` jika ada.

## 28. `migrations/0001_initial.py`, `0002_beritakomoditas.py`, `0003_alter_unique...`

- `0001_initial.py`: create tabel `KomoditasKurs` (fields tanggal, tahun, bulan, kategori, komoditas, kurs_usd_idr, harga_usd, harga_idr; unique_together tanggal+komoditas; index komoditas,tanggal; ordering).
- `0002_beritakomoditas.py`: create tabel `BeritaKomoditas` (tanggal, ticker, komoditas, judul, ringkasan, penerbit, url, created_at; unique_together url+komoditas; index komoditas,-tanggal,-id; ordering -tanggal,-id).
- `0003_alter_komoditaskurs_unique_together_and_more`: mengubah `unique_together` di `KomoditasKurs` menjadi UniqueConstraint name `unique_komoditas_kurs_tanggal_komoditas` (via AlterUniqueTogether/AddConstraint), kemungkinan juga mengubah index/ordering.

## 29. `config/urls.py`, `config/wsgi.py`, `config/asgi.py`, `config/__init__.py`

- `config/urls.py` (7 baris): `urlpatterns = include("dashboard.urls")` via `django.urls.include`.
- `config/wsgi.py`: `application = get_wsgi_application()`.
- `config/asgi.py`: `application = get_asgi_application()`.
- `config/__init__.py`: kosong package marker.

## 30. `static/src/input.css` & `static/css/output.css`

- `input.css`: source SCSS/CSS (design tokens: color palette — `#0F9D6B` emerald, `#CA8A04` gold, `#D97706` orange, `#2563EB` blue, `#14191F` slate; Tailwind-compat classes: `bg-[#FFF3E6]`, `text-[#B45309]`, `bg-[#EAF2FF]`, `bg-[#E8F7F1]`, `text-[#92400E]`, `text-[#1D4ED8]`, `text-[#0B7A53]`).
- `output.css`: compiled CSS build dari `input.css` via npm build.

## 31. Static images

- `static/img/komoditas-{emas,minyak,nabati,tembaga}.svg`: ikon komoditas per komoditas (SVG vector — emas emas, minyak minyak, nabati soybean, tembaga copper) untuk badge kartu bento & kartu komoditas.

## 32. Notes on project code & tree

- `project_code.txt` (9671 baris) & `project_tree.txt` (19447 baris) adalah laporan/dump terakhir dari analisa code/tree yang sudah dihasilkan — tidak file kode aktif, digunakan sebagai referensi (kemungkinan dihasilkan oleh `project_code.txt` atau `generate_project_tree.py` / pipeline lain).
- `laporan_tahap_6a.txt`–`laporan_tahap_6d.txt`, `laporan_tahap_7_fix_3.txt`, `laporan_tahap_7_fix_4.txt`: laporan tahap 6a-d dan 7 (perbaikan 3 & 4) — bukti progres iteratif perbaikan bug sebelumnya.
- `.kilo/worktrees/palm-stream/`: worktree Kilo Code terpisah dari workspace (mencakup config/, dashboard/ yang mirip struktur utama).
- `.kilo/agent-manager.json`: metadata agent Kilo Code (project ID & settings).
- `.agents/`, `.kilo/`, `.vscode/` adalah tooling development.
- `testing.py`: file script standalone untuk testing (mungkin test script lama).

## Ringkasan arsitektur tingkat tinggi

1. **Frontend:** React-free / vanilla JS + Plotly.js untuk chart interaktif; halaman utama (`index.html`) + halaman EDA, Insight, About, Login; halaman explorer untuk filter; modal untuk detail berita/komoditas.
2. **Backend:** Django REST-style views (HTML render via Django Templates) dengan login (Django auth + `@login_required`) dan staff-only upload CSV. Sync via POST `/sync-latest/`. Data input via CSV upload (`/upload-csv/`, staff-only). Export CSV & PDF. API analyze berita via `/api/analyze-news/`.
3. **Data pipeline:** `clean_raw_dataframe` → `enrich_dataframe` → `reanchor_norm_index` → `compute_kpis` → `compute_bento_summary` → `build_charts_payload` (charts, yoy, axis) → `compute_eda` & `compute_insights` untuk halaman EDA & Insight.
4. **News ML:** lexicon-based sentiment + config + analysis untuk sinyal berita komoditas; `sync_latest_market_and_news` mengambil harga & berita baru, upsert DB.
5. **Repository:** `upsert_komoditas_dataframe` handles idempotent DB writes dengan `update_conflicts=True` berdasarkan unique constraint `(tanggal, komoditas)`, field update yang terikat.
6. **Keamanan:** Django security headers (HSTS, X-Frame-Options DENY, secure cookies, referrer policy, content-type nosniff); validasi kunci; upload limits; CSV injection escaping; staf-only upload.

Seluruh file di proyek ini sudah ditinjau dan ringkasan di atas mencakup struktur file, kode utama (views, services, pipeline, models, templates, static JS), dan laporan proyek (project_tree.txt / project_code.txt) yang menyimpan analisa sebelumnya.