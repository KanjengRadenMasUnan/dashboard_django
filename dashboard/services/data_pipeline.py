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
    val = float(value)
    if not np.isfinite(val) or round(val, decimals) == 0:
        val = 0.0
    formatted = f"{val:,.{decimals}f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_id_signed(value: float, decimals: int = 2) -> str:
    val = float(value)
    if not np.isfinite(val) or round(val, decimals) == 0:
        return fmt_id(0.0, decimals)
    sign = "+" if val > 0 else "-"
    return f"{sign}{fmt_id(abs(val), decimals)}"


def clean_raw_dataframe(df_raw: pd.DataFrame) -> pd.DataFrame:
    if df_raw is None or df_raw.empty:
        return pd.DataFrame(columns=REQUIRED_COLUMNS)

    df = df_raw.copy()
    df.columns = [
        str(c).replace("\ufeff", "").strip().lower().replace(" ", "_")
        for c in df.columns
    ]

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Kolom wajib tidak ditemukan pada CSV: {', '.join(missing_cols)}")

    df = df[REQUIRED_COLUMNS].copy()
    parsed_tanggal = pd.to_datetime(df["tanggal"], errors="coerce")
    if isinstance(parsed_tanggal.dtype, pd.DatetimeTZDtype):
        df["tanggal"] = (
            parsed_tanggal.dt.tz_convert("Asia/Jakarta")
            .dt.tz_localize(None)
            .dt.normalize()
        )
    elif pd.api.types.is_datetime64_any_dtype(parsed_tanggal):
        df["tanggal"] = parsed_tanggal.dt.normalize()
    else:
        parsed_utc = pd.to_datetime(df["tanggal"], errors="coerce", utc=True)
        df["tanggal"] = (
            parsed_utc.dt.tz_convert("Asia/Jakarta")
            .dt.tz_localize(None)
            .dt.normalize()
        )

    df["kurs_usd_idr"] = pd.to_numeric(df["kurs_usd_idr"], errors="coerce")
    df["harga_usd"] = pd.to_numeric(df["harga_usd"], errors="coerce")

    df = df.dropna(subset=REQUIRED_COLUMNS).copy()
    df["kategori"] = df["kategori"].astype(str).str.strip()
    df["komoditas"] = df["komoditas"].astype(str).str.strip()

    df = df[
        np.isfinite(df["kurs_usd_idr"])
        & np.isfinite(df["harga_usd"])
        & (df["kurs_usd_idr"] > 0)
        & (df["harga_usd"] > 0)
    ]
    df = df[(df["kategori"] != "") & (df["komoditas"] != "")]

    df = df.sort_values(["komoditas", "tanggal"]).drop_duplicates(
        subset=["tanggal", "komoditas"], keep="last"
    )
    return df.reset_index(drop=True)


