from .models import KomoditasKurs


def global_shell_stats(request):
    total_rows = KomoditasKurs.objects.count()
    latest = KomoditasKurs.objects.order_by("-tanggal").first()
    latest_kurs = f"{latest.kurs_usd_idr:,.2f}" if latest else "0,00"
    latest_date = latest.tanggal.strftime("%d %b %Y") if latest else "-"

    return {
        "global_total_rows": f"{total_rows:,}",
        "global_latest_kurs": latest_kurs,
        "global_latest_date": latest_date,
    }
