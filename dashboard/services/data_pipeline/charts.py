import numpy as np
import pandas as pd
from .chart_axis import (
    _build_axis_info,
    _format_date_id,
    _format_period_range_id,
    _range_key_label,
    _resolve_axis_bounds,
)
from .chart_timeseries import _build_dual_axis, _combined_timeseries, _single_commodity_timeseries
from .chart_yoy import _build_yoy_series
from .cleaning import reanchor_norm_index
from .core import fmt_id, fmt_id_signed
from .kpis import _safe_pearson
def _build_daily_norm_points(
    frame: pd.DataFrame,
    value_col: str,
    agg_daily_mean: bool = False,
) -> tuple[list[str], list[float], list[float]] | None:
    g = frame[["tanggal", value_col]].dropna(subset=[value_col]).sort_values("tanggal")
    if agg_daily_mean:
        g = g.groupby("tanggal", as_index=False)[value_col].mean().sort_values("tanggal")
    else:
        g = g.drop_duplicates(subset=["tanggal"], keep="last")
    if g.empty:
        return None
    base_val = float(g[value_col].iloc[0])
    if base_val <= 0:
        return None
    g = g.copy()
    g["norm_val"] = (g[value_col] / base_val) * 100.0
    dates = g["tanggal"].dt.strftime("%Y-%m-%d").tolist()
    norm_vals = g["norm_val"].round(2).tolist()
    raw_vals = g[value_col].round(4).tolist()
    return dates, norm_vals, raw_vals
def _correlation_strength_label(r: float) -> str:
    ar = abs(r)
    if ar < 0.15:
        return "Sangat lemah"
    if ar < 0.35:
        return "Lemah"
    if ar < 0.65:
        return "Sedang"
    if ar < 0.85:
        return "Kuat"
    return "Sangat kuat"
def _compute_regression_stats(x_series: pd.Series, y_series: pd.Series) -> dict:
    aligned = (
        pd.DataFrame({"x": pd.to_numeric(x_series, errors="coerce"), "y": pd.to_numeric(y_series, errors="coerce")})
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
    )
    n = int(len(aligned))
    is_rep = bool(n >= 5 and aligned["x"].nunique() >= 2 and aligned["y"].nunique() >= 2)
    r = _safe_pearson(aligned["x"], aligned["y"]) if n >= 2 else 0.0
    if not is_rep:
        return {
            "n": n,
            "r": round(r, 3),
            "r_fmt": fmt_id_signed(r, 3),
            "strength": _correlation_strength_label(r) if n >= 5 else "Sampel terlalu sedikit",
            "is_representative": False,
            "slope": 0.0,
            "intercept": 0.0,
            "x_line": [],
            "y_line": [],
        }
    slope, intercept = np.polyfit(aligned["x"].to_numpy(dtype=float), aligned["y"].to_numpy(dtype=float), 1)
    x_min, x_max = float(aligned["x"].min()), float(aligned["x"].max())
    return {
        "n": n,
        "r": round(r, 3),
        "r_fmt": fmt_id_signed(r, 3),
        "strength": _correlation_strength_label(r),
        "is_representative": True,
        "slope": round(float(slope), 6),
        "intercept": round(float(intercept), 4),
        "x_line": [round(x_min, 4), round(x_max, 4)],
        "y_line": [round(float(slope * x_min + intercept), 4), round(float(slope * x_max + intercept), 4)],
    }
def _compute_adaptive_nbins(values: list[float]) -> int:
    n = len(values)
    if n < 2:
        return 8
    arr = np.asarray(values, dtype=float)
    arr = arr[np.isfinite(arr)]
    n = len(arr)
    if n < 2:
        return 8
    nbins = int(round(np.sqrt(n) * 1.15))
    if n >= 20:
        q1, q3 = float(np.quantile(arr, 0.25)), float(np.quantile(arr, 0.75))
        iqr = q3 - q1
        span = float(arr.max() - arr.min())
        if iqr > 0 and span > 0:
            width = 2.0 * iqr / (n ** (1.0 / 3.0))
            if width > 0:
                fd_bins = int(round(span / width))
                nbins = int(round((nbins + max(8, min(40, fd_bins))) / 2.0))
    return max(8, min(40, nbins))
