import numpy as np
import pandas as pd


REQUIRED_COLUMNS = {"tanggal", "kategori", "komoditas", "kurs_usd_idr", "harga_usd"}


def clean_raw_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Pipeline pembersihan data Pandas: standardisasi kolom, duplikat, missing value, tipe data."""
    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]

    missing_cols = REQUIRED_COLUMNS - set(df.columns)
    if missing_cols:
        raise ValueError(f"Kolom wajib tidak ditemukan pada CSV: {', '.join(missing_cols)}")

    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    df["kurs_usd_idr"] = pd.to_numeric(df["kurs_usd_idr"], errors="coerce")
    df["harga_usd"] = pd.to_numeric(df["harga_usd"], errors="coerce")

    df["kategori"] = df["kategori"].astype(str).str.strip()
    df["komoditas"] = df["komoditas"].astype(str).str.strip()

    df = df.dropna(subset=["tanggal", "kategori", "komoditas", "kurs_usd_idr", "harga_usd"])
    df = df[(df["kurs_usd_idr"] > 0) & (df["harga_usd"] > 0)]
    df = df.drop_duplicates(subset=["tanggal", "komoditas"], keep="last")

    df["tahun"] = df["tanggal"].dt.year
    df["bulan"] = df["tanggal"].dt.month
    if "harga_idr" in df.columns:
        df["harga_idr"] = pd.to_numeric(df["harga_idr"], errors="coerce")
    df["harga_idr"] = df.get("harga_idr", pd.Series(dtype=float)).fillna(
        df["harga_usd"] * df["kurs_usd_idr"]
    )

    df = df.sort_values(["komoditas", "tanggal"]).reset_index(drop=True)
    return df


def enrich_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Menambahkan fitur turunan deret waktu dan normalisasi Base=100."""
    df = df.copy()
    df["tanggal"] = pd.to_datetime(df["tanggal"])
    df = df.sort_values(["komoditas", "tanggal"]).reset_index(drop=True)

    df["daily_return_kurs_pct"] = (
        df.groupby("komoditas")["kurs_usd_idr"].pct_change().fillna(0.0) * 100
    )
    df["daily_return_komoditas_pct"] = (
        df.groupby("komoditas")["harga_usd"].pct_change().fillna(0.0) * 100
    )
    df["daily_return_idr_pct"] = (
        df.groupby("komoditas")["harga_idr"].pct_change().fillna(0.0) * 100
    )

    first_usd = df.groupby("komoditas")["harga_usd"].transform("first")
    first_idr = df.groupby("komoditas")["harga_idr"].transform("first")
    first_kurs = df.groupby("komoditas")["kurs_usd_idr"].transform("first")

    df["indeks_usd_base100"] = (df["harga_usd"] / first_usd) * 100
    df["indeks_idr_base100"] = (df["harga_idr"] / first_idr) * 100
    df["indeks_kurs_base100"] = (df["kurs_usd_idr"] / first_kurs) * 100
    return df


def compute_kpis(df: pd.DataFrame) -> dict:
    if df.empty:
        return {
            "avg_kurs": 0,
            "kurs_change_pct": 0,
            "avg_harga_idr": 0,
            "max_volatility_pct": 0,
            "max_volatility_label": "-",
            "total_rows": 0,
        }

    df_kurs = df[["tanggal", "kurs_usd_idr"]].drop_duplicates("tanggal").sort_values("tanggal")
    avg_kurs = float(df_kurs["kurs_usd_idr"].mean())
    first_kurs = float(df_kurs["kurs_usd_idr"].iloc[0])
    last_kurs = float(df_kurs["kurs_usd_idr"].iloc[-1])
    kurs_change_pct = ((last_kurs - first_kurs) / first_kurs) * 100 if first_kurs else 0.0

    avg_harga_idr = float(df["harga_idr"].mean())

    abs_ret = df["daily_return_komoditas_pct"].abs()
    max_idx = abs_ret.idxmax()
    max_row = df.loc[max_idx]

    return {
        "avg_kurs": round(avg_kurs, 2),
        "kurs_change_pct": round(kurs_change_pct, 2),
        "avg_harga_idr": round(avg_harga_idr, 2),
        "max_volatility_pct": round(float(abs_ret.max()), 2),
        "max_volatility_label": f"{max_row['komoditas']} ({max_row['tanggal'].strftime('%Y-%m-%d')})",
        "total_rows": int(len(df)),
    }


