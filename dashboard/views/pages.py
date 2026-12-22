from ..models import KomoditasKurs
from ..services.data_pipeline import compute_eda, compute_insights, fmt_id
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone as dj_timezone
from .common import _get_filtered_dataframe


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