def _norm_series_entry(name: str, points: tuple, is_kurs: bool, trading_days: int = 0, raw_values: list | None = None) -> dict:
    dates, values, _raw_vals = points
    last_val = values[-1]
    if _raw_vals and len(_raw_vals) >= 1 and float(_raw_vals[0]) > 0:
        delta_pct = round(((float(_raw_vals[-1]) / float(_raw_vals[0])) - 1.0) * 100.0, 2)
    else:
        delta_pct = round(float(last_val) - 100.0, 2)
    peak_idx, low_idx = int(np.argmax(values)), int(np.argmin(values))
    peak_date, low_date = dates[peak_idx], dates[low_idx]
    out = {
        "name": name, "dates": dates, "values": values, "last_date": dates[-1], "last_val": last_val,
        "is_kurs": is_kurs, "delta_pct": delta_pct, "delta_pct_fmt": fmt_id_signed(delta_pct, 2),
        "peak_val": round(float(values[peak_idx]), 2), "peak_date": peak_date,
        "peak_date_fmt": _format_date_id(pd.Timestamp(peak_date)),
        "low_val": round(float(values[low_idx]), 2), "low_date": low_date,
        "low_date_fmt": _format_date_id(pd.Timestamp(low_date)), "trading_days": int(trading_days),
    }
    if raw_values is not None:
        out["raw_values"] = raw_values
    return out
def _build_norm_series(work: pd.DataFrame, span_days: int) -> tuple[list, str]:
    granularity_label = "Harian"
    series = []
    kurs_days = int(work[["tanggal", "kurs_usd_idr"]].dropna(subset=["kurs_usd_idr"])["tanggal"].nunique())
    kurs_points = _build_daily_norm_points(work, "kurs_usd_idr", agg_daily_mean=True)
    if kurs_points is not None:
        series.append(_norm_series_entry("Kurs USD/IDR", kurs_points, True, trading_days=kurs_days, raw_values=kurs_points[2]))
    for kom, grp in work.groupby("komoditas"):
        kom_days = int(grp[["tanggal", "harga_idr"]].dropna(subset=["harga_idr"])["tanggal"].nunique())
        kom_points = _build_daily_norm_points(grp, "harga_idr")
        if kom_points is not None:
            series.append(_norm_series_entry(f"{kom} (IDR)", kom_points, False, trading_days=kom_days, raw_values=kom_points[2]))
    return series, granularity_label
def _build_norm_summary(norm_series: list, range_label: str) -> dict:
    if not norm_series:
        return {
            "leader_name": "", "leader_delta_fmt": "", "laggard_name": "", "laggard_delta_fmt": "",
            "kurs_delta_fmt": "", "summary_text": "",
            "empty_reason": "Tidak ada data perdagangan pada rentang filter ini.",
        }
    kom_items = [item for item in norm_series if not item.get("is_kurs")]
    kurs_items = [item for item in norm_series if item.get("is_kurs")]
    kurs_fmt = kurs_items[0]["delta_pct_fmt"] if kurs_items else ""
    leader = max(kom_items, key=lambda x: x["delta_pct"]) if kom_items else None
    laggard = min(kom_items, key=lambda x: x["delta_pct"]) if kom_items else None
    l_name = leader["name"] if leader else ""
    l_fmt = leader["delta_pct_fmt"] if leader else ""
    g_name = laggard["name"] if laggard else ""
    g_fmt = laggard["delta_pct_fmt"] if laggard else ""
    if len(kom_items) >= 2 and kurs_items:
        text = f"Pada {range_label}, kinerja tertinggi dicatat {l_name} ({l_fmt}%) dan terendah {g_name} ({g_fmt}%), dibanding Kurs USD/IDR ({kurs_fmt}%)."
    elif len(kom_items) == 1 and kurs_items:
        text = f"Pada {range_label}, {l_name} berubah {l_fmt}% dibanding Kurs USD/IDR ({kurs_fmt}%)."
    elif len(kom_items) >= 2:
        text = f"Pada {range_label}, kinerja tertinggi dicatat {l_name} ({l_fmt}%) dan terendah {g_name} ({g_fmt}%)."
    elif len(kom_items) == 1:
        text = f"Pada {range_label}, {l_name} berubah {l_fmt}%."
    else:
        text = f"Pada {range_label}, Kurs USD/IDR berubah {kurs_fmt}%."
    return {
        "leader_name": l_name, "leader_delta_fmt": l_fmt, "laggard_name": g_name,
        "laggard_delta_fmt": g_fmt, "kurs_delta_fmt": kurs_fmt, "summary_text": text, "empty_reason": "",
    }
