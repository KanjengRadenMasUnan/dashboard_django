import csv
from io import BytesIO, StringIO
import logging
from pathlib import Path
from xml.sax.saxutils import escape
import pandas as pd
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone as dj_timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import BeritaKomoditas, KomoditasKurs
from .services.data_pipeline import (
    build_charts_payload,
    clean_raw_dataframe,
    compute_bento_summary,
    compute_eda,
    compute_insights,
    compute_kpis,
    enrich_dataframe,
    fmt_id,
    fmt_id_signed,
    get_commodity_meta,
    reanchor_norm_index,
)
from .services.news_ml import analyze_commodity_on_click, sync_latest_market_and_news
from .services.repository import upsert_komoditas_dataframe

logger = logging.getLogger(__name__)
MAX_CSV_UPLOAD_BYTES = 5 * 1024 * 1024


def _csv_safe_cell(value) -> str:
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def login_view(request):
    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        if not username or not password:
            messages.error(request, "Username dan password wajib diisi.")
            return render(request, "dashboard/login.html")

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            next_url = request.POST.get("next") or request.GET.get("next") or ""
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect("index")
        messages.error(request, "Username atau password salah.")

    return render(request, "dashboard/login.html")


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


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
        "1M": 30,
        "3M": 90,
        "6M": 180,
        "1Y": 365,
        "3Y": 1095,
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


@login_required
def index_view(request):
    df, df_window, filter_ctx, df_ref = _get_filtered_dataframe(
        request, default_komoditas="Emas", return_ref=True
    )
    kpis = compute_kpis(df)
    axis_start_dt = pd.to_datetime(filter_ctx["start_date"]) if filter_ctx["start_date"] else None
    axis_end_dt = pd.to_datetime(filter_ctx["end_date"]) if filter_ctx["end_date"] else None
    charts_payload = build_charts_payload(
        df,
        filter_ctx["komoditas"],
        df_ref=df_ref,
        range_key=filter_ctx["range_key"],
        axis_start_dt=axis_start_dt,
        axis_end_dt=axis_end_dt,
    )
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

@login_required
@require_POST
def upload_csv_view(request):
    if not request.user.is_staff:
        messages.error(request, "Hanya akun staf atau admin yang dapat mengunggah dataset CSV.")
        return redirect("index")

    csv_file = request.FILES.get("csv_file")
    if not csv_file:
        messages.error(request, "File CSV belum dipilih.")
        return redirect("index")

    if Path(csv_file.name).suffix.lower() != ".csv":
        messages.error(request, "Format file harus berekstensi .csv.")
        return redirect("index")

    if csv_file.size is not None and csv_file.size > MAX_CSV_UPLOAD_BYTES:
        messages.error(request, "Ukuran file CSV melebihi batas maksimal 5 MB.")
        return redirect("index")

    try:
        raw_bytes = csv_file.read(MAX_CSV_UPLOAD_BYTES + 1)
        if not raw_bytes:
            raise ValueError("File CSV kosong.")
        if len(raw_bytes) > MAX_CSV_UPLOAD_BYTES:
            raise ValueError("Ukuran file CSV melebihi batas maksimal 5 MB.")

        text_data = raw_bytes.decode("utf-8-sig")
        if not text_data.strip():
            raise ValueError("File CSV kosong.")

        sample = text_data[:4096]
        first_line = next((line for line in sample.splitlines() if line.strip()), "")
        try:
            sep = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
        except csv.Error:
            sep = ";" if first_line.count(";") > first_line.count(",") else ","

        df_raw = pd.read_csv(StringIO(text_data), sep=sep)
        df_clean = clean_raw_dataframe(df_raw)
        if df_clean.empty:
            raise ValueError("Tidak ada baris valid yang dapat diimpor dari file CSV.")

        processed, added_count, skipped_future, _ = upsert_komoditas_dataframe(
            df_clean,
            update_conflicts=True,
            max_date=dj_timezone.localdate(),
        )
        if processed == 0 and skipped_future > 0:
            raise ValueError("Seluruh baris pada CSV memiliki tanggal di masa depan.")

        extra_note = (
            f" {skipped_future} baris bertanggal masa depan dilewati."
            if skipped_future > 0
            else ""
        )
        messages.success(
            request,
            f"Pipeline Pandas berhasil memproses {processed} baris bersih ({added_count} baris baru ditambahkan).{extra_note}",
        )
    except UnicodeDecodeError:
        messages.error(request, "Encoding file CSV harus UTF-8.")
    except pd.errors.EmptyDataError:
        messages.error(request, "File CSV kosong atau tidak memiliki header yang valid.")
    except (ValueError, pd.errors.ParserError) as exc:
        messages.error(request, f"Gagal memproses CSV: {exc}")
    except Exception:
        logger.exception("Gagal menyimpan hasil unggah CSV ke database.")
        messages.error(request, "Terjadi kesalahan internal saat memproses file CSV.")

    return redirect("index")


