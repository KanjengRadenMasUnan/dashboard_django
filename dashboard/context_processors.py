from django.utils import timezone as dj_timezone
from .models import KomoditasKurs
from .services.data_pipeline import fmt_id
def global_shell_stats(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated or request.path.startswith("/admin/"):
        return {
            "global_total_rows": "0",
            "global_latest_kurs": "0,00",
            "global_latest_date": "-",
        }
    today = dj_timezone.localdate()
    qs = KomoditasKurs.objects.filter(tanggal__lte=today)
    total_rows = qs.count()
    if total_rows == 0:
        return {
            "global_total_rows": "0",
            "global_latest_kurs": "0,00",
            "global_latest_date": "-",
        }
    latest = qs.order_by("-tanggal").values("tanggal", "kurs_usd_idr").first()
    latest_kurs = fmt_id(latest["kurs_usd_idr"], 2) if latest else "0,00"
    latest_date = latest["tanggal"].strftime("%d %b %Y") if latest else "-"
    return {
        "global_total_rows": fmt_id(total_rows, 0),
        "global_latest_kurs": latest_kurs,
        "global_latest_date": latest_date,
    }