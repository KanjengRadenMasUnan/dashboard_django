import logging
import pandas as pd
from ..models import KomoditasKurs
from ..services.data_pipeline import enrich_dataframe, reanchor_norm_index
from django.utils import timezone as dj_timezone


logger = logging.getLogger(__name__)


MAX_CSV_UPLOAD_BYTES = 5 * 1024 * 1024


def _csv_safe_cell(value) -> str:
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def _get_filtered_dataframe(
    request,
    default_komoditas: str = "Semua",
    return_ref: bool = False,
    include_window: bool = True,
):
    today = dj_timezone.localdate()
    today_dt = pd.Timestamp(today).normalize()
    today_str = today_dt.strftime("%Y-%m-%d")

    qs = (
        KomoditasKurs.objects.filter(tanggal__lte=today)
        .order_by("tanggal", "komoditas")
        .values("tanggal", "kategori", "komoditas", "kurs_usd_idr", "harga_usd")
    )
    df_all = pd.DataFrame(list(qs))
    if df_all.empty:
        empty_ctx = {
            "start_date": "",
            "end_date": "",
            "min_date": "",
            "max_date": today_str,
            "range_key": "ALL",
            "tahun": "Semua",
            "tahun_list": [],
            "kategori": "Semua",
            "komoditas": "Semua",
            "kategori_list": [],
            "komoditas_list": [],
        }
        if return_ref:
            return df_all, df_all, empty_ctx, df_all
        return df_all, df_all, empty_ctx

    df_all_enriched = enrich_dataframe(df_all)
    data_min_dt = df_all_enriched["tanggal"].min()
    min_allowed_dt = pd.Timestamp(year=data_min_dt.year, month=1, day=1)
    min_date = min_allowed_dt.strftime("%Y-%m-%d")
    max_date = today_str
    tahun_list = [str(int(y)) for y in sorted(df_all_enriched["tahun"].unique().tolist(), reverse=True)]
    valid_years_str = set(tahun_list)

    range_key = (request.GET.get("range") or "").strip().upper()
    tahun_param = (request.GET.get("tahun") or "").strip().replace(".", "").replace(",", "")
    range_days_map = {
        "1W": 7,
        "1M": 30,
        "3M": 90,
        "6M": 180,
        "1Y": 365,
        "3Y": 1095,
        "5Y": 1825,
    }

    if tahun_param in valid_years_str:
        year_int = int(tahun_param)
        start_dt = max(min_allowed_dt, pd.Timestamp(year=year_int, month=1, day=1))
        end_dt = min(pd.Timestamp(year=year_int, month=12, day=31), today_dt)
        range_key = "YEAR"
        tahun = tahun_param
    elif range_key in range_days_map:
        start_dt = max(min_allowed_dt, today_dt - pd.Timedelta(days=range_days_map[range_key]))
        end_dt = today_dt
        tahun = "Semua"
    elif range_key == "ALL":
        start_dt = data_min_dt
        end_dt = today_dt
        tahun = "Semua"
    else:
        parsed_start = pd.to_datetime(request.GET.get("start_date"), errors="coerce")
        parsed_end = pd.to_datetime(request.GET.get("end_date"), errors="coerce")
        if pd.isna(parsed_start):
            start_dt = data_min_dt
        elif parsed_start.tzinfo is not None:
            start_dt = parsed_start.tz_convert("Asia/Jakarta").tz_localize(None).normalize()
        else:
            start_dt = parsed_start.normalize()

        if pd.isna(parsed_end):
            end_dt = today_dt
        elif parsed_end.tzinfo is not None:
            end_dt = parsed_end.tz_convert("Asia/Jakarta").tz_localize(None).normalize()
        else:
            end_dt = parsed_end.normalize()

        if start_dt > end_dt:
            start_dt, end_dt = end_dt, start_dt

        start_dt = max(min_allowed_dt, min(start_dt, today_dt))
        end_dt = max(min_allowed_dt, min(end_dt, today_dt))

        range_key = "ALL" if (start_dt == data_min_dt and end_dt == today_dt) else "CUSTOM"
        tahun = "Semua"

    start_date = start_dt.strftime("%Y-%m-%d")
    end_date = end_dt.strftime("%Y-%m-%d")

    kategori = (request.GET.get("kategori") or "").strip() or "Semua"
    komoditas = (request.GET.get("komoditas") or "").strip() or default_komoditas

    kategori_list = sorted(df_all_enriched["kategori"].unique().tolist())

    df_date_window = df_all_enriched[
        (df_all_enriched["tanggal"] >= start_dt)
        & (df_all_enriched["tanggal"] <= end_dt)
    ].copy()

    if include_window:
        df_window_enriched = reanchor_norm_index(df_date_window) if not df_date_window.empty else df_date_window
        df_filtered = df_window_enriched
    else:
        df_window_enriched = pd.DataFrame()
        df_filtered = df_date_window

    if kategori != "Semua" and kategori in kategori_list:
        df_filtered = df_filtered[df_filtered["kategori"] == kategori]
    else:
        kategori = "Semua"

    komoditas_list = sorted(df_filtered["komoditas"].unique().tolist())
    if komoditas != "Semua" and komoditas in komoditas_list:
        df_filtered = df_filtered[df_filtered["komoditas"] == komoditas]
    else:
        komoditas = "Semua"

    filter_ctx = {
        "start_date": start_date,
        "end_date": end_date,
        "min_date": min_date,
        "max_date": max_date,
        "range_key": range_key,
        "tahun": tahun,
        "tahun_list": tahun_list,
        "kategori": kategori,
        "komoditas": komoditas,
        "kategori_list": kategori_list,
        "komoditas_list": komoditas_list,
    }
    if return_ref:
        df_ref = df_all_enriched
        if kategori != "Semua":
            df_ref = df_ref[df_ref["kategori"] == kategori]
        if komoditas != "Semua":
            df_ref = df_ref[df_ref["komoditas"] == komoditas]
        return df_filtered, df_window_enriched, filter_ctx, df_ref
    return df_filtered, df_window_enriched, filter_ctx
