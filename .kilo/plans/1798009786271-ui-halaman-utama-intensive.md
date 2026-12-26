# Rencana Perbaikan UI Intensif — Halaman Utama MacroKurs

## Tujuan
Grafik utama harus menonjol di atas, mudah dibaca, dan estetik; susunan elemen halaman utama (hero, bento, explorer) diperbaiki agar hierarki visual jelas, tidak memaksa scroll berlebih, dan konsisten tema gelap/terang.

## Masalah yang diidentifikasi (berdasarkan codebase)
1. `chart-overview-main` di kolom kanan hero (`lg:col-span-9`), tinggi kecil `h-64 sm:h-72 lg:h-80 xl:h-[320px]`; terasa sempit dan terpendam sebelah kanan panel statistik gelap.
2. Grafik tidak dibungkus card; `paper_bgcolor` transparan ditempel langsung pada latar halaman putih → batas plot hilang, kontras rendah.
3. Transisi tema gelap (hero) ke terang (bento/explorer) tiba-tiba tanpa penutup visual.
4. Filter tersembunyi di balik tombol "Filter" (drawer hidden); opsi rentang waktu tidak langsung terlihat.
5. Tombol rentang `1B`, `3B`, `6B`, `1T`, `3T`, `Semua` labels crimp/tidak intuitif.
6. Explorer di bawah dengan 4 tab grafik masing-masing `h-72` tumpak vertikal → banyak scroll.
7. Kartu bento (komoditas 5, ringkasan 4, observasi 3) menumpuk di bawah grafik; hierarki visual membingungkan.

## Berkas terlibat
- `dashboard/templates/dashboard/index.html`
- `dashboard/templates/dashboard/index/hero.html`
- `dashboard/templates/dashboard/index/explorer.html`
- `dashboard/templates/dashboard/index/bento_commodities.html`
- `dashboard/templates/dashboard/index/bento_summary.html`
- `dashboard/templates/dashboard/index/bento_observations.html`
- `dashboard/templates/dashboard/index/modals.html`
- `dashboard/templates/dashboard/base.html`
- `static/src/input.css`
- `static/js/index/charts-main.js` (tinggi/aspek grafik, margin)
- `static/js/index/ui-controls.js` (resize chart)

## Keputusan desain
- Grafik utama dipindahkan ke atas lebar penuh (atau dominated) di dalam card terang dengan bayangan, di bawah hero ringkas.
- Panel statistik dihero difatringkas menjadi bar KPI horizontal di bawah grafik, atau dipindahkan ke kartu terpisah yang rapi.
- Grafik dibungkus `mk-bento-card` / card terang dengan `rounded-2xl`, border halus, bayangan; tinggi minimum diperbesar (`lg:h-[420px]`).
- Filter dipindahkan ke atas grafik sebagai bar ringkas (tidak drawer tersembunyi), atau drawer tetap namun tombol lebih jelas.
- Tombol rentang diganti label jelas: `1 Bulan`, `3 Bulan`, `6 Bulan`, `1 Tahun`, `3 Tahun`, `Semua`.
- Explorer section: tinggi grafik tab dikecilkan (`h-64`), judul tab disederhanakan, jeda antar section diperbesar.
- Tema konsisten: hero tidak lagi gelap mencolok; gunakan latar terang dengan aksen biru/oranye agar tidak tiba-tiba berubah tema.
- Pertahankan semua fungsionalitas yang ada: zoom, pan, modal layar penuh, reset zoom, tooltip, legenda, filter tanggal/kategori/komoditas/tahun.

## Tugas implementasi (urutan)
1. Susun ulang `index.html`: section hero di atas, lalu grafik utama lebar penuh dalam card, kemudian bar KPI, lalu bento grid, lalu explorer.
2. Revisi `hero.html`: hero jadi ringkas (judul + rentang + tombol aksi utama), hapus panel statistik gelap yang menjepit grafik; pindahkan KPI ke bar terpisah di bawah grafik.
3. Tambah kelas card di `input.css` (atau gunakan `mk-bento-card`) untuk wadah grafik utama; atur `paper_bgcolor` putih via `charts-main.js` agar kontras pada latar terang.
4. Perbarui `charts-main.js`: tinggi minimal grafik, margin yang lebih longgar, `paper_bgcolor: "#FFFFFF"`, `plot_bgcolor: "#FFFFFF"`, grid warna abu terang.
5. Perbarui `explorer.html`: kurangi tinggi grafik tab menjadi `h-64`, rapihkan tab, tambah spasi antar tab/section.
6. Revisi `bento_commodities.html`, `bento_summary.html`, `bento_observations.html`: grid yang lebih seimbang, jeda antar kartu, tipografi yang lebih rapi.
7. Perbarui `modals.html` jika diperlukan agar modal grafik konsisten dengan gaya card baru.
8. Perbarui `ui-controls.js` / `chart-zoom.js` jika resize perlu disesuaikan untuk wadah grafik yang lebih besar.
9. Build ulang CSS (`npm run build:css`) jika kelas Tailwind baru ditambahkan.
10. Verifikasi: `node --check static/js/index/charts-main.js`, `manage.py check`, dan uji visual manual pada halaman utama.

## Validasi
- Grafik utama terlihat di atas, lebar penuh, dalam card, tinggi memadai.
- Tidak ada overlap elemen; scroll tidak berlebih sebelum konten utama.
- Semua fungsi grafik (zoom, pan, modal, reset, tooltip) masih berfungsi.
- Build CSS dan syntax check JS lolos.
- Django system check dan tes tetap lolos.

## Catatan
- Jangan mengubah file Python (views, pipeline, models) kecuali konteks data yang sudah ada cukup.
- Jangan menghapus fitur; hanya menyusun ulang tampilan dan memperbaiki estetik.
- Ponytail: jika akhirnya diperlukan animasi transisi antar section, tambahkan nanti sebagai lapisan opsional; saat ini prioritaskan tata letak dan kontras.