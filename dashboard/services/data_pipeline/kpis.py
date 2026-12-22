import numpy as np
import pandas as pd
from .cleaning import enrich_dataframe, reanchor_norm_index
from .core import fmt_id, fmt_id_signed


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
    if kurs_ts.empty:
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
