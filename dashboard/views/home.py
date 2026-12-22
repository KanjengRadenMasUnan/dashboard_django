import pandas as pd
from ..models import BeritaKomoditas, KomoditasKurs
from ..services.data_pipeline import (
    _format_date_id,
    _format_period_range_id,
    _range_key_label,
    build_charts_payload,
    clean_raw_dataframe,
    compute_bento_summary,
    compute_kpis,
    fmt_id,
    fmt_id_signed,
    get_commodity_meta,
)
from ..services.news_ml import analyze_commodity_on_click, sync_latest_market_and_news
from ..services.repository import upsert_komoditas_dataframe
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone as dj_timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from .common import _get_filtered_dataframe, logger


@login_required
def index_view(request):
    df, df_window, filter_ctx, df_ref = _get_filtered_dataframe(
        request, default_komoditas="Emas", return_ref=True
    )
    kpis = compute_kpis(df)
    axis_start_dt = pd.to_datetime(filter_ctx["start_date"]) if filter_ctx["start_date"] else None
    axis_end_dt = pd.to_datetime(filter_ctx["end_date"]) if filter_ctx["end_date"] else None
    as_of_dt = pd.Timestamp(dj_timezone.localdate()).normalize()
    charts_payload = build_charts_payload(
        df,
        filter_ctx["komoditas"],
        df_ref=df_ref,
        range_key=filter_ctx["range_key"],
        axis_start_dt=axis_start_dt,
        axis_end_dt=axis_end_dt,
        kategori=filter_ctx["kategori"],
        tahun=filter_ctx["tahun"],
        as_of_dt=as_of_dt,
    )
    if not charts_payload and filter_ctx["start_date"] and filter_ctx["end_date"]:
        range_label = _range_key_label(filter_ctx["range_key"], filter_ctx["tahun"])
        charts_payload = {
            "chart_meta": {
                "range_key": filter_ctx["range_key"],
                "range_label": range_label,
                "start_date": filter_ctx["start_date"],
                "end_date": filter_ctx["end_date"],
                "start_date_fmt": _format_date_id(axis_start_dt),
                "end_date_fmt": _format_date_id(axis_end_dt),
                "period_label": f"{range_label} • {_format_period_range_id(axis_start_dt, axis_end_dt)}",
                "kategori": filter_ctx["kategori"],
                "komoditas": filter_ctx["komoditas"],
                "is_single_commodity": filter_ctx["komoditas"] != "Semua",
                "trading_days": 0,
                "norm_granularity": "",
                "has_data": False,
                "empty_reason": "Tidak ada hari perdagangan pada rentang tanggal yang dipilih.",
            },
            "bar_series": [],
            "norm_series": [],
            "dist_series": [],
            "scatter_series": [],
        }
    bento = compute_bento_summary(df_window, df)
    active_meta = get_commodity_meta(filter_ctx["komoditas"])

    recent_rows = []
    extreme_rows = []
    if not df.empty:
        tail_df = df.sort_values(["tanggal", "komoditas"], ascending=[False, True]).head(5)
        for _, r in tail_df.iterrows():
            raw_ret = r["daily_return_komoditas_pct"]
            ret_val = 0.0 if pd.isna(raw_ret) else float(raw_ret)
            meta = get_commodity_meta(r["komoditas"])
            recent_rows.append(
                {
                    "tanggal": r["tanggal"].strftime("%d %b %Y"),
                    "tanggal_iso": r["tanggal"].strftime("%Y-%m-%d"),
                    "kategori": r["kategori"],
                    "komoditas": r["komoditas"],
                    "ticker": meta["ticker"],
                    "image": meta["image"],
                    "kurs_usd_idr": fmt_id(r["kurs_usd_idr"], 2),
                    "harga_usd": fmt_id(r["harga_usd"], 2),
                    "harga_idr": fmt_id(r["harga_idr"], 0),
                    "daily_return": round(ret_val, 2),
                    "daily_return_fmt": fmt_id_signed(ret_val, 2),
                }
            )

        vol_df = df.dropna(subset=["daily_return_komoditas_pct"]).copy()
        vol_df["abs_ret"] = vol_df["daily_return_komoditas_pct"].abs()
        top_vol_df = vol_df.sort_values("abs_ret", ascending=False).head(5)
        for _, r in top_vol_df.iterrows():
            ret_val = float(r["daily_return_komoditas_pct"])
            meta = get_commodity_meta(r["komoditas"])
            extreme_rows.append(
                {
                    "tanggal": r["tanggal"].strftime("%d %b %Y"),
                    "tanggal_iso": r["tanggal"].strftime("%Y-%m-%d"),
                    "kategori": r["kategori"],
                    "komoditas": r["komoditas"],
                    "ticker": meta["ticker"],
                    "image": meta["image"],
                    "kurs_usd_idr": fmt_id(r["kurs_usd_idr"], 2),
                    "harga_usd": fmt_id(r["harga_usd"], 2),
                    "harga_idr": fmt_id(r["harga_idr"], 0),
                    "daily_return": round(ret_val, 2),
                    "daily_return_fmt": fmt_id_signed(ret_val, 2),
                }
            )

    context = {
        "active_page": "dashboard",
        "filters": filter_ctx,
        "active_meta": active_meta,
        "total_news_count": BeritaKomoditas.objects.count(),
        "kpis": kpis,
        "bento": bento,
        "charts_payload": charts_payload,
        "recent_rows": recent_rows,
        "extreme_rows": extreme_rows,
    }
    return render(request, "dashboard/index.html", context)


