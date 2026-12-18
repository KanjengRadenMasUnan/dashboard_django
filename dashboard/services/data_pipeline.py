import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ["tanggal", "kategori", "komoditas", "kurs_usd_idr", "harga_usd"]

COMMODITY_META = {
    "Minyak Mentah WTI": {
        "ticker": "CL=F",
        "exchange": "NYMEX",
        "image": "img/komoditas-minyak.svg",
        "badge_bg": "bg-[#FFEDD5]",
        "badge_text": "text-[#9A3412]",
        "accent": "#D55E00",
    },
    "Emas": {
        "ticker": "GC=F",
        "exchange": "COMEX",
        "image": "img/komoditas-emas.svg",
        "badge_bg": "bg-[#FEF3C7]",
        "badge_text": "text-[#92400E]",
        "accent": "#E69F00",
    },
    "Tembaga": {
        "ticker": "HG=F",
        "exchange": "COMEX",
        "image": "img/komoditas-tembaga.svg",
        "badge_bg": "bg-[#E0F2FE]",
        "badge_text": "text-[#0369A1]",
        "accent": "#0072B2",
    },
    "Minyak Nabati (Soybean Oil)": {
        "ticker": "ZL=F",
        "exchange": "CBOT",
        "image": "img/komoditas-nabati.svg",
        "badge_bg": "bg-[#CCFBF1]",
        "badge_text": "text-[#0F766E]",
        "accent": "#009E73",
    },
}


def get_commodity_meta(nama: str) -> dict:
    return COMMODITY_META.get(
        nama,
        {
            "ticker": "IDX",
            "exchange": "GLOBAL",
            "image": "img/komoditas-emas.svg",
            "badge_bg": "bg-[#E0F2FE]",
            "badge_text": "text-[#0369A1]",
            "accent": "#0072B2",
        },
    )


def fmt_id(value: float, decimals: int = 2) -> str:
    """Format angka ke standar Indonesia: titik untuk ribuan, koma untuk desimal."""
    formatted = f"{float(value):,.{decimals}f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_id_signed(value: float, decimals: int = 2) -> str:
    """Format angka bertanda (+/-) ke standar Indonesia."""
    val = float(value)
    sign = "+" if val >= 0 else "-"
    return f"{sign}{fmt_id(abs(val), decimals)}"


