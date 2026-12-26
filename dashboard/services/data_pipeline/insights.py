import pandas as pd
from .cleaning import enrich_dataframe
from .core import fmt_id, fmt_id_signed
from .kpis import _compute_correlation_summary
def compute_insights(df: pd.DataFrame) -> list:
    if df is None or df.empty:
        return []
    df = enrich_dataframe(df)
    findings = []
    corr = _compute_correlation_summary(df)
    corr_usd = corr["r_level_usd"]
    corr_idr = corr["r_level_idr"]
    corr_ret_usd = corr["r_return_usd"]
    corr_ret_idr = corr["r_return_idr"]
    if abs(corr_usd) < 0.05:
        arah_usd = "sangat lemah atau cenderung netral"
    elif corr_usd < 0:
        arah_usd = "negatif"
    else:
        arah_usd = "positif"
    if corr["is_multi"]:
        cakupan_desc = "indeks gabungan (Base=100) lintas komoditas"
    else:
        cakupan_desc = f"harga {df['komoditas'].iloc[0]}"
    findings.append(
        {
            "judul": "1. Hubungan Nilai Tukar USD/IDR dengan Harga Global (USD) dan Konversi Rupiah (IDR)",
            "angka": f"r Level IDR: {fmt_id_signed(corr_idr, 3)} | r Return IDR: {fmt_id_signed(corr_ret_idr, 3)}",
            "temuan": (
                f"Pada {cakupan_desc}, level kurs USD/IDR berhubungan {arah_usd} dengan sisi Dolar AS "
                f"(r level USD = {fmt_id_signed(corr_usd, 3)}; r return harian USD = {fmt_id_signed(corr_ret_usd, 3)}). "
                f"Pada sisi Rupiah, korelasi level tercatat r = {fmt_id_signed(corr_idr, 3)} "
                f"dan korelasi return harian sebesar r = {fmt_id_signed(corr_ret_idr, 3)}. "
                "Korelasi level IDR biasanya lebih kuat secara mekanis karena nilai kurs menjadi faktor pengali langsung pada konversi Harga_IDR."
            ),
            "rekomendasi": (
                "Pelaku usaha impor bahan baku perlu mempertimbangkan lindung nilai (hedging) valas ketika kurs USD/IDR "
                "mendekati batas atas kuartil, serta memantau korelasi return harian agar tidak hanya mengandalkan korelasi level harga."
            ),
        }
    )
    perf_list = []
    for kom, grp in df.groupby("komoditas"):
        grp_s = grp.sort_values("tanggal")
        first_usd = float(grp_s["harga_usd"].iloc[0])
        first_idr = float(grp_s["harga_idr"].iloc[0])
        if first_usd <= 0 or first_idr <= 0:
            continue
        pct_usd = ((float(grp_s["harga_usd"].iloc[-1]) - first_usd) / first_usd) * 100.0
        pct_idr = ((float(grp_s["harga_idr"].iloc[-1]) - first_idr) / first_idr) * 100.0
        gap_pct = pct_idr - pct_usd
        perf_list.append((kom, pct_usd, pct_idr, gap_pct))
    if perf_list:
        perf_list.sort(key=lambda x: abs(x[3]), reverse=True)
        top_kom, top_usd, top_idr, selisih_konversi = perf_list[0]
        selisih_rounded = round(selisih_konversi, 2)
        arah_harga = "kenaikan" if top_idr > 0 else ("penurunan" if top_idr < 0 else "stabilitas")
        if selisih_rounded > 0:
            arah_kurs = "pelemahan kurs USD/IDR (termasuk efek interaksi perkalian dengan return global USD)"
        elif selisih_rounded < 0:
            arah_kurs = "penguatan kurs USD/IDR (termasuk efek interaksi perkalian dengan return global USD)"
        else:
            arah_kurs = "pergerakan kurs USD/IDR yang relatif stabil"
        if len(perf_list) > 1:
            judul_efek = f"2. Selisih Konversi Rupiah Terbesar Terlihat pada Komoditas {top_kom}"
        else:
            judul_efek = f"2. Dampak Konversi Rupiah pada Komoditas {top_kom}"
        findings.append(
            {
                "judul": judul_efek,
                "angka": f"Selisih: {fmt_id_signed(selisih_konversi, 2)} pp (IDR {fmt_id_signed(top_idr, 2)}% | USD {fmt_id_signed(top_usd, 2)}%)",
                "temuan": (
                    f"Sepanjang periode analisis, {arah_harga} harga {top_kom} dalam satuan Rupiah ({fmt_id_signed(top_idr, 2)}%) "
                    f"berkaitan dengan {arah_kurs}, menghasilkan selisih sebesar {fmt_id_signed(selisih_konversi, 2)} "
                    f"poin persentase dibandingkan perubahan harga globalnya dalam USD ({fmt_id_signed(top_usd, 2)}%)."
                ),
                "rekomendasi": (
                    f"Gunakan indikator harga {top_kom} dalam satuan Rupiah (bukan hanya harga acuan bursa internasional) "
                    "saat menyusun anggaran pengadaan tahunan maupun proyeksi margin ekspor."
                ),
            }
        )
    vol_df = (
        df.groupby("komoditas")["daily_return_komoditas_pct"]
        .std()
        .fillna(0.0)
        .sort_values(ascending=False)
    )
    most_vol_kom = vol_df.index[0]
    most_vol_std = float(vol_df.iloc[0])
    if len(vol_df) > 1:
        least_vol_kom = vol_df.index[-1]
        least_vol_std = float(vol_df.iloc[-1])
        vol_judul = f"3. Volatilitas Harian Tertinggi Berhubungan dengan Sektor {most_vol_kom}"
        vol_temuan = (
            f"Fluktuasi return harian paling tinggi tercatat pada {most_vol_kom} "
            f"(standar deviasi harian {fmt_id(most_vol_std, 2)}%), lebih besar dibandingkan {least_vol_kom} "
            f"yang relatif lebih stabil ({fmt_id(least_vol_std, 2)}% per hari)."
        )
    else:
        vol_judul = f"3. Tingkat Volatilitas Harian Komoditas {most_vol_kom}"
        vol_temuan = (
            f"Selama periode filter aktif, hanya satu komoditas yang dianalisis sehingga tidak dilakukan "
            f"perbandingan lintas komoditas. Standar deviasi return harian {most_vol_kom} tercatat sebesar "
            f"{fmt_id(most_vol_std, 2)}% per hari."
        )
    findings.append(
        {
            "judul": vol_judul,
            "angka": f"Std. Deviasi: {fmt_id(most_vol_std, 2)}% / hari",
            "temuan": vol_temuan,
            "rekomendasi": (
                f"Terapkan kebijakan persediaan penyangga (buffer stock) dinamis untuk komoditas {most_vol_kom} "
                "dan hindari pembelian spot dalam volume besar pada hari dengan lonjakan volatilitas di atas batas IQR."
            ),
        }
    )
    kurs_daily = (
        df.groupby("tanggal", as_index=False)["kurs_usd_idr"]
        .mean()
        .sort_values("tanggal")
    )
    kurs_daily["tahun"] = pd.to_datetime(kurs_daily["tanggal"]).dt.year
    yearly_kurs = kurs_daily.groupby("tahun")["kurs_usd_idr"].mean().sort_index()
    peak_year = int(yearly_kurs.idxmax())
    peak_kurs_val = float(yearly_kurs.max())
    low_year = int(yearly_kurs.idxmin())
    low_kurs_val = float(yearly_kurs.min())
    if len(yearly_kurs) > 1:
        kurs_judul = "4. Pergeseran Rata-rata Tahunan Kurs USD/IDR Berhubungan dengan Biaya Lintas Sektor"
        if round(peak_kurs_val, 2) != round(low_kurs_val, 2):
            kurs_angka = f"Puncak {peak_year}: Rp {fmt_id(peak_kurs_val, 0)} | Terendah {low_year}: Rp {fmt_id(low_kurs_val, 0)}"
            kurs_temuan = (
                f"Rata-rata tahunan kurs USD/IDR berada pada rentang terendah Rp {fmt_id(low_kurs_val, 2)} "
                f"(tahun {low_year}) hingga puncak Rp {fmt_id(peak_kurs_val, 2)} (tahun {peak_year}), "
                "yang berhubungan langsung dengan perubahan rata-rata harga konversi Rupiah pada sektor Energi, Logam, maupun Pertanian."
            )
        else:
            first_year = int(yearly_kurs.index[0])
            last_year = int(yearly_kurs.index[-1])
            kurs_angka = f"Rata-rata {first_year}–{last_year}: Rp {fmt_id(peak_kurs_val, 0)}"
            kurs_temuan = (
                f"Rata-rata tahunan kurs USD/IDR tercatat relatif stabil di angka Rp {fmt_id(peak_kurs_val, 2)} "
                f"sepanjang tahun {first_year} hingga {last_year}."
            )
    else:
        single_year = int(yearly_kurs.index[0])
        single_val = float(yearly_kurs.iloc[0])
        kurs_judul = f"4. Rata-rata Kurs USD/IDR Tahun {single_year} Berhubungan dengan Biaya Lintas Sektor"
        kurs_angka = f"Rata-rata {single_year}: Rp {fmt_id(single_val, 0)}"
        kurs_temuan = (
            f"Data pada filter aktif hanya mencakup tahun {single_year} dengan rata-rata kurs USD/IDR "
            f"sebesar Rp {fmt_id(single_val, 2)}, sehingga belum tersedia perbandingan pergeseran antar tahun."
        )
    findings.append(
        {
            "judul": kurs_judul,
            "angka": kurs_angka,
            "temuan": kurs_temuan,
            "rekomendasi": (
                "Evaluasi ulang kontrak pembelian jangka panjang setiap pergantian semester dengan memasukkan "
                "klausul penyesuaian kurs (currency adjustment clause) bila deviasi kurs melebihi 3,00%."
            ),
        }
    )
    return findings