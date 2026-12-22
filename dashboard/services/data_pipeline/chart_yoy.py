import pandas as pd
from .chart_axis import (
    _format_month_range_id,
    _format_period_range_id,
    _is_partial_year,
    _should_use_calendar_yoy,
)


def _yoy_entry(name: str, labels: list, values: list) -> dict:
    return {"name": name, "years": labels, "values": values}


def _yoy_period_label(start_dt: pd.Timestamp, end_dt: pd.Timestamp) -> str:
    return f"{_format_month_range_id(start_dt, end_dt)} YoY"


def _pct_change_between(prev_mean: float, cur_mean: float) -> float:
    return round(((cur_mean - prev_mean) / prev_mean) * 100.0, 2)


def _compute_year_yoy_value(
    df_src: pd.DataFrame,
    val_col: str,
    year: int,
    is_ytd: bool,
    cur_end: pd.Timestamp | None,
) -> float | None:
    if is_ytd and cur_end is not None:
        cur_start = pd.Timestamp(year=year, month=1, day=1)
        prev_start = pd.Timestamp(year=year - 1, month=1, day=1)
        prev_end = cur_end - pd.DateOffset(years=1)
        cur_slice = df_src[(df_src["tanggal"] >= cur_start) & (df_src["tanggal"] <= cur_end)]
        prev_slice = df_src[(df_src["tanggal"] >= prev_start) & (df_src["tanggal"] <= prev_end)]
    else:
        cur_slice = df_src[df_src["tahun"] == year]
        prev_slice = df_src[df_src["tahun"] == year - 1]
    if cur_slice.empty or prev_slice.empty:
        return None
    prev_mean = float(prev_slice[val_col].mean())
    cur_mean = float(cur_slice[val_col].mean())
    if prev_mean <= 0:
        return None
    return _pct_change_between(prev_mean, cur_mean)


def _collect_calendar_series(
    df_src: pd.DataFrame,
    val_col: str,
    name: str,
    selected_years: list[int],
    ytd_map: dict[int, pd.Timestamp | None],
) -> dict | None:
    labels = []
    values = []
    for year in selected_years:
        cur_end = ytd_map.get(year)
        is_ytd = year in ytd_map
        val = _compute_year_yoy_value(df_src, val_col, year, is_ytd, cur_end)
        if val is None:
            continue
        labels.append(f"{year} (YTD)" if is_ytd else str(year))
        values.append(val)
    if not labels:
        return None
    return _yoy_entry(name, labels, values)


