from .models import KomoditasKurs
from .services.data_pipeline import fmt_id


def global_shell_stats(request):
    total_rows = KomoditasKurs.objects.count()
    latest = KomoditasKurs.objects.order_by("-tanggal").first()
    latest_kurs = fmt_id(latest.kurs_usd_idr, 2) if latest else "0,00"
    latest_date = latest.tanggal.strftime("%d %b %Y") if latest else "-"

    return {
        "global_total_rows": fmt_id(total_rows, 0),
        "global_latest_kurs": latest_kurs,
        "global_latest_date": latest_date,
    }
