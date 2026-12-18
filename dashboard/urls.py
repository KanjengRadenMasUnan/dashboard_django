from django.urls import path
from . import views

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("", views.index_view, name="index"),
    path("upload-csv/", views.upload_csv_view, name="upload_csv"),
    path("sync-latest/", views.sync_latest_view, name="sync_latest"),
    path("api/analyze-news/", views.analyze_news_view, name="analyze_news"),
    path("export/csv/", views.export_csv_view, name="export_csv"),
    path("export/pdf/", views.export_pdf_view, name="export_pdf"),
    path("eda/", views.eda_view, name="eda"),
    path("insight/", views.insight_view, name="insight"),
    path("about/", views.about_view, name="about"),
]