def build_charts_payload(df: pd.DataFrame, selected_komoditas: str) -> dict:
    if df.empty:
        return {}

    # 1. Dual-Axis Smooth Spline Area Chart (Gaya Overview Referensi)
    if selected_komoditas != "Semua":
        df_line = df[["tanggal", "kurs_usd_idr", "harga_idr"]].sort_values("tanggal").copy()
        y2_col = "harga_idr"
        y2_title = f"Harga {selected_komoditas} (IDR)"
    else:
        df_line = (
            df.groupby("tanggal", as_index=False)
            .agg({"kurs_usd_idr": "first", "indeks_idr_base100": "mean"})
            .sort_values("tanggal")
        )
        y2_col = "indeks_idr_base100"
        y2_title = "Indeks Harga IDR (Base = 100)"

    # Haluskan ke rata-rata mingguan jika rentang > 220 hari agar gelombang spline proporsional
    if len(df_line) > 220:
        df_line = (
            df_line.set_index("tanggal")
            .resample("W-FRI")
            .mean()
            .dropna()
            .reset_index()
        )

    kurs_vals = df_line["kurs_usd_idr"].round(2).tolist()
    sec_vals = df_line[y2_col].round(2).tolist()

    kurs_min, kurs_max = min(kurs_vals), max(kurs_vals)
    sec_min, sec_max = min(sec_vals), max(sec_vals)
    kurs_pad = (kurs_max - kurs_min) * 0.18 or kurs_min * 0.02
    sec_pad = (sec_max - sec_min) * 0.18 or sec_min * 0.02

    dual_axis = {
        "dates": df_line["tanggal"].dt.strftime("%d %b %Y").tolist(),
        "kurs": kurs_vals,
        "kurs_range": [round(kurs_min - kurs_pad, 2), round(kurs_max + kurs_pad, 2)],
        "secondary": sec_vals,
        "secondary_range": [round(sec_min - sec_pad, 2), round(sec_max + sec_pad, 2)],
        "secondary_title": y2_title,
    }

    # 2. Donut Chart Proporsi Sektor (Kartu Kanan)
    sector_counts = df.groupby("kategori")["harga_idr"].count()
    sector_donut = {
        "labels": sector_counts.index.tolist(),
        "values": [int(v) for v in sector_counts.values.tolist()],
        "total": int(sector_counts.sum()),
    }

    # 3. Grouped Bar Chart: Pertumbuhan Harga Tahunan (YoY %) per Komoditas
    df_yearly = (
        df.groupby(["tahun", "komoditas"], as_index=False)["harga_idr"]
        .mean()
        .sort_values(["komoditas", "tahun"])
    )
    df_yearly["yoy_pct"] = df_yearly.groupby("komoditas")["harga_idr"].pct_change() * 100
    df_yearly = df_yearly.dropna(subset=["yoy_pct"])
    bar_series = []
    for kom, grp in df_yearly.groupby("komoditas"):
        bar_series.append(
            {
                "name": kom,
                "years": grp["tahun"].astype(str).tolist(),
                "values": grp["yoy_pct"].round(2).tolist(),
            }
        )

    # 4 & 5. Boxplot & Histogram Distribusi Daily Return (%)
    dist_series = []
    for kom, grp in df.groupby("komoditas"):
        returns = grp["daily_return_komoditas_pct"].iloc[1:].round(3).tolist()
        dist_series.append({"name": kom, "returns": returns})

    # 6. Scatter Plot: Kurs USD/IDR vs Harga IDR
    scatter_series = []
    for kom, grp in df.groupby("komoditas"):
        sample = grp.iloc[::2] if len(grp) > 1500 else grp
        scatter_series.append(
            {
                "name": kom,
                "x": sample["kurs_usd_idr"].round(2).tolist(),
                "y": sample["harga_idr"].round(2).tolist(),
            }
        )

    # 7. Normalized Multi-Line Chart (Base = 100)
    df_kurs_norm = (
        df[["tanggal", "kurs_usd_idr", "indeks_kurs_base100"]]
        .drop_duplicates("tanggal")
        .sort_values("tanggal")
    )
    norm_series = [
        {
            "name": "Kurs USD/IDR",
            "dates": df_kurs_norm["tanggal"].dt.strftime("%Y-%m-%d").tolist(),
            "values": df_kurs_norm["indeks_kurs_base100"].round(2).tolist(),
            "is_kurs": True,
        }
    ]
    for kom, grp in df.groupby("komoditas"):
        grp_sorted = grp.sort_values("tanggal")
        norm_series.append(
            {
                "name": f"{kom} (USD)",
                "dates": grp_sorted["tanggal"].dt.strftime("%Y-%m-%d").tolist(),
                "values": grp_sorted["indeks_usd_base100"].round(2).tolist(),
                "is_kurs": False,
            }
        )

    return {
        "dual_axis": dual_axis,
        "sector_donut": sector_donut,
        "bar_series": bar_series,
        "dist_series": dist_series,
        "scatter_series": scatter_series,
        "norm_series": norm_series,
    }



