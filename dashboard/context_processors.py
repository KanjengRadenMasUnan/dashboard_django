from django.db.models import Avg
from django.utils import timezone as dj_timezone
<<<<<<< HEAD
from .models import KomoditasKurs
from .services.data_pipeline import fmt_id
=======
from .models import BeritaKomoditas, KomoditasKurs
from .services.data_pipeline import _format_date_id, fmt_id, fmt_id_signed

>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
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
    total_news = BeritaKomoditas.objects.count()
    if total_rows == 0:
        return {
            "global_total_rows": "0",
            "global_total_news": fmt_id(total_news, 0),
            "global_latest_kurs": "0,00",
            "global_latest_date": "-",
            "global_kurs_change_pct": 0.0,
            "global_kurs_change_pct_fmt": "0,00",
            "global_kurs_direction": "flat",
            "global_kurs_status": "Stabil",
        }
<<<<<<< HEAD
    latest = qs.order_by("-tanggal").values("tanggal", "kurs_usd_idr").first()
    latest_kurs = fmt_id(latest["kurs_usd_idr"], 2) if latest else "0,00"
    latest_date = latest["tanggal"].strftime("%d %b %Y") if latest else "-"
=======

    latest_two = list(
        qs.values("tanggal")
        .annotate(avg_kurs=Avg("kurs_usd_idr"))
        .order_by("-tanggal")[:2]
    )
    latest = latest_two[0] if latest_two else None
    latest_val = float(latest["avg_kurs"]) if latest and latest["avg_kurs"] is not None else 0.0
    latest_kurs = fmt_id(latest_val, 2) if latest else "0,00"
    latest_date = _format_date_id(latest["tanggal"]) if latest else "-"

    change_pct = 0.0
    if len(latest_two) > 1 and latest_two[1]["avg_kurs"] is not None:
        prev_val = float(latest_two[1]["avg_kurs"])
        if prev_val > 0:
            change_pct = ((latest_val - prev_val) / prev_val) * 100.0

    rounded_change = round(change_pct, 2)
    if rounded_change > 0:
        kurs_direction = "up"
        kurs_status = "IDR melemah"
    elif rounded_change < 0:
        kurs_direction = "down"
        kurs_status = "IDR menguat"
    else:
        kurs_direction = "flat"
        kurs_status = "Stabil"

>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
    return {
        "global_total_rows": fmt_id(total_rows, 0),
        "global_total_news": fmt_id(total_news, 0),
        "global_latest_kurs": latest_kurs,
        "global_latest_date": latest_date,
        "global_kurs_change_pct": rounded_change,
        "global_kurs_change_pct_fmt": fmt_id_signed(change_pct, 2),
        "global_kurs_direction": kurs_direction,
        "global_kurs_status": kurs_status,
    }