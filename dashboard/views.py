import csv
from io import BytesIO
import pandas as pd
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import KomoditasKurs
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


def login_view(request):
    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("index")
        messages.error(request, "Username atau password salah. Gunakan admin / admin123.")

    return render(request, "dashboard/login.html")


def logout_view(request):
    logout(request)
    return redirect("login")


def _get_filtered_dataframe(request, default_komoditas: str = "Semua"):
    qs = KomoditasKurs.objects.all().values(
        "tanggal", "tahun", "bulan", "kategori", "komoditas", "kurs_usd_idr", "harga_usd", "harga_idr"
    )
    df_all = pd.DataFrame(list(qs))
    if df_all.empty:
        return df_all, df_all, {
            "start_date": "",
            "end_date": "",
            "min_date": "",
            "max_date": "",
            "range_key": "ALL",
            "kategori": "Semua",
            "komoditas": "Semua",
            "kategori_list": [],
            "komoditas_list": [],
        }

    df_all["tanggal"] = pd.to_datetime(df_all["tanggal"])
    min_dt = df_all["tanggal"].min()
    max_dt = df_all["tanggal"].max()
    min_date = min_dt.strftime("%Y-%m-%d")
    max_date = max_dt.strftime("%Y-%m-%d")

    range_key = (request.GET.get("range") or "").upper()
    range_days_map = {
        "1M": 30,
        "3M": 90,
        "6M": 180,
        "1Y": 365,
        "3Y": 1095,
    }

    if range_key in range_days_map:
        calc_start = max(min_dt, max_dt - pd.Timedelta(days=range_days_map[range_key]))
        start_date = calc_start.strftime("%Y-%m-%d")
        end_date = max_date
    else:
        start_date = request.GET.get("start_date") or min_date
        end_date = request.GET.get("end_date") or max_date
        if not range_key:
            range_key = "ALL" if (start_date == min_date and end_date == max_date) else "CUSTOM"

    kategori = request.GET.get("kategori") or "Semua"
    komoditas = request.GET.get("komoditas") or default_komoditas

    kategori_list = sorted(df_all["kategori"].unique().tolist())

    df_date_window = df_all[
        (df_all["tanggal"] >= pd.to_datetime(start_date))
        & (df_all["tanggal"] <= pd.to_datetime(end_date))
    ].copy()

    df_filtered = df_date_window.copy()
    if kategori != "Semua" and kategori in kategori_list:
        df_filtered = df_filtered[df_filtered["kategori"] == kategori]
    else:
        kategori = "Semua"

    komoditas_list = sorted(df_date_window["komoditas"].unique().tolist())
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
        "kategori": kategori,
        "komoditas": komoditas,
        "kategori_list": kategori_list,
        "komoditas_list": komoditas_list,
    }
    return df_enriched, df_window_enriched, filter_ctx


@login_required
def index_view(request):
    df, df_window, filter_ctx = _get_filtered_dataframe(request, default_komoditas="Emas")
    kpis = compute_kpis(df)
    charts_payload = build_charts_payload(df, filter_ctx["komoditas"])
    bento = compute_bento_summary(df_window, df)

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
        "kpis": kpis,
        "bento": bento,
        "charts_payload": charts_payload,
        "recent_rows": recent_rows,
        "extreme_rows": extreme_rows,
    }
    return render(request, "dashboard/index.html", context)


@login_required
def upload_csv_view(request):
    if request.method == "POST" and request.FILES.get("csv_file"):
        csv_file = request.FILES["csv_file"]
        try:
            df_raw = pd.read_csv(csv_file)
            df_clean = clean_raw_dataframe(df_raw)

            KomoditasKurs.objects.all().delete()
            objs = [
                KomoditasKurs(
                    tanggal=row["tanggal"].date(),
                    tahun=int(row["tahun"]),
                    bulan=int(row["bulan"]),
                    kategori=row["kategori"],
                    komoditas=row["komoditas"],
                    kurs_usd_idr=float(row["kurs_usd_idr"]),
                    harga_usd=float(row["harga_usd"]),
                    harga_idr=float(row["harga_idr"]),
                )
                for _, row in df_clean.iterrows()
            ]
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
            f"Periode: {filter_ctx['start_date']} s.d. {filter_ctx['end_date']} | "
            f"Kategori: {filter_ctx['kategori']} | Komoditas: {filter_ctx['komoditas']}",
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
        elements.append(Paragraph(f"<b>{item['judul']}</b> ({item['angka']})", styles["Normal"]))
        elements.append(Paragraph(item["temuan"], styles["Normal"]))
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