def reanchor_norm_index(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame() if df is None else df.copy()

    out = df.sort_values(["komoditas", "tanggal"]).reset_index(drop=True).copy()
    first_harga = out.groupby("komoditas")["harga_idr"].transform("first")
    first_usd = out.groupby("komoditas")["harga_usd"].transform("first")
    out["norm_index"] = np.where(
        first_harga > 0, (out["harga_idr"] / first_harga) * 100.0, 100.0
    )
    out["norm_index_usd"] = np.where(
        first_usd > 0, (out["harga_usd"] / first_usd) * 100.0, 100.0
    )
    return out


def enrich_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.drop(columns=["daily_return_kurs_pct"], errors="ignore").copy()
    out["tanggal"] = pd.to_datetime(out["tanggal"]).dt.normalize()
    out["kurs_usd_idr"] = pd.to_numeric(out["kurs_usd_idr"], errors="coerce")
    out["harga_usd"] = pd.to_numeric(out["harga_usd"], errors="coerce")
    out = out.sort_values(["komoditas", "tanggal"]).reset_index(drop=True)

    out["harga_idr"] = out["harga_usd"] * out["kurs_usd_idr"]
    out["tahun"] = out["tanggal"].dt.year.astype(int)
    out["bulan"] = out["tanggal"].dt.month.astype(int)

    kurs_daily = (
        out[["tanggal", "kurs_usd_idr"]]
        .dropna(subset=["kurs_usd_idr"])
        .groupby("tanggal", as_index=False)["kurs_usd_idr"]
        .mean()
        .sort_values("tanggal")
    )
    kurs_daily["daily_return_kurs_pct"] = kurs_daily["kurs_usd_idr"].pct_change() * 100.0
    out = out.merge(
        kurs_daily[["tanggal", "daily_return_kurs_pct"]],
        on="tanggal",
        how="left",
    )
    out = out.sort_values(["komoditas", "tanggal"]).reset_index(drop=True)

    out["daily_return_usd_pct"] = (
        out.groupby("komoditas")["harga_usd"].pct_change() * 100.0
    )
    out["daily_return_komoditas_pct"] = (
        out.groupby("komoditas")["harga_idr"].pct_change() * 100.0
    )

    return reanchor_norm_index(out)


def _allocate_int_percentages(values: list[float], target_sum: int = 100) -> list[int]:
    total = float(sum(values))
    if not values or total <= 0:
        return [0 for _ in values]
    exact = [(float(v) / total) * target_sum for v in values]
    floors = [int(np.floor(x)) for x in exact]
    remainder = target_sum - sum(floors)
    order = sorted(
        range(len(values)),
        key=lambda i: (exact[i] - floors[i], exact[i]),
        reverse=True,
    )
    for idx in order[:remainder]:
        floors[idx] += 1
    return floors


def _safe_pearson(s1: pd.Series, s2: pd.Series) -> float:
    aligned = (
        pd.concat([s1.rename("a"), s2.rename("b")], axis=1)
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
    )
    if len(aligned) < 2:
        return 0.0
    if aligned["a"].nunique() < 2 or aligned["b"].nunique() < 2:
        return 0.0
    val = float(aligned["a"].corr(aligned["b"]))
    return 0.0 if pd.isna(val) or not np.isfinite(val) else val


def _compute_correlation_summary(df: pd.DataFrame) -> dict:
    if df is None or df.empty:
        return {
            "is_multi": False,
            "r_level_usd": 0.0,
            "r_level_idr": 0.0,
            "r_return_usd": 0.0,
            "r_return_idr": 0.0,
        }

    work = df.sort_values(["komoditas", "tanggal"]).reset_index(drop=True)
    if "daily_return_usd_pct" not in work.columns or "daily_return_kurs_pct" not in work.columns:
        work = enrich_dataframe(work)
    else:
        work = reanchor_norm_index(work)

    if work["komoditas"].nunique() > 1:
        composite_ts = (
            work.groupby("tanggal", as_index=False)
            .agg(
                kurs_usd_idr=("kurs_usd_idr", "mean"),
                norm_usd=("norm_index_usd", "mean"),
                norm_idr=("norm_index", "mean"),
                daily_return_kurs_pct=("daily_return_kurs_pct", "mean"),
                daily_return_usd_pct=("daily_return_usd_pct", "mean"),
                daily_return_komoditas_pct=("daily_return_komoditas_pct", "mean"),
            )
            .sort_values("tanggal")
        )
        return {
            "is_multi": True,
            "r_level_usd": _safe_pearson(composite_ts["kurs_usd_idr"], composite_ts["norm_usd"]),
            "r_level_idr": _safe_pearson(composite_ts["kurs_usd_idr"], composite_ts["norm_idr"]),
            "r_return_usd": _safe_pearson(
                composite_ts["daily_return_kurs_pct"],
                composite_ts["daily_return_usd_pct"],
            ),
            "r_return_idr": _safe_pearson(
                composite_ts["daily_return_kurs_pct"],
                composite_ts["daily_return_komoditas_pct"],
            ),
        }

    return {
        "is_multi": False,
        "r_level_usd": _safe_pearson(work["kurs_usd_idr"], work["harga_usd"]),
        "r_level_idr": _safe_pearson(work["kurs_usd_idr"], work["harga_idr"]),
        "r_return_usd": _safe_pearson(
            work["daily_return_kurs_pct"],
            work["daily_return_usd_pct"],
        ),
        "r_return_idr": _safe_pearson(
            work["daily_return_kurs_pct"],
            work["daily_return_komoditas_pct"],
        ),
    }


def compute_kpis(df: pd.DataFrame) -> dict:
    if df is None or df.empty:
        return {
            "is_multi_commodity": False,
            "avg_kurs": 0.0,
            "avg_kurs_fmt": "0,00",
            "latest_kurs_fmt": "0,00",
            "kurs_change_pct": 0.0,
            "kurs_change_pct_fmt": "0,00",
            "avg_harga_idr": 0.0,
            "avg_harga_idr_fmt": "0",
            "latest_harga_idr_fmt": "0",
            "latest_harga_usd_fmt": "0,00",
            "avg_norm_index": 100.0,
            "avg_norm_index_fmt": "100,0",
            "latest_norm_index_fmt": "100,0",
            "harga_change_pct": 0.0,
            "harga_change_pct_fmt": "0,00",
            "max_volatility_pct": 0.0,
            "max_volatility_pct_fmt": "0,00",
            "max_volatility_label": "-",
            "corr_pearson": 0.0,
            "corr_pearson_fmt": "0,00",
            "corr_return_pearson": 0.0,
            "corr_return_pearson_fmt": "0,00",
            "corr_level_usd": 0.0,
            "corr_level_usd_fmt": "0,00",
            "total_rows": 0,
            "total_rows_fmt": "0",
        }

    df_sorted = reanchor_norm_index(df)
    df_sorted = df_sorted.sort_values(["tanggal", "komoditas"]).reset_index(drop=True)

    kurs_ts = (
        df_sorted.groupby("tanggal", as_index=False)["kurs_usd_idr"]
        .mean()
        .sort_values("tanggal")
    )
    avg_kurs = float(kurs_ts["kurs_usd_idr"].mean())
    first_kurs = float(kurs_ts["kurs_usd_idr"].iloc[0])
    last_kurs = float(kurs_ts["kurs_usd_idr"].iloc[-1])
    kurs_change_pct = ((last_kurs - first_kurs) / first_kurs) * 100.0 if first_kurs > 0 else 0.0

    is_multi = df_sorted["komoditas"].nunique() > 1
    composite_norm = (
        df_sorted.groupby("tanggal")["norm_index"]
        .mean()
        .sort_index()
    )
    avg_norm_index = float(composite_norm.mean())
    latest_norm_index = float(composite_norm.iloc[-1])

    if is_multi:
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
    else:
        avg_harga_idr = float(df_sorted["harga_idr"].mean())
        first_row = df_sorted.iloc[0]
        last_row = df_sorted.iloc[-1]

        first_idr = float(first_row["harga_idr"])
        last_idr = float(last_row["harga_idr"])
        last_usd = float(last_row["harga_usd"])
        harga_change_pct = ((last_idr - first_idr) / first_idr) * 100.0 if first_idr > 0 else 0.0

    corr_summary = _compute_correlation_summary(df_sorted)
    corr_val = corr_summary["r_level_idr"]
    corr_ret_val = corr_summary["r_return_idr"]
    corr_usd_val = corr_summary["r_level_usd"]

    abs_ret = df_sorted["daily_return_komoditas_pct"].abs()
    if abs_ret.notna().any():
        max_idx = abs_ret.idxmax()
        max_row = df_sorted.loc[max_idx]
        max_vol = float(abs_ret.loc[max_idx])
        max_vol_label = f"{max_row['komoditas']} ({max_row['tanggal'].strftime('%d %b %Y')})"
    else:
        max_vol = 0.0
        max_vol_label = "-"

    return {
        "is_multi_commodity": is_multi,
        "avg_kurs": round(avg_kurs, 2),
        "avg_kurs_fmt": fmt_id(avg_kurs, 2),
        "latest_kurs_fmt": fmt_id(last_kurs, 2),
        "kurs_change_pct": round(kurs_change_pct, 2),
        "kurs_change_pct_fmt": fmt_id_signed(kurs_change_pct, 2),
        "avg_harga_idr": round(avg_harga_idr, 2),
        "avg_harga_idr_fmt": fmt_id(avg_harga_idr, 0),
        "latest_harga_idr_fmt": fmt_id(last_idr, 0),
        "latest_harga_usd_fmt": fmt_id(last_usd, 2),
        "avg_norm_index": round(avg_norm_index, 1),
        "avg_norm_index_fmt": fmt_id(avg_norm_index, 1),
        "latest_norm_index_fmt": fmt_id(latest_norm_index, 1),
        "harga_change_pct": round(harga_change_pct, 2),
        "harga_change_pct_fmt": fmt_id_signed(harga_change_pct, 2),
        "max_volatility_pct": round(max_vol, 2),
        "max_volatility_pct_fmt": fmt_id(max_vol, 2),
        "max_volatility_label": max_vol_label,
        "corr_pearson": round(corr_val, 3),
        "corr_pearson_fmt": fmt_id_signed(corr_val, 3),
        "corr_return_pearson": round(corr_ret_val, 3),
        "corr_return_pearson_fmt": fmt_id_signed(corr_ret_val, 3),
        "corr_level_usd": round(corr_usd_val, 3),
        "corr_level_usd_fmt": fmt_id_signed(corr_usd_val, 3),
        "total_rows": int(len(df_sorted)),
        "total_rows_fmt": fmt_id(len(df_sorted), 0),
    }


def compute_bento_summary(df_all: pd.DataFrame, df_active: pd.DataFrame) -> dict:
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

    sector_palette = [
        {"dot_class": "bg-[#0072B2]", "bar_color": "#0072B2"},
        {"dot_class": "bg-[#D55E00]", "bar_color": "#D55E00"},
        {"dot_class": "bg-[#009E73]", "bar_color": "#009E73"},
        {"dot_class": "bg-[#CC79A7]", "bar_color": "#CC79A7"},
    ]
    sector_counts = source_cards_df.groupby("kategori")["harga_idr"].agg(["count", "mean"])
    counts_list = [int(v) for v in sector_counts["count"].tolist()]
    total_obs = sum(counts_list) or 1
    total_ticks = 30

    pct_ints = _allocate_int_percentages(counts_list, target_sum=100)
    tick_counts = _allocate_int_percentages(counts_list, target_sum=total_ticks)

    sector_breakdown = []
    allocation_ticks = []

    for idx, (kat, row) in enumerate(sector_counts.iterrows()):
        style = sector_palette[idx % len(sector_palette)]
        cnt = int(row["count"])
        pct_num = round((cnt / total_obs) * 100, 1)
        allocation_ticks.extend([style["bar_color"]] * tick_counts[idx])
        sector_breakdown.append(
            {
                "kategori": kat,
                "count": fmt_id(cnt, 0),
                "avg_idr": fmt_id(float(row["mean"]), 0),
                "pct": fmt_id(pct_ints[idx], 0),
                "pct_num": pct_num,
                "dot_class": style["dot_class"],
                "bar_color": style["bar_color"],
            }
        )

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


def _clip_resampled_dates(resampled: pd.DataFrame, max_dt: pd.Timestamp) -> pd.DataFrame:
    if resampled.empty:
        return resampled
    out = resampled.copy()
    idx_name = out.index.name
    out.index = out.index.where(out.index <= max_dt, max_dt)
    out.index.name = idx_name
    return out[~out.index.duplicated(keep="last")]


def _build_normalized_series_points(
    frame: pd.DataFrame,
    value_col: str,
    resample_rule: str | None,
) -> tuple[list[str], list[float]] | None:
    g = frame[["tanggal", value_col]].dropna(subset=[value_col]).sort_values("tanggal")
    g = g.drop_duplicates(subset=["tanggal"], keep="last")
    if g.empty:
        return None
    base_val = float(g[value_col].iloc[0])
    if base_val <= 0:
        return None

    first_date = g["tanggal"].iloc[0]
    series_max_dt = g["tanggal"].max()
    g = g.copy()
    g["norm_val"] = (g[value_col] / base_val) * 100.0

    if resample_rule:
        resampled = _clip_resampled_dates(
            g.set_index("tanggal")[["norm_val"]].resample(resample_rule).last().dropna(),
            series_max_dt,
        ).reset_index()
        if resampled.empty:
            return None
        if resampled["tanggal"].iloc[0] > first_date:
            anchor = pd.DataFrame({"tanggal": [first_date], "norm_val": [100.0]})
            out = pd.concat([anchor, resampled], ignore_index=True)
        else:
            resampled.loc[0, "norm_val"] = 100.0
            out = resampled
    else:
        out = g[["tanggal", "norm_val"]]

    return (
        out["tanggal"].dt.strftime("%Y-%m-%d").tolist(),
        out["norm_val"].round(2).tolist(),
    )


_MONTH_NAMES_ID = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "Mei",
    6: "Jun",
    7: "Jul",
    8: "Agu",
    9: "Sep",
    10: "Okt",
    11: "Nov",
    12: "Des",
}