def _yoy_calendar_series(
    work: pd.DataFrame,
    yoy_source: pd.DataFrame,
    active_komoditas: set,
    start_norm: pd.Timestamp,
    end_norm: pd.Timestamp,
    as_of_dt: pd.Timestamp | None = None,
) -> tuple[list, dict]:
    all_years = sorted(work["tahun"].astype(int).unique().tolist())
    max_dt = pd.to_datetime(work["tanggal"].max()).normalize()
    is_multi_non_jan = (
        (end_norm - start_norm).days >= 700
        and not (start_norm.month == 1 and start_norm.day == 1)
    )
    if is_multi_non_jan:
        day_counts = work.groupby("tahun")["tanggal"].nunique()
        selected_years = sorted(int(y) for y, cnt in day_counts.items() if cnt >= 20)
        if not selected_years:
            selected_years = all_years
    else:
        selected_years = all_years

    ytd_map: dict[int, pd.Timestamp | None] = {}
    for year in selected_years:
        if _is_partial_year(year, max_dt, as_of_dt=as_of_dt):
            year_dates = work.loc[work["tahun"] == year, "tanggal"]
            if not year_dates.empty:
                ytd_map[year] = pd.to_datetime(year_dates.max()).normalize()

    series = []
    kurs_src = yoy_source[["tanggal", "tahun", "kurs_usd_idr"]].drop_duplicates(subset=["tanggal"])
    kurs_entry = _collect_calendar_series(kurs_src, "kurs_usd_idr", "Kurs USD/IDR", selected_years, ytd_map)
    if kurs_entry is not None:
        series.append(kurs_entry)

    for kom, grp in yoy_source.groupby("komoditas"):
        if kom not in active_komoditas:
            continue
        kom_entry = _collect_calendar_series(grp, "harga_idr", kom, selected_years, ytd_map)
        if kom_entry is not None:
            series.append(kom_entry)

    years_included: list[str] = []
    for item in series:
        for lbl in item["years"]:
            if lbl not in years_included:
                years_included.append(lbl)

    has_ytd = any("(YTD)" in lbl for lbl in years_included)
    available_years = set(yoy_source["tahun"].astype(int).unique().tolist())
    skipped_baseline_year = None
    if selected_years:
        first_year = selected_years[0]
        if (
            str(first_year) not in years_included
            and f"{first_year} (YTD)" not in years_included
            and (first_year - 1) not in available_years
        ):
            skipped_baseline_year = first_year

    note_parts = []
    if has_ytd:
        note_parts.append(
            "Tahun berjalan (YTD) membandingkan rata-rata sejak 1 Jan hingga tanggal data terakhir "
            "terhadap rentang tanggal yang sama pada tahun sebelumnya."
        )
    else:
        note_parts.append(
            "Membandingkan rata-rata tahun kalender terhadap rata-rata tahun kalender sebelumnya."
        )
    if skipped_baseline_year is not None:
        note_parts.append(
            f"Tahun {skipped_baseline_year} tidak ditampilkan karena data pembanding tahun "
            f"{skipped_baseline_year - 1} belum tersedia."
        )

    empty_reason = ""
    if not series:
        if selected_years:
            first_y = selected_years[0]
            empty_reason = (
                f"Data pembanding tahun {first_y - 1} belum tersedia untuk menghitung "
                f"pertumbuhan YoY tahun {first_y}."
            )
        else:
            empty_reason = "Data belum mencukupi untuk menghitung pertumbuhan YoY tahunan."

    meta = {
        "mode": "calendar",
        "label": "Tahunan (Kalender)",
        "comparison_note": " ".join(note_parts),
        "empty_reason": empty_reason,
        "has_ytd": has_ytd,
        "years_included": years_included,
        "skipped_baseline_year": skipped_baseline_year,
    }
    return series, meta


def _yoy_period_series(
    work: pd.DataFrame,
    yoy_source: pd.DataFrame,
    active_komoditas: set,
    start_norm: pd.Timestamp,
    end_norm: pd.Timestamp,
) -> tuple[list, dict]:
    prev_start = start_norm - pd.DateOffset(years=1)
    prev_end = end_norm - pd.DateOffset(years=1)
    label = _yoy_period_label(start_norm, end_norm)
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

    cur_range_txt = _format_period_range_id(start_norm, end_norm)
    prev_range_txt = _format_period_range_id(prev_start, prev_end)
    empty_reason = ""
    if not series:
        empty_reason = (
            f"Data perdagangan pada periode pembanding tahun lalu ({prev_range_txt}) "
            "belum tersedia untuk menghitung pertumbuhan YoY."
        )

    meta = {
        "mode": "same_period",
        "label": "Periode Sama Tahun Lalu",
        "comparison_note": (
            f"Membandingkan rata-rata periode {cur_range_txt} terhadap periode yang sama "
            f"tahun lalu ({prev_range_txt})."
        ),
        "empty_reason": empty_reason,
        "has_ytd": False,
        "years_included": [label] if series else [],
        "skipped_baseline_year": None,
    }
    return series, meta


def _build_yoy_series(
    work: pd.DataFrame,
    df_ref: pd.DataFrame | None,
    range_key: str,
    axis_start: pd.Timestamp,
    axis_end: pd.Timestamp,
    as_of_dt: pd.Timestamp | None = None,
) -> tuple[list, dict]:
    start_norm = pd.to_datetime(axis_start).normalize()
    end_norm = pd.to_datetime(axis_end).normalize()
    if start_norm > end_norm:
        start_norm, end_norm = end_norm, start_norm
    yoy_source = df_ref if (df_ref is not None and not df_ref.empty) else work
    active_komoditas = set(work["komoditas"].unique().tolist())
    if _should_use_calendar_yoy(start_norm, end_norm, range_key):
        return _yoy_calendar_series(
            work,
            yoy_source,
            active_komoditas,
            start_norm,
            end_norm,
            as_of_dt=as_of_dt,
        )
    return _yoy_period_series(work, yoy_source, active_komoditas, start_norm, end_norm)
