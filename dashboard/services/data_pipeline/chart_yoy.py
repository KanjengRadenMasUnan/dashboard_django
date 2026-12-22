import pandas as pd


def _yoy_entry(name: str, labels: list, values: list) -> dict:
    return {"name": name, "years": labels, "values": values}


def _yoy_calendar_series(work, yoy_source, active_komoditas, rk, span_days, max_dt) -> list:
    if rk == "3Y" or (rk == "CUSTOM" and span_days >= 360):
        day_counts = work.groupby("tahun")["tanggal"].nunique()
        selected_years = sorted(
            int(y) for y, cnt in day_counts.items() if cnt >= 20 or int(y) == int(max_dt.year)
        )
    else:
        selected_years = sorted(work["tahun"].astype(int).unique().tolist())

    series = []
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
        series.append(
            _yoy_entry(
                "Kurs USD/IDR",
                [str(int(y)) for y in kurs_yoy.index.tolist()],
                kurs_yoy.round(2).tolist(),
            )
        )

    for kom, grp in yoy_source.groupby("komoditas"):
        if kom not in active_komoditas:
            continue
        yr_mean = grp.groupby("tahun")["harga_idr"].mean().sort_index()
        yr_yoy = yr_mean.pct_change() * 100.0
        yr_yoy = yr_yoy[yr_yoy.index.isin(selected_years)].dropna()
        if not yr_yoy.empty:
            series.append(
                _yoy_entry(kom, [str(int(y)) for y in yr_yoy.index.tolist()], yr_yoy.round(2).tolist())
            )
    return series


def _yoy_period_label(min_dt: pd.Timestamp, max_dt: pd.Timestamp) -> str:
    if min_dt.year != max_dt.year:
        return f"{min_dt.strftime('%b %y')}–{max_dt.strftime('%b %y')} YoY"
    if min_dt.month == max_dt.month:
        return f"{min_dt.strftime('%b %Y')} YoY"
    return f"{min_dt.strftime('%b')}–{max_dt.strftime('%b %Y')} YoY"


def _pct_change_between(prev_mean: float, cur_mean: float) -> float:
    return round(((cur_mean - prev_mean) / prev_mean) * 100.0, 2)


def _yoy_period_series(work, yoy_source, active_komoditas, min_dt, max_dt) -> list:
    prev_start = min_dt - pd.DateOffset(years=1)
    prev_end = max_dt - pd.DateOffset(years=1)
    label = _yoy_period_label(min_dt, max_dt)
    series = []

    prev_kurs_df = yoy_source[
        (yoy_source["tanggal"] >= prev_start) & (yoy_source["tanggal"] <= prev_end)
    ][["tanggal", "kurs_usd_idr"]].drop_duplicates(subset=["tanggal"])
    cur_kurs_df = work[["tanggal", "kurs_usd_idr"]].drop_duplicates(subset=["tanggal"])
    if not prev_kurs_df.empty and not cur_kurs_df.empty:
        prev_kurs_mean = float(prev_kurs_df["kurs_usd_idr"].mean())
        cur_kurs_mean = float(cur_kurs_df["kurs_usd_idr"].mean())
        if prev_kurs_mean > 0:
            series.append(
                _yoy_entry("Kurs USD/IDR", [label], [_pct_change_between(prev_kurs_mean, cur_kurs_mean)])
            )

    for kom, grp in yoy_source.groupby("komoditas"):
        if kom not in active_komoditas:
            continue
        prev_slice = grp[(grp["tanggal"] >= prev_start) & (grp["tanggal"] <= prev_end)]
        cur_slice = work[work["komoditas"] == kom]
        if prev_slice.empty or cur_slice.empty:
            continue
        prev_mean = float(prev_slice["harga_idr"].mean())
        cur_mean = float(cur_slice["harga_idr"].mean())
        if prev_mean > 0:
            series.append(_yoy_entry(kom, [label], [_pct_change_between(prev_mean, cur_mean)]))
    return series


def _build_yoy_series(work, df_ref, range_key, span_days) -> list:
    min_dt = work["tanggal"].min()
    max_dt = work["tanggal"].max()
    yoy_source = df_ref if (df_ref is not None and not df_ref.empty) else work
    active_komoditas = set(work["komoditas"].unique().tolist())
    rk = (range_key or "ALL").upper()
    use_calendar_yoy = rk in ("ALL", "YEAR", "3Y") or (rk == "CUSTOM" and span_days >= 360)
    if use_calendar_yoy:
        return _yoy_calendar_series(work, yoy_source, active_komoditas, rk, span_days, max_dt)
    return _yoy_period_series(work, yoy_source, active_komoditas, min_dt, max_dt)