def _format_date_id(dt: pd.Timestamp) -> str:
    return f"{dt.day:02d} {_MONTH_NAMES_ID[dt.month]} {dt.year}"


def _build_date_axis_ticks(
    start_dt: pd.Timestamp,
    end_dt: pd.Timestamp,
    max_ticks: int = 8,
) -> tuple[list[str], list[str]]:
    start_norm = pd.to_datetime(start_dt).normalize()
    end_norm = pd.to_datetime(end_dt).normalize()
    if start_norm > end_norm:
        start_norm, end_norm = end_norm, start_norm

    span_days = int((end_norm - start_norm).days)
    if span_days <= 0:
        return [start_norm.strftime("%Y-%m-%d")], [_format_date_id(start_norm)]

    if span_days > 1400:
        min_gap_days = max(1, int(span_days * 0.08))
        inner_dates = []
        for year in range(start_norm.year + 1, end_norm.year + 1):
            boundary = pd.Timestamp(year=year, month=1, day=1)
            if (boundary - start_norm).days >= min_gap_days and (end_norm - boundary).days >= min_gap_days:
                inner_dates.append(boundary)
        candidates = [start_norm] + inner_dates + [end_norm]
        if len(candidates) > max_ticks:
            sample_idx = np.unique(
                np.round(np.linspace(0, len(candidates) - 1, num=max_ticks)).astype(int)
            )
            candidates = [candidates[int(i)] for i in sample_idx]
    else:
        target_periods = min(7, span_days + 1)
        raw_dates = pd.date_range(start=start_norm, end=end_norm, periods=target_periods).normalize()
        candidates = []
        for dt in raw_dates:
            if not candidates or dt > candidates[-1]:
                candidates.append(dt)
        if candidates[-1] != end_norm:
            candidates[-1] = end_norm

    tickvals = [dt.strftime("%Y-%m-%d") for dt in candidates]
    ticktext = [_format_date_id(dt) for dt in candidates]
    return tickvals, ticktext


