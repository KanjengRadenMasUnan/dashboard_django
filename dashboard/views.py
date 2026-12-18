import csv
from io import BytesIO
from xml.sax.saxutils import escape
import pandas as pd
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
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
)
from .services.news_ml import analyze_commodity_on_click, sync_latest_market_and_news


def login_view(request):
    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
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
        messages.error(request, "Username atau password salah. Gunakan admin / admin123.")

    return render(request, "dashboard/login.html")


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


def _get_filtered_dataframe(request, default_komoditas: str = "Semua", return_ref: bool = False):
    qs = KomoditasKurs.objects.all().values(
        "tanggal", "tahun", "bulan", "kategori", "komoditas", "kurs_usd_idr", "harga_usd", "harga_idr"
    )
    df_all = pd.DataFrame(list(qs))
    if df_all.empty:
        empty_ctx = {
            "start_date": "",
            "end_date": "",
            "min_date": "",
            "max_date": "",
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

    df_all["tanggal"] = pd.to_datetime(df_all["tanggal"]).dt.normalize()
    df_all["tahun"] = df_all["tanggal"].dt.year.astype(int)
    min_dt = df_all["tanggal"].min()
    max_dt = df_all["tanggal"].max()
    min_date = min_dt.strftime("%Y-%m-%d")
    max_date = max_dt.strftime("%Y-%m-%d")
    tahun_list = [str(int(y)) for y in sorted(df_all["tahun"].unique().tolist(), reverse=True)]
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
        df_year = df_all[df_all["tahun"] == int(tahun_param)]
        start_dt = df_year["tanggal"].min()
        end_dt = df_year["tanggal"].max()
        range_key = "YEAR"
        tahun = tahun_param
    elif range_key in range_days_map:
        start_dt = max(min_dt, max_dt - pd.Timedelta(days=range_days_map[range_key]))
        end_dt = max_dt
        tahun = "Semua"
    elif range_key == "ALL":
        start_dt = min_dt
        end_dt = max_dt
        tahun = "Semua"
    else:
        parsed_start = pd.to_datetime(request.GET.get("start_date"), errors="coerce")
        parsed_end = pd.to_datetime(request.GET.get("end_date"), errors="coerce")
        start_dt = (
            min_dt
            if pd.isna(parsed_start)
            else (parsed_start.tz_localize(None) if parsed_start.tzinfo is not None else parsed_start).normalize()
        )
        end_dt = (
            max_dt
            if pd.isna(parsed_end)
            else (parsed_end.tz_localize(None) if parsed_end.tzinfo is not None else parsed_end).normalize()
        )

        if start_dt > end_dt:
            start_dt, end_dt = end_dt, start_dt

        start_dt = max(min_dt, min(start_dt, max_dt))
        end_dt = max(min_dt, min(end_dt, max_dt))

        range_key = "ALL" if (start_dt == min_dt and end_dt == max_dt) else "CUSTOM"
        tahun = "Semua"

    start_date = start_dt.strftime("%Y-%m-%d")
    end_date = end_dt.strftime("%Y-%m-%d")

    kategori = (request.GET.get("kategori") or "").strip() or "Semua"
    komoditas = (request.GET.get("komoditas") or "").strip() or default_komoditas

    kategori_list = sorted(df_all["kategori"].unique().tolist())

    df_date_window = df_all[
        (df_all["tanggal"] >= start_dt)
        & (df_all["tanggal"] <= end_dt)
    ].copy()

    df_filtered = df_date_window.copy()
    if kategori != "Semua" and kategori in kategori_list:
        df_filtered = df_filtered[df_filtered["kategori"] == kategori]
    else:
        kategori = "Semua"

    komoditas_list = sorted(df_filtered["komoditas"].unique().tolist())
    if komoditas != "Semua" and komoditas in komoditas_list:
        df_filtered = df_filtered[df_filtered["komoditas"] == komoditas]
    else:
        komoditas = "Semua"

    df_window_enriched = enrich_dataframe(df_date_window) if not df_date_window.empty else df_date_window
    df_enriched = enrich_dataframe(df_filtered) if not df_filtered.empty else df_filtered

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
        df_ref = df_all.copy()
        if kategori != "Semua":
            df_ref = df_ref[df_ref["kategori"] == kategori]
        if komoditas != "Semua":
            df_ref = df_ref[df_ref["komoditas"] == komoditas]
        df_ref_enriched = enrich_dataframe(df_ref) if not df_ref.empty else df_ref
        return df_enriched, df_window_enriched, filter_ctx, df_ref_enriched
    return df_enriched, df_window_enriched, filter_ctx


@login_required
def index_view(request):
    df, df_window, filter_ctx, df_ref = _get_filtered_dataframe(
        request, default_komoditas="Emas", return_ref=True
    )
    kpis = compute_kpis(df)
    charts_payload = build_charts_payload(df, filter_ctx["komoditas"], df_ref=df_ref)
    bento = compute_bento_summary(df_window, df)

    source_cards = df_window if not df_window.empty else df
    latest_date_map = {}
    if not source_cards.empty:
        for kom_name, grp in source_cards.groupby("komoditas"):
            latest_date_map[kom_name] = grp["tanggal"].max().strftime("%Y-%m-%d")

    for card in bento["commodity_cards"]:
        card["latest_iso"] = latest_date_map.get(card["nama"], "")

    active_latest_iso = ""
    if filter_ctx["komoditas"] != "Semua" and not df.empty:
        active_latest_iso = df["tanggal"].max().strftime("%Y-%m-%d")

    active_meta = get_commodity_meta(filter_ctx["komoditas"])

    recent_rows = []
    extreme_rows = []
    source_recent = df_window if not df_window.empty else df
    if not source_recent.empty:
        tail_df = source_recent.sort_values(["tanggal", "komoditas"], ascending=[False, True]).head(5)
        for _, r in tail_df.iterrows():
            ret_val = float(r["daily_return_komoditas_pct"])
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

        vol_df = source_recent.copy()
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
        "active_latest_iso": active_latest_iso,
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
        db_upserted = 0

        if latest_df is not None and not latest_df.empty:
            with transaction.atomic():
                for _, row in latest_df.iterrows():
                    dt = pd.to_datetime(row["Tanggal"]).date()
                    harga_usd = float(row["Harga_USD"])
                    kurs_usd_idr = float(row["Kurs_USD_IDR"])
                    KomoditasKurs.objects.update_or_create(
                        tanggal=dt,
                        komoditas=str(row["Komoditas"]).strip(),
                        defaults={
                            "tahun": int(dt.year),
                            "bulan": int(dt.month),
                            "kategori": str(row["Kategori"]).strip(),
                            "kurs_usd_idr": kurs_usd_idr,
                            "harga_usd": harga_usd,
                            "harga_idr": harga_usd * kurs_usd_idr,
                        },
                    )
                    db_upserted += 1

        messages.success(
            request,
            f"Sinkronisasi selesai: {db_upserted} baris harga diproses ke database "
            f"({res.get('price_rows_added', 0)} baru di CSV), "
            f"{res.get('news_saved', 0)} berita baru disimpan. "
            f"Tanggal terbaru: {res.get('latest_date') or '-'}.",
        )
    except Exception as exc:
        messages.error(request, f"Gagal menyinkronkan data & berita terbaru: {exc}")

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

    qs = KomoditasKurs.objects.filter(komoditas=komoditas).order_by("tanggal")
    if not qs.exists():
        return JsonResponse(
            {"error": f"Data harga untuk {komoditas} tidak ditemukan di database."},
            status=404,
        )

    target_row = None
    if tanggal_str:
        try:
            target_dt = pd.to_datetime(tanggal_str).date()
            target_row = qs.filter(tanggal=target_dt).first()
            if target_row is None:
                target_row = qs.filter(tanggal__lte=target_dt).order_by("-tanggal").first()
        except Exception:
            target_row = None

    if target_row is None:
        target_row = qs.last()

    prev_row = qs.filter(tanggal__lt=target_row.tanggal).order_by("-tanggal").first()

    if prev_row is not None:
        ret_idr = (
            ((target_row.harga_idr - prev_row.harga_idr) / prev_row.harga_idr) * 100.0
            if prev_row.harga_idr > 0
            else 0.0
        )
        ret_usd = (
            ((target_row.harga_usd - prev_row.harga_usd) / prev_row.harga_usd) * 100.0
            if prev_row.harga_usd > 0
            else 0.0
        )
        ret_kurs = (
            ((target_row.kurs_usd_idr - prev_row.kurs_usd_idr) / prev_row.kurs_usd_idr) * 100.0
            if prev_row.kurs_usd_idr > 0
            else 0.0
        )
    else:
        ret_idr = 0.0
        ret_usd = 0.0
        ret_kurs = 0.0

    result = analyze_commodity_on_click(
        komoditas=komoditas,
        tanggal_iso=target_row.tanggal.strftime("%Y-%m-%d"),
        ret_idr=float(ret_idr),
        ret_usd=float(ret_usd),
        ret_kurs=float(ret_kurs),
    )
    result["harga_idr"] = fmt_id(target_row.harga_idr, 0)
    result["harga_usd"] = fmt_id(target_row.harga_usd, 2)
    result["kurs_usd_idr"] = fmt_id(target_row.kurs_usd_idr, 2)
    result["total_berita_db"] = BeritaKomoditas.objects.count()
    return JsonResponse(result)


@login_required
@require_POST
def upload_csv_view(request):
    csv_file = request.FILES.get("csv_file")
    if not csv_file:
        messages.error(request, "File CSV belum dipilih.")
        return redirect("index")

    try:
        df_raw = pd.read_csv(csv_file)
        df_clean = clean_raw_dataframe(df_raw)
        if df_clean.empty:
            raise ValueError("Tidak ada baris valid yang dapat diimpor dari file CSV.")

        objs = []
        for _, row in df_clean.iterrows():
            dt = row["tanggal"].date()
            harga_usd = float(row["harga_usd"])
            kurs_usd_idr = float(row["kurs_usd_idr"])
            objs.append(
                KomoditasKurs(
                    tanggal=dt,
                    tahun=int(dt.year),
                    bulan=int(dt.month),
                    kategori=row["kategori"],
                    komoditas=row["komoditas"],
                    kurs_usd_idr=kurs_usd_idr,
                    harga_usd=harga_usd,
                    harga_idr=harga_usd * kurs_usd_idr,
                )
            )

        with transaction.atomic():
            KomoditasKurs.objects.all().delete()
            KomoditasKurs.objects.bulk_create(objs, batch_size=1000)

        messages.success(
            request,
            f"Pipeline Pandas berhasil memproses dan menyimpan {len(objs)} baris bersih ke database.",
        )
    except Exception as exc:
        messages.error(request, f"Gagal memproses CSV: {exc}")

    return redirect("index")


@login_required
def export_csv_view(request):
    df, _, _ = _get_filtered_dataframe(request)
    response = HttpResponse(content_type="text/csv")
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
        for _, r in df.iterrows():
            writer.writerow(
                [
                    r["tanggal"].strftime("%Y-%m-%d"),
                    r["tahun"],
                    r["bulan"],
                    r["kategori"],
                    r["komoditas"],
                    round(r["kurs_usd_idr"], 2),
                    round(r["harga_usd"], 4),
                    round(r["harga_idr"], 2),
                    round(r["daily_return_kurs_pct"], 4),
                    round(r["daily_return_komoditas_pct"], 4),
                ]
            )
    return response


@login_required
def export_pdf_view(request):
    df, _, filter_ctx = _get_filtered_dataframe(request)
    kpis = compute_kpis(df)
    insights = compute_insights(df)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Laporan Analitik Nilai Tukar USD/IDR & Harga Komoditas Global", styles["Title"]))
    elements.append(
        Paragraph(
            f"Periode: {escape(filter_ctx['start_date'])} s.d. {escape(filter_ctx['end_date'])} | "
            f"Kategori: {escape(filter_ctx['kategori'])} | Komoditas: {escape(filter_ctx['komoditas'])}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 14))

    kpi_data = [
        ["Indikator Utama (KPI)", "Nilai"],
        ["Rata-rata Kurs USD/IDR", f"Rp {kpis['avg_kurs_fmt']}"],
        ["Perubahan Kurs Periode Terpilih", f"{fmt_id_signed(kpis['kurs_change_pct'], 2)}%"],
        ["Rata-rata Harga Konversi (IDR)", f"Rp {kpis['avg_harga_idr_fmt']}"],
        ["Volatilitas Harian Tertinggi", f"{fmt_id(kpis['max_volatility_pct'], 2)}% ({kpis['max_volatility_label']})"],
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
    for item in insights:
        elements.append(Paragraph(f"<b>{escape(item['judul'])}</b> ({escape(item['angka'])})", styles["Normal"]))
        elements.append(Paragraph(escape(item["temuan"]), styles["Normal"]))
        elements.append(Spacer(1, 8))

    doc.build(elements)
    buffer.seek(0)

    response = HttpResponse(buffer, content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="ringkasan_kurs_komoditas.pdf"'
    return response


@login_required
def eda_view(request):
    df, _, filter_ctx = _get_filtered_dataframe(request)
    eda_data = compute_eda(df)
    context = {
        "active_page": "eda",
        "filters": filter_ctx,
        "eda": eda_data,
    }
    return render(request, "dashboard/eda.html", context)


@login_required
def insight_view(request):
    df, _, filter_ctx = _get_filtered_dataframe(request)
    insights = compute_insights(df)
    context = {
        "active_page": "insight",
        "filters": filter_ctx,
        "insights": insights,
    }
    return render(request, "dashboard/insight.html", context)


@login_required
def about_view(request):
    total_records = KomoditasKurs.objects.count()
    context = {
        "active_page": "about",
        "total_records": fmt_id(total_records, 0),
    }
    return render(request, "dashboard/about.html", context)
