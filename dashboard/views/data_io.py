import csv
import pandas as pd
from ..services.data_pipeline import clean_raw_dataframe, compute_insights, compute_kpis
from ..services.repository import upsert_komoditas_dataframe
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import DatabaseError
from django.http import HttpResponse
from django.shortcuts import redirect
from django.utils import timezone as dj_timezone
from django.views.decorators.http import require_POST
from io import BytesIO, StringIO
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape
from .common import MAX_CSV_UPLOAD_BYTES, _csv_safe_cell, _get_filtered_dataframe, logger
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
    except DatabaseError:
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
            elements.append(
                Paragraph(
                    f"<b>{escape(item.get('judul', 'Tanpa Judul'))}</b> "
                    f"({escape(item.get('angka', '-'))})",
                    styles["Normal"],
                )
            )
            elements.append(
                Paragraph(escape(item.get("temuan", "-")), styles["Normal"])
            )
            elements.append(Spacer(1, 8))
    else:
        elements.append(Paragraph("Belum ada data pada filter aktif untuk menghasilkan insight.", styles["Normal"]))
    doc.build(elements)
    buffer.seek(0)
    response = HttpResponse(buffer, content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="ringkasan_kurs_komoditas.pdf"'
    return response