def clean_raw_dataframe(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Pipeline pembersihan data mentah CSV menggunakan Pandas."""
    if df_raw is None or df_raw.empty:
        return pd.DataFrame(columns=REQUIRED_COLUMNS)

    df = df_raw.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Kolom wajib tidak ditemukan pada CSV: {', '.join(missing_cols)}")

    df = df[REQUIRED_COLUMNS].copy()
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    if getattr(df["tanggal"].dt, "tz", None) is not None:
        df["tanggal"] = df["tanggal"].dt.tz_localize(None)

    df["kategori"] = df["kategori"].astype(str).str.strip()
    df["komoditas"] = df["komoditas"].astype(str).str.strip()
    df["kurs_usd_idr"] = pd.to_numeric(df["kurs_usd_idr"], errors="coerce")
    df["harga_usd"] = pd.to_numeric(df["harga_usd"], errors="coerce")

    df = df.dropna(subset=REQUIRED_COLUMNS)
    df = df[(df["kurs_usd_idr"] > 0) & (df["harga_usd"] > 0)]
    df = df[(df["kategori"] != "") & (df["komoditas"] != "")]

    df = df.sort_values(["komoditas", "tanggal"]).drop_duplicates(
        subset=["tanggal", "komoditas"], keep="last"
    )
    return df.reset_index(drop=True)


def enrich_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Menghitung metrik turunan: Harga_IDR, Daily Return %, Tahun, dan Indeks Base=100."""
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()
    out["tanggal"] = pd.to_datetime(out["tanggal"])
    out["kurs_usd_idr"] = pd.to_numeric(out["kurs_usd_idr"], errors="coerce")
    out["harga_usd"] = pd.to_numeric(out["harga_usd"], errors="coerce")
    out = out.sort_values(["komoditas", "tanggal"]).reset_index(drop=True)

    out["harga_idr"] = out["harga_usd"] * out["kurs_usd_idr"]
    out["tahun"] = out["tanggal"].dt.year
    out["bulan"] = out["tanggal"].dt.month


    out["daily_return_kurs_pct"] = (
        out.groupby("komoditas")["kurs_usd_idr"].pct_change().fillna(0.0) * 100.0
    )
    out["daily_return_komoditas_pct"] = (
        out.groupby("komoditas")["harga_idr"].pct_change().fillna(0.0) * 100.0
    )

    first_harga = out.groupby("komoditas")["harga_idr"].transform("first")
    out["norm_index"] = np.where(
        first_harga > 0, (out["harga_idr"] / first_harga) * 100.0, 100.0
    )
    return out


def compute_kpis(df: pd.DataFrame) -> dict:
    """Menghitung indikator utama (KPI) beserta format angka standar Indonesia."""
    if df is None or df.empty:
        return {
            "avg_kurs": 0.0,
            "avg_kurs_fmt": "0,00",
            "latest_kurs_fmt": "0,00",
            "kurs_change_pct": 0.0,
            "kurs_change_pct_fmt": "+0,00",
            "avg_harga_idr": 0.0,
            "avg_harga_idr_fmt": "0",
            "latest_harga_idr_fmt": "0",
            "latest_harga_usd_fmt": "0,00",
            "harga_change_pct": 0.0,
            "harga_change_pct_fmt": "+0,00",
            "max_volatility_pct": 0.0,
            "max_volatility_pct_fmt": "0,00",
            "max_volatility_label": "-",
            "corr_pearson": 0.0,
            "corr_pearson_fmt": "+0,00",
            "total_rows": 0,
            "total_rows_fmt": "0",
        }

    df_sorted = df.sort_values(["tanggal", "komoditas"]).reset_index(drop=True)

    kurs_ts = (
        df_sorted.groupby("tanggal", as_index=False)["kurs_usd_idr"]
        .mean()
        .sort_values("tanggal")
    )
    avg_kurs = float(kurs_ts["kurs_usd_idr"].mean())
    first_kurs = float(kurs_ts["kurs_usd_idr"].iloc[0])
    last_kurs = float(kurs_ts["kurs_usd_idr"].iloc[-1])
    kurs_change_pct = ((last_kurs - first_kurs) / first_kurs) * 100.0 if first_kurs > 0 else 0.0

    if df_sorted["komoditas"].nunique() > 1:
        grouped_kom = df_sorted.groupby("komoditas")
        avg_harga_idr = float(grouped_kom["harga_idr"].mean().mean())

        first_rows = grouped_kom.head(1).set_index("komoditas")
        last_rows = grouped_kom.tail(1).set_index("komoditas")
        last_idr = float(last_rows["harga_idr"].mean())
        last_usd = float(last_rows["harga_usd"].mean())

        first_idr_per_kom = first_rows["harga_idr"]
        last_idr_per_kom = last_rows["harga_idr"]
        valid_mask = first_idr_per_kom > 0
        if valid_mask.any():
            kom_returns = (
                (last_idr_per_kom.loc[valid_mask] - first_idr_per_kom.loc[valid_mask])
                / first_idr_per_kom.loc[valid_mask]
            ) * 100.0
            harga_change_pct = float(kom_returns.mean())
        else:
            harga_change_pct = 0.0

        first_harga_aligned = grouped_kom["harga_idr"].transform("first")
        norm_values = np.where(
            first_harga_aligned > 0,
            (df_sorted["harga_idr"] / first_harga_aligned) * 100.0,
            100.0,
        )
        composite_ts = (
            pd.DataFrame(
                {
                    "tanggal": df_sorted["tanggal"],
                    "kurs_usd_idr": df_sorted["kurs_usd_idr"],
                    "norm_index": norm_values,
                }
            )
            .groupby("tanggal", as_index=False)
            .mean()
            .sort_values("tanggal")
        )
        corr_val = float(composite_ts["kurs_usd_idr"].corr(composite_ts["norm_index"]))
    else:
        avg_harga_idr = float(df_sorted["harga_idr"].mean())
        first_row = df_sorted.iloc[0]
        last_row = df_sorted.iloc[-1]

        first_idr = float(first_row["harga_idr"])
        last_idr = float(last_row["harga_idr"])
        last_usd = float(last_row["harga_usd"])
        harga_change_pct = ((last_idr - first_idr) / first_idr) * 100.0 if first_idr > 0 else 0.0

        corr_val = float(df_sorted["kurs_usd_idr"].corr(df_sorted["harga_idr"]))

    abs_ret = df_sorted["daily_return_komoditas_pct"].abs().fillna(0.0)
    max_idx = abs_ret.idxmax()
    max_row = df_sorted.loc[max_idx]
    max_vol = float(abs_ret.max())

    if pd.isna(corr_val):
        corr_val = 0.0

    return {
        "avg_kurs": round(avg_kurs, 2),
        "avg_kurs_fmt": fmt_id(avg_kurs, 2),
        "latest_kurs_fmt": fmt_id(last_kurs, 2),
        "kurs_change_pct": round(kurs_change_pct, 2),
        "kurs_change_pct_fmt": fmt_id_signed(kurs_change_pct, 2),
        "avg_harga_idr": round(avg_harga_idr, 2),
        "avg_harga_idr_fmt": fmt_id(avg_harga_idr, 0),
        "latest_harga_idr_fmt": fmt_id(last_idr, 0),
        "latest_harga_usd_fmt": fmt_id(last_usd, 2),
        "harga_change_pct": round(harga_change_pct, 2),
        "harga_change_pct_fmt": fmt_id_signed(harga_change_pct, 2),
        "max_volatility_pct": round(max_vol, 2),
        "max_volatility_pct_fmt": fmt_id(max_vol, 2),
        "max_volatility_label": f"{max_row['komoditas']} ({max_row['tanggal'].strftime('%d %b %Y')})",
        "corr_pearson": round(corr_val, 2),
        "corr_pearson_fmt": fmt_id_signed(corr_val, 2),
        "total_rows": int(len(df_sorted)),
        "total_rows_fmt": fmt_id(len(df_sorted), 0),
    }


def compute_bento_summary(df_all: pd.DataFrame, df_active: pd.DataFrame) -> dict:
    """Menyusun kartu gambar 4 komoditas & bilah alokasi lintas sektor dari seluruh periode aktif."""
    source_cards_df = df_all if (df_all is not None and not df_all.empty) else df_active
    if source_cards_df is None or source_cards_df.empty:
        return {
            "commodity_cards": [],
            "sector_breakdown": [],
            "allocation_ticks": [],
            "window_total_rows_fmt": "0",
        }

    preferred_order = [
        "Minyak Mentah WTI",
        "Emas",
        "Tembaga",
        "Minyak Nabati (Soybean Oil)",
    ]

    grouped = {kom: grp.sort_values("tanggal") for kom, grp in source_cards_df.groupby("komoditas")}
    ordered_names = [k for k in preferred_order if k in grouped] + [
        k for k in sorted(grouped.keys()) if k not in preferred_order
    ]

    commodity_cards = []
    for kom in ordered_names:
        grp = grouped[kom]
        last_row = grp.iloc[-1]
        first_row = grp.iloc[0]
        meta = get_commodity_meta(kom)
        period_ret = (
            ((float(last_row["harga_idr"]) - float(first_row["harga_idr"])) / float(first_row["harga_idr"])) * 100.0
            if float(first_row["harga_idr"]) > 0
            else 0.0
        )
        commodity_cards.append(
            {
                "nama": kom,
                "ticker": meta["ticker"],
                "exchange": meta["exchange"],
                "image": meta["image"],
                "kategori": last_row["kategori"],
                "harga_idr": fmt_id(last_row["harga_idr"], 0),
                "harga_usd": fmt_id(last_row["harga_usd"], 2),
                "return_pct": round(period_ret, 2),
                "return_pct_fmt": fmt_id_signed(period_ret, 2),
                "badge_bg": meta["badge_bg"],
                "badge_text": meta["badge_text"],
            }
        )

    sector_source = source_cards_df
    sector_palette = [
        {"dot_class": "bg-[#0072B2]", "bar_color": "#0072B2"},
        {"dot_class": "bg-[#D55E00]", "bar_color": "#D55E00"},
        {"dot_class": "bg-[#009E73]", "bar_color": "#009E73"},
        {"dot_class": "bg-[#CC79A7]", "bar_color": "#CC79A7"},
    ]
    sector_counts = sector_source.groupby("kategori")["harga_idr"].agg(["count", "mean"])
    total_obs = int(sector_counts["count"].sum()) or 1

    sector_breakdown = []
    allocation_ticks = []
    total_ticks = 30

    for idx, (kat, row) in enumerate(sector_counts.iterrows()):
        style = sector_palette[idx % len(sector_palette)]
        cnt = int(row["count"])
        pct_num = round((cnt / total_obs) * 100, 1)
        tick_count = max(1, round((cnt / total_obs) * total_ticks))
        allocation_ticks.extend([style["bar_color"]] * tick_count)
        sector_breakdown.append(
            {
                "kategori": kat,
                "count": fmt_id(cnt, 0),
                "avg_idr": fmt_id(float(row["mean"]), 0),
                "pct": fmt_id(pct_num, 0),
                "pct_num": pct_num,
                "dot_class": style["dot_class"],
                "bar_color": style["bar_color"],
            }
        )

    allocation_ticks = allocation_ticks[:total_ticks]
    while len(allocation_ticks) < total_ticks and allocation_ticks:
        allocation_ticks.append(allocation_ticks[-1])

    return {
        "commodity_cards": commodity_cards,
        "sector_breakdown": sector_breakdown,
        "allocation_ticks": allocation_ticks,
        "window_total_rows_fmt": fmt_id(total_obs, 0),
    }


def _padded_range(series: pd.Series, pad_ratio: float = 0.12) -> list:
    vmin = float(series.min())
    vmax = float(series.max())
    if vmin == vmax:
        delta = abs(vmin) * 0.05 or 1.0
        return [round(vmin - delta, 2), round(vmax + delta, 2)]
    pad = (vmax - vmin) * pad_ratio
    return [round(vmin - pad, 2), round(vmax + pad, 2)]


def build_charts_payload(df: pd.DataFrame, filters_komoditas: str = "Semua", df_ref: pd.DataFrame | None = None) -> dict:
    """Menyusun payload JSON untuk seluruh grafik Plotly dengan agregasi kerapatan otomatis."""
    if df is None or df.empty:
        return {}

    span_days = int((df["tanggal"].max() - df["tanggal"].min()).days)
    is_single_commodity = filters_komoditas != "Semua" and len(df["komoditas"].unique()) == 1

    if is_single_commodity:
        ts = (
            df[["tanggal", "kurs_usd_idr", "harga_idr", "daily_return_komoditas_pct"]]
            .sort_values("tanggal")
            .set_index("tanggal")
        )
        if span_days > 365:
            ts = ts.resample("W-FRI").agg(
                kurs_usd_idr=("kurs_usd_idr", "last"),
                harga_idr=("harga_idr", "last"),
                daily_return_komoditas_pct=("daily_return_komoditas_pct", lambda s: float(s.abs().max())),
            ).dropna()
        else:
            ts["daily_return_komoditas_pct"] = ts["daily_return_komoditas_pct"].abs()
        ts = ts.reset_index()
        sec_values = ts["harga_idr"].round(2).tolist()
        sec_title = f"Harga {filters_komoditas} (IDR)"
    else:
        ts = (
            df.groupby("tanggal", as_index=False)
            .agg(
                kurs_usd_idr=("kurs_usd_idr", "mean"),
                norm_index=("norm_index", "mean"),
                daily_return_komoditas_pct=("daily_return_komoditas_pct", lambda s: float(s.abs().mean())),
            )
            .sort_values("tanggal")
            .set_index("tanggal")
        )
        if span_days > 365:
            ts = ts.resample("W-FRI").agg(
                kurs_usd_idr=("kurs_usd_idr", "mean"),
                norm_index=("norm_index", "mean"),
                daily_return_komoditas_pct=("daily_return_komoditas_pct", "max"),
            ).dropna()
        ts = ts.reset_index()
        sec_values = ts["norm_index"].round(2).tolist()
        sec_title = "Indeks Gabungan (Base=100)"

    vol_bars = ts["daily_return_komoditas_pct"].round(2).tolist()
    vol_max = max(vol_bars) if vol_bars else 1.0

    sec_series = pd.Series(sec_values)
    sec_decimals = 0 if is_single_commodity else 1

    max_sec_idx = int(sec_series.idxmax())
    peak_sec_date = ts["tanggal"].dt.strftime("%Y-%m-%d").iloc[max_sec_idx]
    peak_sec_val = round(float(sec_series.iloc[max_sec_idx]), 2)
    peak_sec_fmt = (
        f"Rp {fmt_id(peak_sec_val, 0)}" if is_single_commodity else f"Indeks {fmt_id(peak_sec_val, 1)}"
    )

    max_kurs_idx = int(ts["kurs_usd_idr"].idxmax())
    peak_kurs_date = ts["tanggal"].dt.strftime("%Y-%m-%d").iloc[max_kurs_idx]
    peak_kurs_val = round(float(ts["kurs_usd_idr"].iloc[max_kurs_idx]), 2)
    peak_kurs_fmt = f"Rp {fmt_id(peak_kurs_val, 0)}"

    last_kurs_val = round(float(ts["kurs_usd_idr"].iloc[-1]), 2)
    last_sec_val = round(float(sec_values[-1]), 2)

    dual_axis = {
        "dates": ts["tanggal"].dt.strftime("%Y-%m-%d").tolist(),
        "kurs": ts["kurs_usd_idr"].round(2).tolist(),
        "secondary": sec_values,
        "secondary_title": sec_title,
        "is_single_commodity": is_single_commodity,
        "volatility": vol_bars,
        "volatility_range": [0, round(vol_max * 4.4, 2) if vol_max > 0 else 10],
        "kurs_range": _padded_range(ts["kurs_usd_idr"], pad_ratio=0.14),
        "secondary_range": _padded_range(sec_series, pad_ratio=0.14),
        "last_date": ts["tanggal"].dt.strftime("%Y-%m-%d").iloc[-1],
        "last_kurs": last_kurs_val,
        "last_kurs_fmt": fmt_id(last_kurs_val, 0),
        "last_secondary": last_sec_val,
        "last_secondary_fmt": fmt_id(last_sec_val, sec_decimals),
        "peak_sec_idx": max_sec_idx,
        "peak_sec_date": peak_sec_date,
        "peak_sec_val": peak_sec_val,
        "peak_sec_fmt": peak_sec_fmt,
        "peak_kurs_idx": max_kurs_idx,
        "peak_kurs_date": peak_kurs_date,
        "peak_kurs_val": peak_kurs_val,
        "peak_kurs_fmt": peak_kurs_fmt,
    }

    selected_years = sorted(df["tahun"].astype(int).unique().tolist())
    yoy_source = df_ref if (df_ref is not None and not df_ref.empty) else df
    active_komoditas = set(df["komoditas"].unique().tolist())

    bar_series = []
    kurs_yearly = (
        yoy_source[["tanggal", "tahun", "kurs_usd_idr"]]
        .drop_duplicates(subset=["tanggal"])
        .groupby("tahun")["kurs_usd_idr"]
        .mean()
        .sort_index()
    )
    kurs_yoy = kurs_yearly.pct_change() * 100.0
    kurs_yoy = kurs_yoy[kurs_yoy.index.isin(selected_years)].dropna()
    if not kurs_yoy.empty:
        bar_series.append(
            {
                "name": "Kurs USD/IDR",
                "years": [str(int(y)) for y in kurs_yoy.index.tolist()],
                "values": kurs_yoy.round(2).tolist(),
            }
        )

    for kom, grp in yoy_source.groupby("komoditas"):
        if kom not in active_komoditas:
            continue
        yr_mean = grp.groupby("tahun")["harga_idr"].mean().sort_index()
        yr_yoy = yr_mean.pct_change() * 100.0
        yr_yoy = yr_yoy[yr_yoy.index.isin(selected_years)].dropna()
        if not yr_yoy.empty:
            bar_series.append(
                {
                    "name": kom,
                    "years": [str(int(y)) for y in yr_yoy.index.tolist()],
                    "values": yr_yoy.round(2).tolist(),
                }
            )


    for kom, grp in df.groupby("komoditas"):
        yr_mean = grp.groupby("tahun")["harga_idr"].mean().sort_index()
        yr_yoy = yr_mean.pct_change() * 100.0
        if len(yr_yoy) > 1:
            yr_yoy = yr_yoy.iloc[1:]
        else:
            yr_yoy = yr_yoy.fillna(0.0)
        bar_series.append(
            {
                "name": kom,
                "years": [str(y) for y in yr_yoy.index.tolist()],
                "values": yr_yoy.round(2).tolist(),
            }
        )

    if span_days > 365:
        resample_rule = "ME"
        granularity_label = "Bulanan"
    elif span_days > 90:
        resample_rule = "W-FRI"
        granularity_label = "Mingguan"
    else:
        resample_rule = None
        granularity_label = "Harian"

    norm_series = []
    kurs_df = (
        df[["tanggal", "kurs_usd_idr"]]
        .drop_duplicates(subset=["tanggal"])
        .sort_values("tanggal")
        .set_index("tanggal")
    )
    if resample_rule:
        kurs_df = kurs_df.resample(resample_rule).last().dropna()
    kurs_df = kurs_df.reset_index()

    if not kurs_df.empty and kurs_df["kurs_usd_idr"].iloc[0] > 0:
        base_k = float(kurs_df["kurs_usd_idr"].iloc[0])
        kurs_vals = (kurs_df["kurs_usd_idr"] / base_k * 100.0).round(2).tolist()
        norm_series.append(
            {
                "name": "Kurs USD/IDR",
                "dates": kurs_df["tanggal"].dt.strftime("%Y-%m-%d").tolist(),
                "values": kurs_vals,
                "last_date": kurs_df["tanggal"].dt.strftime("%Y-%m-%d").iloc[-1],
                "last_val": kurs_vals[-1],
                "is_kurs": True,
            }
        )

    for kom, grp in df.groupby("komoditas"):
        g = grp[["tanggal", "harga_idr"]].sort_values("tanggal").set_index("tanggal")
        if resample_rule:
            g = g.resample(resample_rule).last().dropna()
        g = g.reset_index()
        if not g.empty and g["harga_idr"].iloc[0] > 0:
            base_c = float(g["harga_idr"].iloc[0])
            kom_vals = (g["harga_idr"] / base_c * 100.0).round(2).tolist()
            norm_series.append(
                {
                    "name": f"{kom} (IDR)",
                    "dates": g["tanggal"].dt.strftime("%Y-%m-%d").tolist(),
                    "values": kom_vals,
                    "last_date": g["tanggal"].dt.strftime("%Y-%m-%d").iloc[-1],
                    "last_val": kom_vals[-1],
                    "is_kurs": False,
                }
            )

    dist_series = []
    for kom, grp in df.groupby("komoditas"):
        dist_series.append(
            {
                "name": kom,
                "returns": grp["daily_return_komoditas_pct"].round(3).tolist(),
            }
        )

    scatter_series = []
    for kom, grp in df.groupby("komoditas"):
        g = grp.sort_values("tanggal")
        if len(g) > 450:
            step = max(1, len(g) // 450)
            g = g.iloc[::step]
        scatter_series.append(
            {
                "name": kom,
                "x": g["kurs_usd_idr"].round(2).tolist(),
                "y": g["harga_idr"].round(2).tolist(),
            }
        )

    return {
        "dual_axis": dual_axis,
        "bar_series": bar_series,
        "norm_series": norm_series,
        "norm_granularity": granularity_label,
        "dist_series": dist_series,
        "scatter_series": scatter_series,
    }


def compute_eda(df: pd.DataFrame) -> dict:
    """Statistik deskriptif, deteksi outlier IQR, dan matriks korelasi Pearson."""
    if df is None or df.empty:
        return {"desc_rows": [], "outlier_summary": [], "extreme_events": [], "corr_matrix": {}}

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
                "count": fmt_id(row["count"], 0),
                "mean": fmt_id(0.0 if pd.isna(row["mean"]) else row["mean"], 2),
                "std": fmt_id(0.0 if pd.isna(row["std"]) else row["std"], 2),
                "min": fmt_id(0.0 if pd.isna(row["min"]) else row["min"], 2),
                "q25": fmt_id(0.0 if pd.isna(row["25%"]) else row["25%"], 2),
                "median": fmt_id(0.0 if pd.isna(row["50%"]) else row["50%"], 2),
                "q75": fmt_id(0.0 if pd.isna(row["75%"]) else row["75%"], 2),
                "max": fmt_id(0.0 if pd.isna(row["max"]) else row["max"], 2),
            }
        )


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
                "q1": fmt_id(q1, 2),
                "q3": fmt_id(q3, 2),
                "iqr": fmt_id(iqr, 2),
                "lower_bound": fmt_id(lower, 2),
                "upper_bound": fmt_id_signed(upper, 2),
                "outlier_count": fmt_id(mask.sum(), 0),
            }
        )

    df_outliers = pd.concat(outlier_frames, ignore_index=True) if outlier_frames else pd.DataFrame()
    extreme_events = []
    if not df_outliers.empty:
        df_outliers["abs_ret"] = df_outliers["daily_return_komoditas_pct"].abs()
        top_out = df_outliers.sort_values("abs_ret", ascending=False).head(15)
        for _, r in top_out.iterrows():
            ret_val = float(r["daily_return_komoditas_pct"])
            extreme_events.append(
                {
                    "tanggal": r["tanggal"].strftime("%d %b %Y"),
                    "komoditas": r["komoditas"],
                    "kategori": r["kategori"],
                    "kurs": fmt_id(r["kurs_usd_idr"], 2),
                    "harga_usd": fmt_id(r["harga_usd"], 2),
                    "daily_return": round(ret_val, 2),
                    "daily_return_fmt": fmt_id_signed(ret_val, 2),
                }
            )

    corr_cols = list(target_cols.keys())
    corr_labels = list(target_cols.values())
    corr_df = df[corr_cols].corr().round(3)
    corr_z = [
        [None if pd.isna(val) else float(val) for val in row]
        for row in corr_df.values.tolist()
    ]
    corr_matrix = {
        "labels": corr_labels,
        "z": corr_z,
    }


    return {
        "desc_rows": desc_rows,
        "outlier_summary": outlier_summary,
        "extreme_events": extreme_events,
        "corr_matrix": corr_matrix,
    }