def build_charts_payload(
    df: pd.DataFrame,
    filters_komoditas: str = "Semua",
    df_ref: pd.DataFrame | None = None,
    range_key: str = "ALL",
    axis_start_dt: pd.Timestamp | None = None,
    axis_end_dt: pd.Timestamp | None = None,
) -> dict:
    if df is None or df.empty:
        return {}

    work = reanchor_norm_index(df)
    min_dt = work["tanggal"].min()
    max_dt = work["tanggal"].max()
    span_days = int((max_dt - min_dt).days)
    is_single_commodity = filters_komoditas != "Semua" and work["komoditas"].nunique() == 1

    eff_axis_start = (
        min_dt
        if axis_start_dt is None
        else pd.to_datetime(axis_start_dt).normalize()
    )
    eff_axis_end = (
        max_dt
        if axis_end_dt is None
        else pd.to_datetime(axis_end_dt).normalize()
    )
    if eff_axis_start > eff_axis_end:
        eff_axis_start, eff_axis_end = eff_axis_end, eff_axis_start

    x_tickvals, x_ticktext = _build_date_axis_ticks(eff_axis_start, eff_axis_end)
    if eff_axis_start == eff_axis_end:
        axis_start_str = eff_axis_start.strftime("%Y-%m-%d 00:00:00")
        axis_end_str = eff_axis_end.strftime("%Y-%m-%d 23:59:59")
    else:
        axis_start_str = eff_axis_start.strftime("%Y-%m-%d")
        axis_end_str = eff_axis_end.strftime("%Y-%m-%d")

    if is_single_commodity:
        ts = (
            work[["tanggal", "kurs_usd_idr", "harga_idr", "daily_return_komoditas_pct"]]
            .sort_values("tanggal")
            .set_index("tanggal")
        )
        if span_days > 365:
            first_row_df = ts.iloc[[0]].copy()
            first_row_df["daily_return_komoditas_pct"] = (
                first_row_df["daily_return_komoditas_pct"].abs().fillna(0.0)
            )
            ts = ts.resample("W-FRI").agg(
                kurs_usd_idr=("kurs_usd_idr", "last"),
                harga_idr=("harga_idr", "last"),
                daily_return_komoditas_pct=(
                    "daily_return_komoditas_pct",
                    lambda s: float(s.abs().max()) if s.notna().any() else 0.0,
                ),
            ).dropna(subset=["kurs_usd_idr", "harga_idr"])
            ts = _clip_resampled_dates(ts, max_dt)
            if ts.empty:
                ts = first_row_df
            elif ts.index[0] > first_row_df.index[0]:
                ts = pd.concat([first_row_df, ts]).sort_index()
        else:
            ts["daily_return_komoditas_pct"] = ts["daily_return_komoditas_pct"].abs().fillna(0.0)
        ts = ts.reset_index()
        sec_values = ts["harga_idr"].round(2).tolist()
        sec_title = f"Harga {filters_komoditas} (IDR)"
    else:
        ts = (
            work.groupby("tanggal", as_index=False)
            .agg(
                kurs_usd_idr=("kurs_usd_idr", "mean"),
                norm_index=("norm_index", "mean"),
                daily_return_komoditas_pct=(
                    "daily_return_komoditas_pct",
                    lambda s: float(s.abs().mean()) if s.notna().any() else 0.0,
                ),
            )
            .sort_values("tanggal")
            .set_index("tanggal")
        )
        if span_days > 365:
            first_row_df = ts.iloc[[0]].copy()
            first_row_df["daily_return_komoditas_pct"] = (
                first_row_df["daily_return_komoditas_pct"].fillna(0.0)
            )
            ts = ts.resample("W-FRI").agg(
                kurs_usd_idr=("kurs_usd_idr", "mean"),
                norm_index=("norm_index", "mean"),
                daily_return_komoditas_pct=("daily_return_komoditas_pct", "max"),
            ).dropna(subset=["kurs_usd_idr", "norm_index"])
            ts = _clip_resampled_dates(ts, max_dt)
            if ts.empty:
                ts = first_row_df
            elif ts.index[0] > first_row_df.index[0]:
                ts = pd.concat([first_row_df, ts]).sort_index()
        ts["daily_return_komoditas_pct"] = ts["daily_return_komoditas_pct"].fillna(0.0)
        ts = ts.reset_index()
        sec_values = ts["norm_index"].round(2).tolist()
        sec_title = "Indeks Gabungan (Base=100)"

    vol_bars = ts["daily_return_komoditas_pct"].fillna(0.0).round(2).tolist()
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
        "axis_start": axis_start_str,
        "axis_end": axis_end_str,
        "x_tickvals": x_tickvals,
        "x_ticktext": x_ticktext,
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

    yoy_source = df_ref if (df_ref is not None and not df_ref.empty) else work
    active_komoditas = set(work["komoditas"].unique().tolist())
    rk = (range_key or "ALL").upper()
    use_calendar_yoy = rk in ("ALL", "YEAR", "3Y") or (rk == "CUSTOM" and span_days >= 360)

    bar_series = []
    if use_calendar_yoy:
        if rk == "3Y" or (rk == "CUSTOM" and span_days >= 360):
            day_counts = work.groupby("tahun")["tanggal"].nunique()
            selected_years = sorted(
                int(y) for y, cnt in day_counts.items() if cnt >= 20 or int(y) == int(max_dt.year)
            )
        else:
            selected_years = sorted(work["tahun"].astype(int).unique().tolist())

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
    else:
        prev_start = min_dt - pd.DateOffset(years=1)
        prev_end = max_dt - pd.DateOffset(years=1)
        if min_dt.year == max_dt.year:
            if min_dt.month == max_dt.month:
                period_label = f"{min_dt.strftime('%b %Y')} YoY"
            else:
                period_label = f"{min_dt.strftime('%b')}–{max_dt.strftime('%b %Y')} YoY"
        else:
            period_label = f"{min_dt.strftime('%b %y')}–{max_dt.strftime('%b %y')} YoY"

        prev_kurs_df = (
            yoy_source[(yoy_source["tanggal"] >= prev_start) & (yoy_source["tanggal"] <= prev_end)][
                ["tanggal", "kurs_usd_idr"]
            ]
            .drop_duplicates(subset=["tanggal"])
        )
        cur_kurs_df = work[["tanggal", "kurs_usd_idr"]].drop_duplicates(subset=["tanggal"])
        if not prev_kurs_df.empty and not cur_kurs_df.empty:
            prev_kurs_mean = float(prev_kurs_df["kurs_usd_idr"].mean())
            cur_kurs_mean = float(cur_kurs_df["kurs_usd_idr"].mean())
            if prev_kurs_mean > 0:
                bar_series.append(
                    {
                        "name": "Kurs USD/IDR",
                        "years": [period_label],
                        "values": [round(((cur_kurs_mean - prev_kurs_mean) / prev_kurs_mean) * 100.0, 2)],
                    }
                )

        for kom, grp in yoy_source.groupby("komoditas"):
            if kom not in active_komoditas:
                continue
            prev_slice = grp[(grp["tanggal"] >= prev_start) & (grp["tanggal"] <= prev_end)]
            cur_slice = work[work["komoditas"] == kom]
            if not prev_slice.empty and not cur_slice.empty:
                prev_mean = float(prev_slice["harga_idr"].mean())
                cur_mean = float(cur_slice["harga_idr"].mean())
                if prev_mean > 0:
                    bar_series.append(
                        {
                            "name": kom,
                            "years": [period_label],
                            "values": [round(((cur_mean - prev_mean) / prev_mean) * 100.0, 2)],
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
    kurs_points = _build_normalized_series_points(work, "kurs_usd_idr", resample_rule)
    if kurs_points is not None:
        k_dates, k_vals = kurs_points
        norm_series.append(
            {
                "name": "Kurs USD/IDR",
                "dates": k_dates,
                "values": k_vals,
                "last_date": k_dates[-1],
                "last_val": k_vals[-1],
                "is_kurs": True,
            }
        )

    for kom, grp in work.groupby("komoditas"):
        kom_points = _build_normalized_series_points(grp, "harga_idr", resample_rule)
        if kom_points is not None:
            c_dates, c_vals = kom_points
            norm_series.append(
                {
                    "name": f"{kom} (IDR)",
                    "dates": c_dates,
                    "values": c_vals,
                    "last_date": c_dates[-1],
                    "last_val": c_vals[-1],
                    "is_kurs": False,
                }
            )

    dist_series = []
    for kom, grp in work.groupby("komoditas"):
        dist_series.append(
            {
                "name": kom,
                "returns": grp["daily_return_komoditas_pct"].dropna().round(3).tolist(),
            }
        )

    scatter_series = []
    for kom, grp in work.groupby("komoditas"):
        g = grp.sort_values("tanggal")
        if len(g) > 450:
            sample_idx = np.unique(np.round(np.linspace(0, len(g) - 1, num=450)).astype(int))
            g = g.iloc[sample_idx]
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
        valid_grp = grp.dropna(subset=["daily_return_komoditas_pct"])
        if valid_grp.empty:
            continue
        s = valid_grp["daily_return_komoditas_pct"]
        q1 = float(s.quantile(0.25))
        q3 = float(s.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        mask = (s < lower) | (s > upper)
        outlier_frames.append(valid_grp[mask])
        outlier_summary.append(
            {
                "komoditas": kom,
                "q1": fmt_id_signed(q1, 2),
                "q3": fmt_id_signed(q3, 2),
                "iqr": fmt_id(iqr, 2),
                "lower_bound": fmt_id_signed(lower, 2),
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