@login_required
@require_POST
def sync_latest_view(request):
    try:
        res = sync_latest_market_and_news()
        latest_df = res.get("latest_price_df")
        db_processed = 0
        db_new_rows = 0
        skipped_future = 0
        latest_date_display = res.get("latest_date") or "-"

        if latest_df is not None and not latest_df.empty:
            df_clean = clean_raw_dataframe(latest_df)
            db_processed, db_new_rows, skipped_future, latest_iso = upsert_komoditas_dataframe(
                df_clean,
                update_conflicts=True,
                max_date=dj_timezone.localdate(),
            )
            if latest_iso:
                latest_date_display = latest_iso

        extra_note = (
            f" ({skipped_future} baris bertanggal masa depan dilewati)."
            if skipped_future > 0
            else ""
        )
        messages.success(
            request,
            f"Sinkronisasi selesai: {db_processed} baris harga diproses ke database "
            f"({db_new_rows} baris baru; {res.get('price_rows_added', 0)} baru di CSV), "
            f"{res.get('news_saved', 0)} berita baru disimpan. "
            f"Tanggal terbaru: {latest_date_display}.{extra_note}",
        )
    except Exception:
        logger.exception("Gagal menyinkronkan data harga dan berita terbaru.")
        messages.error(request, "Gagal menyinkronkan data dan berita terbaru. Periksa koneksi atau log server.")

    referer = request.META.get("HTTP_REFERER", "")
    if referer and url_has_allowed_host_and_scheme(
        referer,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(referer)
    return redirect("index")


@login_required
def analyze_news_view(request):
    komoditas = (request.GET.get("komoditas") or "").strip()
    tanggal_str = (request.GET.get("tanggal") or "").strip()

    if not komoditas or komoditas == "Semua":
        return JsonResponse(
            {"error": "Pilih satu komoditas spesifik untuk dianalisis."},
            status=400,
        )

    today = dj_timezone.localdate()
    qs = KomoditasKurs.objects.filter(
        komoditas=komoditas,
        tanggal__lte=today,
    ).values("tanggal", "harga_idr", "harga_usd", "kurs_usd_idr")

    parsed_target = pd.to_datetime(tanggal_str, errors="coerce") if tanggal_str else pd.NaT
    if pd.notna(parsed_target):
        if parsed_target.tzinfo is not None:
            parsed_target = parsed_target.tz_convert("Asia/Jakarta").tz_localize(None)
        target_dt = min(parsed_target.date(), today)
        rows = list(qs.filter(tanggal__lte=target_dt).order_by("-tanggal")[:2])
        if not rows:
            rows = list(qs.order_by("-tanggal")[:2])
    else:
        rows = list(qs.order_by("-tanggal")[:2])

    if not rows:
        return JsonResponse(
            {"error": f"Data harga untuk {komoditas} tidak ditemukan di database."},
            status=404,
        )

    target_row = rows[0]
    prev_row = rows[1] if len(rows) > 1 else None

    if prev_row is not None:
        ret_idr = (
            ((target_row["harga_idr"] - prev_row["harga_idr"]) / prev_row["harga_idr"]) * 100.0
            if prev_row["harga_idr"] > 0
            else 0.0
        )
        ret_usd = (
            ((target_row["harga_usd"] - prev_row["harga_usd"]) / prev_row["harga_usd"]) * 100.0
            if prev_row["harga_usd"] > 0
            else 0.0
        )
        ret_kurs = (
            ((target_row["kurs_usd_idr"] - prev_row["kurs_usd_idr"]) / prev_row["kurs_usd_idr"]) * 100.0
            if prev_row["kurs_usd_idr"] > 0
            else 0.0
        )
    else:
        ret_idr = 0.0
        ret_usd = 0.0
        ret_kurs = 0.0

    result = analyze_commodity_on_click(
        komoditas=komoditas,
        tanggal_iso=target_row["tanggal"].strftime("%Y-%m-%d"),
        ret_idr=float(ret_idr),
        ret_usd=float(ret_usd),
        ret_kurs=float(ret_kurs),
    )
    result["harga_idr"] = fmt_id(target_row["harga_idr"], 0)
    result["harga_usd"] = fmt_id(target_row["harga_usd"], 2)
    result["kurs_usd_idr"] = fmt_id(target_row["kurs_usd_idr"], 2)
    result["total_berita_db"] = BeritaKomoditas.objects.count()
    return JsonResponse(result)
