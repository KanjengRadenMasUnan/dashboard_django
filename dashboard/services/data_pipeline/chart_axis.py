import numpy as np
import pandas as pd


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


def _resolve_axis_bounds(work, axis_start_dt, axis_end_dt):
    start = work["tanggal"].min() if axis_start_dt is None else pd.to_datetime(axis_start_dt).normalize()
    end = work["tanggal"].max() if axis_end_dt is None else pd.to_datetime(axis_end_dt).normalize()
    if start > end:
        start, end = end, start
    return start, end


def _build_axis_info(start: pd.Timestamp, end: pd.Timestamp) -> dict:
    tickvals, ticktext = _build_date_axis_ticks(start, end)
    if start == end:
        axis_start = start.strftime("%Y-%m-%d 00:00:00")
        axis_end = end.strftime("%Y-%m-%d 23:59:59")
    else:
        axis_start = start.strftime("%Y-%m-%d")
        axis_end = end.strftime("%Y-%m-%d")
    return {
        "axis_start": axis_start,
        "axis_end": axis_end,
        "x_tickvals": tickvals,
        "x_ticktext": ticktext,
    }