@login_required
def export_csv_view(request):
    df, _, _ = _get_filtered_dataframe(request, include_window=False)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="laporan_kurs_komoditas.csv"'

    writer = csv.writer(response)
    writer.writerow(
        [
            "Tanggal",
            "Tahun",
            "Bulan",
            "Kategori",
            "Komoditas",
            "Kurs_USD_IDR",
            "Harga_USD",
            "Harga_IDR",
            "Daily_Return_Kurs_Pct",
            "Daily_Return_Komoditas_Pct",
        ]
    )
    if not df.empty:
        export_cols = [
            "tanggal",
            "tahun",
            "bulan",
            "kategori",
            "komoditas",
            "kurs_usd_idr",
            "harga_usd",
            "harga_idr",
            "daily_return_kurs_pct",
            "daily_return_komoditas_pct",
        ]
        for (
            tanggal,
            tahun,
            bulan,
            kategori,
            komoditas,
            kurs_usd_idr,
            harga_usd,
            harga_idr,
            ret_kurs,
            ret_kom,
        ) in df[export_cols].itertuples(index=False, name=None):
            writer.writerow(
                [
                    tanggal.strftime("%Y-%m-%d"),
                    int(tahun),
                    int(bulan),
                    _csv_safe_cell(kategori),
                    _csv_safe_cell(komoditas),
                    round(float(kurs_usd_idr), 2),
                    round(float(harga_usd), 4),
                    round(float(harga_idr), 2),
                    "" if pd.isna(ret_kurs) else round(float(ret_kurs), 4),
                    "" if pd.isna(ret_kom) else round(float(ret_kom), 4),
                ]
            )
    return response


@login_required
def export_pdf_view(request):
    df, _, filter_ctx = _get_filtered_dataframe(request, include_window=False)
    kpis = compute_kpis(df)
    insights = compute_insights(df)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Laporan Analitik Nilai Tukar USD/IDR & Harga Komoditas Global", styles["Title"]))
    elements.append(
        Paragraph(
            f"Periode: {escape(filter_ctx['start_date'] or '-')} s.d. {escape(filter_ctx['end_date'] or '-')} | "
            f"Kategori: {escape(filter_ctx['kategori'])} | Komoditas: {escape(filter_ctx['komoditas'])}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 14))

    if kpis["is_multi_commodity"]:
        harga_label = "Rata-rata Indeks Harga (Base=100)"
        harga_value = kpis["avg_norm_index_fmt"]
    else:
        harga_label = "Rata-rata Harga Konversi (IDR)"
        harga_value = f"Rp {kpis['avg_harga_idr_fmt']}"

    kpi_data = [
        ["Indikator Utama (KPI)", "Nilai"],
        ["Rata-rata Kurs USD/IDR", f"Rp {kpis['avg_kurs_fmt']}"],
        ["Perubahan Kurs Periode Terpilih", f"{kpis['kurs_change_pct_fmt']}%"],
        [harga_label, harga_value],
        ["Korelasi Kurs vs IDR (Level / Return)", f"r = {kpis['corr_pearson_fmt']} / {kpis['corr_return_pearson_fmt']}"],
        ["Volatilitas Harian Tertinggi", f"{kpis['max_volatility_pct_fmt']}% ({kpis['max_volatility_label']})"],
    ]

    kpi_table = Table(kpi_data, colWidths=[240, 260])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Ringkasan Insight Analitik", styles["Heading2"]))
    if insights:
        for item in insights:
            elements.append(Paragraph(f"<b>{escape(item['judul'])}</b> ({escape(item['angka'])})", styles["Normal"]))
            elements.append(Paragraph(escape(item["temuan"]), styles["Normal"]))
            elements.append(Spacer(1, 8))
    else:
        elements.append(Paragraph("Belum ada data pada filter aktif untuk menghasilkan insight.", styles["Normal"]))

    doc.build(elements)
    buffer.seek(0)

    response = HttpResponse(buffer, content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="ringkasan_kurs_komoditas.pdf"'
    return response


@login_required
def eda_view(request):
    df, _, filter_ctx = _get_filtered_dataframe(request, include_window=False)
    eda_data = compute_eda(df)
    context = {
        "active_page": "eda",
        "filters": filter_ctx,
        "eda": eda_data,
    }
    return render(request, "dashboard/eda.html", context)


@login_required
def insight_view(request):
    df, _, filter_ctx = _get_filtered_dataframe(request, include_window=False)
    insights = compute_insights(df)
    context = {
        "active_page": "insight",
        "filters": filter_ctx,
        "insights": insights,
    }
    return render(request, "dashboard/insight.html", context)


@login_required
def about_view(request):
    total_records = KomoditasKurs.objects.filter(tanggal__lte=dj_timezone.localdate()).count()
    context = {
        "active_page": "about",
        "total_records": fmt_id(total_records, 0),
    }
    return render(request, "dashboard/about.html", context)