def compute_insights(df: pd.DataFrame) -> list:
    if df is None or df.empty:
        return []

    findings = []

    corr_usd = float(df["kurs_usd_idr"].corr(df["harga_usd"]))
    corr_idr = float(df["kurs_usd_idr"].corr(df["harga_idr"]))
    if pd.isna(corr_usd):
        corr_usd = 0.0
    if pd.isna(corr_idr):
        corr_idr = 0.0
    arah_usd = "negatif" if corr_usd < 0 else "positif"
    findings.append(
        {
            "judul": "1. Hubungan Nilai Tukar USD/IDR dengan Harga Global (USD) dan Konversi Rupiah (IDR)",
            "angka": f"r (USD) = {fmt_id_signed(corr_usd, 3)} | r (IDR) = {fmt_id_signed(corr_idr, 3)}",
            "temuan": (
                f"Pergerakan kurs USD/IDR berhubungan {arah_usd} dengan harga komoditas global dalam Dolar AS "
                f"(koefisien korelasi Pearson r = {fmt_id_signed(corr_usd, 3)}), sementara pada harga konversi domestik (IDR) "
                f"variabel kurs berhubungan dengan nilai r = {fmt_id_signed(corr_idr, 3)}."
            ),
            "rekomendasi": (
                "Pelaku usaha impor bahan baku perlu melakukan lindung nilai (hedging) valas ketika kurs USD/IDR "
                "mendekati batas atas kuartil, karena pelemahan Rupiah tetap menahan harga domestik di level tinggi "
                "meskipun harga komoditas global terkoreksi."
            ),
        }
    )

    perf_list = []
    for kom, grp in df.groupby("komoditas"):
        grp_s = grp.sort_values("tanggal")
        pct_usd = ((grp_s["harga_usd"].iloc[-1] - grp_s["harga_usd"].iloc[0]) / grp_s["harga_usd"].iloc[0]) * 100.0
        pct_idr = ((grp_s["harga_idr"].iloc[-1] - grp_s["harga_idr"].iloc[0]) / grp_s["harga_idr"].iloc[0]) * 100.0
        perf_list.append((kom, pct_usd, pct_idr))

    perf_list.sort(key=lambda x: x[2], reverse=True)
    top_kom, top_usd, top_idr = perf_list[0]
    selisih_konversi = top_idr - top_usd

    findings.append(
        {
            "judul": f"2. Efek Konversi Rupiah Paling Tinggi Terlihat pada Komoditas {top_kom}",
            "angka": f"IDR: {fmt_id_signed(top_idr, 2)}% | USD: {fmt_id_signed(top_usd, 2)}%",
            "temuan": (
                f"Sepanjang periode analisis, kenaikan harga {top_kom} dalam satuan Rupiah ({fmt_id_signed(top_idr, 2)}%) "
                f"berhubungan erat dengan akumulasi pelemahan kurs USD/IDR, menciptakan selisih nilai "
                f"konversi sebesar {fmt_id_signed(selisih_konversi, 2)} poin persentase dibandingkan harga globalnya ({fmt_id_signed(top_usd, 2)}%)."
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
            f"Fluktuasi return harian paling ekstrem berhubungan dengan karakteristik pasar {most_vol_kom} "
            f"(standar deviasi harian {fmt_id(most_vol_std, 2)}%), lebih tinggi dibandingkan {least_vol_kom} "
            f"yang tercatat lebih stabil ({fmt_id(least_vol_std, 2)}% per hari)."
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
        if peak_year != low_year:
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
                f"Rata-rata tahunan kurs USD/IDR tercatat stabil di angka Rp {fmt_id(peak_kurs_val, 2)} "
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