def _build_chart_meta(work, axis_start, axis_end, range_key, kategori, komoditas, tahun, is_single_commodity, granularity_label) -> dict:
    rk = (range_key or "ALL").upper()
    range_label = _range_key_label(rk, tahun)
    data_min_dt = pd.to_datetime(work["tanggal"].min()).normalize()
    data_max_dt = pd.to_datetime(work["tanggal"].max()).normalize()
    return {
        "range_key": rk, "range_label": range_label,
        "start_date": axis_start.strftime("%Y-%m-%d"), "end_date": axis_end.strftime("%Y-%m-%d"),
        "start_date_fmt": _format_date_id(axis_start), "end_date_fmt": _format_date_id(axis_end),
        "period_label": f"{range_label} • {_format_period_range_id(axis_start, axis_end)}",
        "kategori": kategori, "komoditas": komoditas, "is_single_commodity": bool(is_single_commodity),
        "trading_days": int(work["tanggal"].nunique()), "norm_granularity": granularity_label,
        "has_data": True, "empty_reason": "",
        "data_min_date": data_min_dt.strftime("%Y-%m-%d"), "data_max_date": data_max_dt.strftime("%Y-%m-%d"),
        "data_min_date_fmt": _format_date_id(data_min_dt), "data_max_date_fmt": _format_date_id(data_max_dt),
    }
def _build_dist_series(work: pd.DataFrame) -> tuple[list, dict]:
    series, total_obs, max_len, longest_vals = [], 0, 0, []
    most_name, most_std, has_enough = "", 0.0, False
    for kom, grp in work.groupby("komoditas"):
        valid = grp["daily_return_komoditas_pct"].dropna()
        n = int(len(valid))
        total_obs += n
        if n > max_len:
            max_len = n
            longest_vals = valid.tolist()
        if n >= 5:
            has_enough = True
        if n == 0:
            stats = {
                "n": 0, "mean": 0.0, "mean_fmt": fmt_id_signed(0.0, 2), "std": 0.0, "std_fmt": fmt_id(0.0, 2),
                "min": 0.0, "min_fmt": fmt_id_signed(0.0, 2), "q1": 0.0, "q1_fmt": fmt_id_signed(0.0, 2),
                "median": 0.0, "median_fmt": fmt_id_signed(0.0, 2), "q3": 0.0, "q3_fmt": fmt_id_signed(0.0, 2),
                "max": 0.0, "max_fmt": fmt_id_signed(0.0, 2), "iqr": 0.0, "iqr_fmt": fmt_id(0.0, 2),
                "lower": 0.0, "lower_fmt": fmt_id_signed(0.0, 2), "upper": 0.0, "upper_fmt": fmt_id_signed(0.0, 2),
                "outlier_count": 0,
            }
            series.append({"name": kom, "returns": [], "stats": stats})
            continue
        q1, med, q3 = float(valid.quantile(0.25)), float(valid.quantile(0.5)), float(valid.quantile(0.75))
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        std_val = 0.0 if n < 2 or pd.isna(valid.std()) else float(valid.std())
        mean_val, min_val, max_val = float(valid.mean()), float(valid.min()), float(valid.max())
        stats = {
            "n": n, "mean": round(mean_val, 3), "mean_fmt": fmt_id_signed(mean_val, 2),
            "std": round(std_val, 3), "std_fmt": fmt_id(std_val, 2),
            "min": round(min_val, 3), "min_fmt": fmt_id_signed(min_val, 2),
            "q1": round(q1, 3), "q1_fmt": fmt_id_signed(q1, 2),
            "median": round(med, 3), "median_fmt": fmt_id_signed(med, 2),
            "q3": round(q3, 3), "q3_fmt": fmt_id_signed(q3, 2),
            "max": round(max_val, 3), "max_fmt": fmt_id_signed(max_val, 2),
            "iqr": round(iqr, 3), "iqr_fmt": fmt_id(iqr, 2),
            "lower": round(lower, 3), "lower_fmt": fmt_id_signed(lower, 2),
            "upper": round(upper, 3), "upper_fmt": fmt_id_signed(upper, 2),
            "outlier_count": int(((valid < lower) | (valid > upper)).sum()),
        }
        if not most_name or std_val > most_std:
            most_name, most_std = kom, std_val
        series.append({"name": kom, "returns": valid.round(3).tolist(), "stats": stats})
    std_fmt = fmt_id(most_std, 2)
    if total_obs == 0:
        summary = "Belum tersedia data perubahan harian untuk menampilkan distribusi fluktuasi."
        empty_reason = "Tidak ada data perubahan harga harian yang valid pada rentang filter ini."
    elif len(series) == 1:
        summary = f"Volatilitas harian {most_name} tercatat sekitar ±{std_fmt}% per hari pada periode ini."
        empty_reason = ""
    else:
        summary = f"Fluktuasi harian terbesar dicatat {most_name} dengan simpangan baku sekitar ±{std_fmt}% per hari."
        empty_reason = ""
    nbins = _compute_adaptive_nbins(longest_vals) if max_len >= 2 else 8
    meta = {
        "nbins": int(nbins), "total_obs": int(total_obs), "has_enough_samples": bool(has_enough),
        "most_volatile_name": most_name, "most_volatile_std": round(most_std, 3),
        "most_volatile_std_fmt": std_fmt, "summary_text": summary, "empty_reason": empty_reason,
    }
    return series, meta
