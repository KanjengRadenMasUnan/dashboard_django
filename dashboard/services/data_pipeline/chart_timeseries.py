import pandas as pd
from .chart_axis import _clip_resampled_dates, _padded_range
from .core import fmt_id
def _merge_first_row(ts: pd.DataFrame, first_row_df: pd.DataFrame, max_dt: pd.Timestamp) -> pd.DataFrame:
    ts = _clip_resampled_dates(ts, max_dt)
    if ts.empty:
        return first_row_df
    if ts.index[0] > first_row_df.index[0]:
        return pd.concat([first_row_df, ts]).sort_index()
    return ts
def _single_commodity_timeseries(work: pd.DataFrame, span_days: int, max_dt: pd.Timestamp):
    ts = (
        work[["tanggal", "kurs_usd_idr", "harga_idr", "harga_usd", "daily_return_kurs_pct", "daily_return_komoditas_pct"]]
        .sort_values("tanggal")
        .drop_duplicates(subset=["tanggal"], keep="last")
        .dropna(subset=["kurs_usd_idr", "harga_idr"])
        .reset_index(drop=True)
    )
    ts["sec_return_pct"] = ts["daily_return_komoditas_pct"]
    ts["kurs_return_pct"] = ts["daily_return_kurs_pct"]
    ts["daily_return_komoditas_pct"] = ts["daily_return_komoditas_pct"].abs().fillna(0.0)
    return ts, ts["harga_idr"].round(2).tolist()
def _combined_timeseries(work: pd.DataFrame, span_days: int, max_dt: pd.Timestamp):
    ts = (
        work.groupby("tanggal", as_index=False)
        .agg(
            kurs_usd_idr=("kurs_usd_idr", "mean"),
            norm_index=("norm_index", "mean"),
<<<<<<< HEAD
            daily_return_komoditas_pct=(
                "daily_return_komoditas_pct",
                lambda s: float(s.abs().mean()) if s.notna().any() else 0.0,
            ),
=======
            daily_return_komoditas_pct=("daily_return_komoditas_pct", lambda s: float(s.abs().mean()) if s.notna().any() else 0.0),
>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
            sec_return_pct=("daily_return_komoditas_pct", lambda s: float(s.mean()) if s.notna().any() else float("nan")),
            kurs_return_pct=("daily_return_kurs_pct", lambda s: float(s.mean()) if s.notna().any() else float("nan")),
        )
        .sort_values("tanggal")
        .dropna(subset=["kurs_usd_idr", "norm_index"])
        .reset_index(drop=True)
    )
    ts["daily_return_komoditas_pct"] = ts["daily_return_komoditas_pct"].fillna(0.0)
    return ts, ts["norm_index"].round(2).tolist()
def _build_dual_axis(
    ts: pd.DataFrame,
    sec_values: list,
    sec_title: str,
    is_single_commodity: bool,
    axis_info: dict,
) -> dict:
    vol_bars = ts["daily_return_komoditas_pct"].fillna(0.0).round(2).tolist()
    vol_max = max(vol_bars) if vol_bars else 1.0
    sec_series = pd.Series(sec_values)
    dates = ts["tanggal"].dt.strftime("%Y-%m-%d")
    max_sec_idx = int(sec_series.idxmax())
    peak_sec_val = round(float(sec_series.iloc[max_sec_idx]), 2)
    peak_sec_fmt = (
        f"Rp {fmt_id(peak_sec_val, 0)}" if is_single_commodity else f"Indeks {fmt_id(peak_sec_val, 1)}"
    )
    max_kurs_idx = int(ts["kurs_usd_idr"].idxmax())
    peak_kurs_val = round(float(ts["kurs_usd_idr"].iloc[max_kurs_idx]), 2)
    last_kurs_val = round(float(ts["kurs_usd_idr"].iloc[-1]), 2)
    last_sec_val = round(float(sec_values[-1]), 2)
    sec_return_pct = [None if pd.isna(v) else round(float(v), 2) for v in ts["sec_return_pct"]]
    kurs_return_pct = [None if pd.isna(v) else round(float(v), 2) for v in ts["kurs_return_pct"]]
    harga_usd = [round(float(v), 4) for v in ts["harga_usd"]] if is_single_commodity else []
    return {
        "dates": dates.tolist(),
        **axis_info,
        "kurs": ts["kurs_usd_idr"].round(2).tolist(),
        "secondary": sec_values,
        "secondary_title": sec_title,
        "is_single_commodity": is_single_commodity,
        "volatility": vol_bars,
        "volatility_range": [0, round(vol_max * 4.4, 2) if vol_max > 0 else 10],
        "kurs_range": _padded_range(ts["kurs_usd_idr"], pad_ratio=0.14),
        "secondary_range": _padded_range(sec_series, pad_ratio=0.14),
        "last_date": dates.iloc[-1],
        "last_kurs": last_kurs_val,
        "last_kurs_fmt": fmt_id(last_kurs_val, 0),
        "last_secondary": last_sec_val,
        "last_secondary_fmt": fmt_id(last_sec_val, 0 if is_single_commodity else 1),
        "peak_sec_idx": max_sec_idx,
        "peak_sec_date": dates.iloc[max_sec_idx],
        "peak_sec_val": peak_sec_val,
        "peak_sec_fmt": peak_sec_fmt,
        "peak_kurs_idx": max_kurs_idx,
        "peak_kurs_date": dates.iloc[max_kurs_idx],
        "peak_kurs_val": peak_kurs_val,
        "peak_kurs_fmt": f"Rp {fmt_id(peak_kurs_val, 0)}",
        "is_daily": True,
        "total_days": int(len(ts)),
        "sec_return_pct": sec_return_pct,
        "kurs_return_pct": kurs_return_pct,
        "harga_usd": harga_usd,
    }