def compute_eda(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"desc_rows": [], "outlier_summary": [], "extreme_events": [], "corr_matrix": {}}

    # 1. Statistik Deskriptif
    target_cols = {
        "kurs_usd_idr": "Kurs USD/IDR (Rp)",
        "harga_usd": "Harga Komoditas (USD)",
        "harga_idr": "Harga Konversi (IDR)",
        "daily_return_kurs_pct": "Daily Return Kurs (%)",
        "daily_return_komoditas_pct": "Daily Return Komoditas (%)",
    }
    desc = df[list(target_cols.keys())].describe().T
    desc_rows = []
    for col, label in target_cols.items():
        row = desc.loc[col]
        desc_rows.append(
            {
                "variable": label,
                "count": int(row["count"]),
                "mean": round(float(row["mean"]), 2),
                "std": round(float(row["std"]), 2),
                "min": round(float(row["min"]), 2),
                "q25": round(float(row["25%"]), 2),
                "median": round(float(row["50%"]), 2),
                "q75": round(float(row["75%"]), 2),
                "max": round(float(row["max"]), 2),
            }
        )

    # 2. Deteksi Outlier Metode IQR pada Daily Return Komoditas
    outlier_summary = []
    outlier_frames = []
    for kom, grp in df.groupby("komoditas"):
        s = grp["daily_return_komoditas_pct"]
        q1 = float(s.quantile(0.25))
        q3 = float(s.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        mask = (s < lower) | (s > upper)
        outlier_frames.append(grp[mask])
        outlier_summary.append(
            {
                "komoditas": kom,
                "q1": round(q1, 2),
                "q3": round(q3, 2),
                "iqr": round(iqr, 2),
                "lower_bound": round(lower, 2),
                "upper_bound": round(upper, 2),
                "outlier_count": int(mask.sum()),
            }
        )

    df_outliers = pd.concat(outlier_frames, ignore_index=True) if outlier_frames else pd.DataFrame()
    extreme_events = []
    if not df_outliers.empty:
        df_outliers["abs_ret"] = df_outliers["daily_return_komoditas_pct"].abs()
        top_out = df_outliers.sort_values("abs_ret", ascending=False).head(15)
        for _, r in top_out.iterrows():
            extreme_events.append(
                {
                    "tanggal": r["tanggal"].strftime("%Y-%m-%d"),
                    "komoditas": r["komoditas"],
                    "kategori": r["kategori"],
                    "kurs": round(float(r["kurs_usd_idr"]), 2),
                    "harga_usd": round(float(r["harga_usd"]), 2),
                    "daily_return": round(float(r["daily_return_komoditas_pct"]), 2),
                }
            )

    # 3. Matriks Korelasi Pearson
    corr_cols = list(target_cols.keys())
    corr_labels = list(target_cols.values())
    corr_df = df[corr_cols].corr().round(3)
    corr_matrix = {
        "labels": corr_labels,
        "z": corr_df.values.tolist(),
    }

    return {
        "desc_rows": desc_rows,
        "outlier_summary": outlier_summary,
        "extreme_events": extreme_events,
        "corr_matrix": corr_matrix,
    }


def compute_insights(df: pd.DataFrame) -> list:
    """Menghasilkan 4 temuan berbasis angka aktual menggunakan bahasa 'berhubungan' (bukan 'menyebabkan')."""
    if df.empty:
        return []

    findings = []

    # Temuan 1: Korelasi Kurs USD/IDR dengan Harga USD vs Harga IDR
    corr_usd = float(df["kurs_usd_idr"].corr(df["harga_usd"]))
    corr_idr = float(df["kurs_usd_idr"].corr(df["harga_idr"]))
    arah_usd = "negatif" if corr_usd < 0 else "positif"
    findings.append(
        {
            "judul": "1. Hubungan Nilai Tukar USD/IDR dengan Harga Global (USD) dan Konversi Rupiah (IDR)",
            "angka": f"r (USD) = {corr_usd:.3f} | r (IDR) = {corr_idr:.3f}",
            "temuan": (
                f"Pergerakan kurs USD/IDR berhubungan {arah_usd} dengan harga komoditas global dalam Dolar AS "
                f"(koefisien korelasi Pearson r = {corr_usd:.3f}), sementara pada harga konversi domestik (IDR) "
                f"variabel kurs berhubungan dengan nilai r = {corr_idr:.3f}."
            ),
            "rekomendasi": (
                "Pelaku usaha impor bahan baku perlu melakukan lindung nilai (hedging) valas ketika kurs USD/IDR "
                "mendekati batas atas kuartil, karena pelemahan Rupiah tetap menahan harga domestik di level tinggi "
                "meskipun harga komoditas global terkoreksi."
            ),
        }
    )

    # Temuan 2: Komoditas dengan Kenaikan Harga Rupiah Tertinggi Sepanjang Periode
    perf_list = []
    for kom, grp in df.groupby("komoditas"):
        grp_s = grp.sort_values("tanggal")
        pct_usd = ((grp_s["harga_usd"].iloc[-1] - grp_s["harga_usd"].iloc[0]) / grp_s["harga_usd"].iloc[0]) * 100
        pct_idr = ((grp_s["harga_idr"].iloc[-1] - grp_s["harga_idr"].iloc[0]) / grp_s["harga_idr"].iloc[0]) * 100
        perf_list.append((kom, pct_usd, pct_idr))

    perf_list.sort(key=lambda x: x[2], reverse=True)
    top_kom, top_usd, top_idr = perf_list[0]
    selisih_konversi = top_idr - top_usd

    findings.append(
        {
            "judul": f"2. Efek Konversi Rupiah Paling Tinggi Terlihat pada Komoditas {top_kom}",
            "angka": f"Kenaikan IDR: {top_idr:+.2f}% vs USD: {top_usd:+.2f}%",
            "temuan": (
                f"Sepanjang periode analisis, kenaikan harga {top_kom} dalam satuan Rupiah ({top_idr:+.2f}%) "
                f"berhubungan erat dengan akumulasi pelemahan kurs USD/IDR, menciptakan selisih beban/nilai "
                f"konversi sebesar {selisih_konversi:+.2f} poin persentase dibandingkan harga globalnya ({top_usd:+.2f}%)."
            ),
            "rekomendasi": (
                f"Gunakan indikator harga {top_kom} dalam satuan Rupiah (bukan hanya harga acuan bursa internasional) "
                "saat menyusun anggaran pengadaan tahunan maupun proyeksi margin ekspor."
            ),
        }
    )

    # Temuan 3: Komoditas Paling Volatil Berdasarkan Standar Deviasi Daily Return
    vol_df = (
        df.groupby("komoditas")["daily_return_komoditas_pct"]
        .std()
        .sort_values(ascending=False)
    )
    most_vol_kom = vol_df.index[0]
    most_vol_std = float(vol_df.iloc[0])
    least_vol_kom = vol_df.index[-1]
    least_vol_std = float(vol_df.iloc[-1])

    findings.append(
        {
            "judul": f"3. Volatilitas Harian Tertinggi Berhubungan dengan Sektor {most_vol_kom}",
            "angka": f"Std. Deviasi: {most_vol_std:.2f}% / hari",
            "temuan": (
                f"Fluktuasi return harian paling ekstrem berhubungan dengan karakteristik pasar {most_vol_kom} "
                f"(standar deviasi harian {most_vol_std:.2f}%), jauh lebih tinggi dibandingkan {least_vol_kom} "
                f"yang tercatat lebih stabil ({least_vol_std:.2f}% per hari)."
            ),
            "rekomendasi": (
                f"Terapkan kebijakan persediaan penyangga (buffer stock) dinamis untuk komoditas {most_vol_kom} "
                "dan hindari pembelian spot dalam volume besar pada hari dengan lonjakan volatilitas di atas batas IQR."
            ),
        }
    )

    # Temuan 4: Pola Tahunan Kurs USD/IDR & Dampak Rata-rata Sektor
    yearly_kurs = df.groupby("tahun")["kurs_usd_idr"].mean()
    peak_year = int(yearly_kurs.idxmax())
    peak_kurs_val = float(yearly_kurs.max())
    low_year = int(yearly_kurs.idxmin())
    low_kurs_val = float(yearly_kurs.min())

    findings.append(
        {
            "judul": "4. Pergeseran Rata-rata Tahunan Kurs USD/IDR Berhubungan dengan Biaya Lintas Sektor",
            "angka": f"Puncak {peak_year}: Rp {peak_kurs_val:,.0f} | Terendah {low_year}: Rp {low_kurs_val:,.0f}",
            "temuan": (
                f"Rata-rata tahunan kurs USD/IDR bergerak dari Rp {low_kurs_val:,.2f} pada tahun {low_year} "
                f"menuju Rp {peak_kurs_val:,.2f} pada tahun {peak_year}, yang berhubungan langsung dengan kenaikan "
                "rata-rata harga konversi Rupiah pada sektor Energi, Logam, maupun Pertanian."
            ),
            "rekomendasi": (
                "Evaluasi ulang kontrak pembelian jangka panjang setiap pergantian semester dengan memasukkan "
                "klausul penyesuaian kurs (currency adjustment clause) bila deviasi kurs melebihi 3%."
            ),
        }
    )

    return findings

def compute_bento_summary(df: pd.DataFrame) -> dict:
    """Menyiapkan data ringkas untuk kartu daftar komoditas dan proporsi sektor di Bento Grid."""
    if df.empty:
        return {"commodity_cards": [], "sector_breakdown": []}

    palette = [
        {"bg": "bg-[#DDF4DD]", "text": "text-[#1E6B3B]", "dot_class": "bg-[#22C55E]"},
        {"bg": "bg-[#DBEAFE]", "text": "text-[#1D4ED8]", "dot_class": "bg-[#3B82F6]"},
        {"bg": "bg-[#EDE9FE]", "text": "text-[#6D28D9]", "dot_class": "bg-[#8B5CF6]"},
        {"bg": "bg-[#FEF3C7]", "text": "text-[#B45309]", "dot_class": "bg-[#F59E0B]"},
    ]

    commodity_cards = []
    df_sorted = df.sort_values("tanggal")
    for idx, (kom, grp) in enumerate(df_sorted.groupby("komoditas")):
        last_row = grp.iloc[-1]
        style = palette[idx % len(palette)]
        commodity_cards.append(
            {
                "nama": kom,
                "kategori": last_row["kategori"],
                "harga_idr": f"{last_row['harga_idr']:,.2f}",
                "harga_usd": f"{last_row['harga_usd']:,.2f}",
                "return_pct": round(float(last_row["daily_return_komoditas_pct"]), 2),
                "bg": style["bg"],
                "text": style["text"],
            }
        )

    sector_counts = df.groupby("kategori")["harga_idr"].count()
    total_obs = int(sector_counts.sum()) or 1
    sector_breakdown = []
    for idx, (kat, cnt) in enumerate(sector_counts.items()):
        style = palette[idx % len(palette)]
        pct = round((int(cnt) / total_obs) * 100, 1)
        sector_breakdown.append(
            {
                "kategori": kat,
                "count": int(cnt),
                "pct": pct,
                "dot_class": style["dot_class"],
            }
        )


    return {
        "commodity_cards": commodity_cards,
        "sector_breakdown": sector_breakdown,
    }