def _build_scatter_series(work: pd.DataFrame, max_points: int = 2500) -> list:
    series = []
    for kom, grp in work.groupby("komoditas"):
        g_full = grp.sort_values("tanggal")
        stats = {
            "idr": _compute_regression_stats(g_full["kurs_usd_idr"], g_full["harga_idr"]),
            "idr_index": _compute_regression_stats(g_full["kurs_usd_idr"], g_full["norm_index"]),
            "usd": _compute_regression_stats(g_full["kurs_usd_idr"], g_full["harga_usd"]),
            "return": _compute_regression_stats(g_full["daily_return_kurs_pct"], g_full["daily_return_komoditas_pct"]),
        }
        g = g_full.iloc[np.unique(np.round(np.linspace(0, len(g_full) - 1, num=max_points)).astype(int))] if len(g_full) > max_points else g_full
        series.append({
            "name": kom,
            "x": g["kurs_usd_idr"].round(2).tolist(),
            "y": g["harga_idr"].round(2).tolist(),
            "y_index": g["norm_index"].round(2).tolist(),
            "y_usd": g["harga_usd"].round(4).tolist(),
            "x_ret": [None if pd.isna(v) else round(float(v), 3) for v in g["daily_return_kurs_pct"]],
            "y_ret": [None if pd.isna(v) else round(float(v), 3) for v in g["daily_return_komoditas_pct"]],
            "dates": g["tanggal"].dt.strftime("%Y-%m-%d").tolist(),
            "dates_fmt": [_format_date_id(dt) for dt in g["tanggal"]],
            "n_total": int(len(g_full)),
            "is_downsampled": bool(len(g_full) > len(g)),
            "stats": stats,
        })
    return series
