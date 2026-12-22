import numpy as np
import pandas as pd
from .chart_axis import _build_axis_info, _build_normalized_series_points, _resolve_axis_bounds
from .chart_timeseries import _build_dual_axis, _combined_timeseries, _single_commodity_timeseries
from .chart_yoy import _build_yoy_series
from .cleaning import reanchor_norm_index


def _norm_series_entry(name: str, points: tuple, is_kurs: bool) -> dict:
    dates, values = points
    return {
        "name": name,
        "dates": dates,
        "values": values,
        "last_date": dates[-1],
        "last_val": values[-1],
        "is_kurs": is_kurs,
    }


def _build_norm_series(work: pd.DataFrame, span_days: int) -> tuple[list, str]:
    if span_days > 365:
        resample_rule, granularity_label = "ME", "Bulanan"
    elif span_days > 90:
        resample_rule, granularity_label = "W-FRI", "Mingguan"
    else:
        resample_rule, granularity_label = None, "Harian"

    series = []
    kurs_points = _build_normalized_series_points(work, "kurs_usd_idr", resample_rule)
    if kurs_points is not None:
        series.append(_norm_series_entry("Kurs USD/IDR", kurs_points, True))
    for kom, grp in work.groupby("komoditas"):
        kom_points = _build_normalized_series_points(grp, "harga_idr", resample_rule)
        if kom_points is not None:
            series.append(_norm_series_entry(f"{kom} (IDR)", kom_points, False))
    return series, granularity_label


def _build_dist_series(work: pd.DataFrame) -> list:
    return [
        {"name": kom, "returns": grp["daily_return_komoditas_pct"].dropna().round(3).tolist()}
        for kom, grp in work.groupby("komoditas")
    ]


def _build_scatter_series(work: pd.DataFrame) -> list:
    series = []
    for kom, grp in work.groupby("komoditas"):
        g = grp.sort_values("tanggal")
        if len(g) > 450:
            sample_idx = np.unique(np.round(np.linspace(0, len(g) - 1, num=450)).astype(int))
            g = g.iloc[sample_idx]
        series.append(
            {
                "name": kom,
                "x": g["kurs_usd_idr"].round(2).tolist(),
                "y": g["harga_idr"].round(2).tolist(),
            }
        )
    return series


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
    return {
        "dual_axis": _build_dual_axis(ts, sec_values, sec_title, is_single_commodity, axis_info),
        "bar_series": _build_yoy_series(work, df_ref, range_key, span_days),
        "norm_series": norm_series,
        "norm_granularity": granularity_label,
        "dist_series": _build_dist_series(work),
        "scatter_series": _build_scatter_series(work),
    }