def build_charts_payload(
    df: pd.DataFrame, filters_komoditas: str = "Semua", df_ref: pd.DataFrame | None = None,
    range_key: str = "ALL", axis_start_dt: pd.Timestamp | None = None, axis_end_dt: pd.Timestamp | None = None,
    kategori: str = "Semua", tahun: str = "Semua", as_of_dt: pd.Timestamp | None = None,
) -> dict:
    if df is None or df.empty:
        empty_meta = {
            "range_key": (range_key or "ALL").upper(),
            "range_label": _range_key_label(range_key or "ALL", tahun),
            "start_date": "",
            "end_date": "",
            "start_date_fmt": "",
            "end_date_fmt": "",
            "period_label": "",
            "kategori": kategori,
            "komoditas": filters_komoditas,
            "is_single_commodity": filters_komoditas != "Semua",
            "trading_days": 0,
            "norm_granularity": "",
            "has_data": False,
            "empty_reason": "Tidak ada data pada rentang filter yang dipilih.",
            "data_min_date": "",
            "data_max_date": "",
            "data_min_date_fmt": "",
            "data_max_date_fmt": "",
        }
        empty_dual_axis = {
            "dates": [],
            "axis_start": axis_start_dt.strftime("%Y-%m-%d") if axis_start_dt is not None and not pd.isna(axis_start_dt) else "",
            "axis_end": axis_end_dt.strftime("%Y-%m-%d") if axis_end_dt is not None and not pd.isna(axis_end_dt) else "",
            "x_tickvals": [],
            "x_ticktext": [],
            "kurs": [],
            "secondary": [],
            "secondary_title": "",
            "is_single_commodity": filters_komoditas != "Semua",
            "volatility": [],
            "volatility_range": [0, 10],
            "kurs_range": [0, 1],
            "secondary_range": [0, 1],
            "last_date": "",
            "last_kurs": 0.0,
            "last_kurs_fmt": "0",
            "last_secondary": 0.0,
            "last_secondary_fmt": "0",
            "peak_sec_idx": 0,
            "peak_sec_date": "",
            "peak_sec_val": 0.0,
            "peak_sec_fmt": "0",
            "peak_kurs_idx": 0,
            "peak_kurs_date": "",
            "peak_kurs_val": 0.0,
            "peak_kurs_fmt": "0",
            "is_daily": True,
            "total_days": 0,
            "sec_return_pct": [],
            "kurs_return_pct": [],
            "harga_usd": [],
        }
        return {
            "dual_axis": empty_dual_axis,
            "bar_series": [],
            "yoy_meta": {
                "mode": "calendar",
                "label": "Tahunan (Kalender)",
                "comparison_note": "",
                "empty_reason": "Data belum mencukupi untuk menghitung pertumbuhan YoY tahunan.",
                "has_ytd": False,
                "years_included": [],
                "skipped_baseline_year": None,
            },
            "norm_series": [],
            "norm_summary": {
                "leader_name": "", "leader_delta_fmt": "", "laggard_name": "",
                "laggard_delta_fmt": "", "kurs_delta_fmt": "", "summary_text": "",
                "empty_reason": "Tidak ada data perdagangan pada rentang filter ini.",
            },
            "norm_granularity": "",
            "chart_meta": empty_meta,
            "dist_series": [],
            "dist_meta": {
                "nbins": 8, "total_obs": 0, "has_enough_samples": False,
                "most_volatile_name": "", "most_volatile_std": 0.0,
                "most_volatile_std_fmt": "0", "summary_text": "",
                "empty_reason": "Tidak ada data perubahan harga harian yang valid pada rentang filter ini.",
            },
            "scatter_series": [],
            "scatter_meta": {
                "is_multi_commodity": filters_komoditas == "Semua",
                "default_idr_mode": "idr_index" if filters_komoditas == "Semua" else "idr",
            },
        }
    work = reanchor_norm_index(df)
    max_dt = work["tanggal"].max()
    span_days = int((max_dt - work["tanggal"].min()).days)
    is_single_commodity = filters_komoditas != "Semua" and work["komoditas"].nunique() == 1
    axis_start, axis_end = _resolve_axis_bounds(work, axis_start_dt, axis_end_dt)
    axis_info = _build_axis_info(axis_start, axis_end)
    if is_single_commodity:
        ts, sec_values = _single_commodity_timeseries(work, span_days, max_dt)
        sec_title = f"Harga {filters_komoditas} (IDR)"
    else:
        ts, sec_values = _combined_timeseries(work, span_days, max_dt)
        sec_title = "Indeks Gabungan (Base=100)"
    norm_series, granularity_label = _build_norm_series(work, span_days)
    bar_series, yoy_meta = _build_yoy_series(work, df_ref, range_key, axis_start, axis_end, as_of_dt=as_of_dt)
    chart_meta = _build_chart_meta(work, axis_start, axis_end, range_key, kategori, filters_komoditas, tahun, is_single_commodity, granularity_label)
    norm_summary = _build_norm_summary(norm_series, chart_meta["range_label"])
    dist_series, dist_meta = _build_dist_series(work)
    return {
        "dual_axis": _build_dual_axis(ts, sec_values, sec_title, is_single_commodity, axis_info),
        "bar_series": bar_series, "yoy_meta": yoy_meta,
        "norm_series": norm_series, "norm_summary": norm_summary,
        "norm_granularity": granularity_label, "chart_meta": chart_meta,
        "dist_series": dist_series, "dist_meta": dist_meta,
        "scatter_series": _build_scatter_series(work),
        "scatter_meta": {
            "is_multi_commodity": not is_single_commodity,
            "default_idr_mode": "idr_index" if not is_single_commodity else "idr",
        },
    }