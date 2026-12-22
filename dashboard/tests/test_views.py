import re
from pathlib import Path
import pandas as pd
from dashboard.models import KomoditasKurs
from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone as dj_timezone


@override_settings(
    ALLOWED_HOSTS=["testserver", "127.0.0.1", "localhost"],
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class DashboardViewsTests(TestCase):
    def setUp(self):
        self.today = dj_timezone.localdate()
        user_model = get_user_model()
        self.regular_user = user_model.objects.create_user(
            username="viewer",
            password="StrongViewerPassword!23",
        )
        self.staff_user = user_model.objects.create_superuser(
            username="staffadmin",
            email="staff@example.com",
            password="StrongAdminPassword!23",
        )

    def _create_record(self, tanggal, kategori, komoditas, kurs=16000.0, harga_usd=2500.0):
        return KomoditasKurs.objects.create(
            tanggal=tanggal,
            tahun=tanggal.year,
            bulan=tanggal.month,
            kategori=kategori,
            komoditas=komoditas,
            kurs_usd_idr=kurs,
            harga_usd=harga_usd,
            harga_idr=kurs * harga_usd,
        )

    def test_login_error_does_not_leak_default_credentials(self):
        resp = self.client.post(
            reverse("login"),
            {"username": "admin", "password": "wrongpassword"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, "admin123")

    def test_upload_csv_requires_staff_and_upserts_without_deleting_existing(self):
        prev_day = self.today - timedelta(days=2)
        future_day = self.today + timedelta(days=5)
        self._create_record(prev_day, "Logam Mulia", "Emas")

        valid_csv = (
            "Tanggal,Kategori,Komoditas,Kurs_USD_IDR,Harga_USD\n"
            f"{self.today.isoformat()},Logam Industri,Tembaga,16100,4.5\n"
        ).encode("utf-8")

        self.client.force_login(self.regular_user)
        resp_viewer = self.client.post(
            reverse("upload_csv"),
            {"csv_file": SimpleUploadedFile("data.csv", valid_csv, content_type="text/csv")},
            follow=True,
        )
        self.assertEqual(KomoditasKurs.objects.count(), 1)
        self.assertContains(resp_viewer, "Hanya akun staf atau admin")

        self.client.force_login(self.staff_user)
        self.client.post(
            reverse("upload_csv"),
            {"csv_file": SimpleUploadedFile("data.csv", valid_csv, content_type="text/csv")},
            follow=True,
        )
        self.assertEqual(KomoditasKurs.objects.count(), 2)

        self.client.post(
            reverse("upload_csv"),
            {"csv_file": SimpleUploadedFile("notes.txt", valid_csv, content_type="text/plain")},
            follow=True,
        )
        self.assertEqual(KomoditasKurs.objects.count(), 2)

        future_csv = (
            "Tanggal,Kategori,Komoditas,Kurs_USD_IDR,Harga_USD\n"
            f"{future_day.isoformat()},Energi,Minyak Mentah WTI,16200,72.0\n"
        ).encode("utf-8")
        self.client.post(
            reverse("upload_csv"),
            {"csv_file": SimpleUploadedFile("future.csv", future_csv, content_type="text/csv")},
            follow=True,
        )
        self.assertEqual(KomoditasKurs.objects.count(), 2)

    def test_index_filters_future_dates_and_scopes_observasi_pasar(self):
        future_day = self.today + timedelta(days=3)
        self._create_record(self.today, "Logam Mulia", "Emas")
        self._create_record(self.today, "Logam Industri", "Tembaga", harga_usd=4.5)
        self._create_record(future_day, "Logam Mulia", "Emas", harga_usd=2600.0)

        self.client.force_login(self.staff_user)
        resp = self.client.get(reverse("index"), {"komoditas": "Emas"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["filters"]["end_date"], self.today.strftime("%Y-%m-%d"))
        recent_rows = resp.context["recent_rows"]
        self.assertEqual(len(recent_rows), 1)
        self.assertEqual(recent_rows[0]["komoditas"], "Emas")
        self.assertLessEqual(recent_rows[0]["tanggal_iso"], self.today.strftime("%Y-%m-%d"))

    def test_export_csv_escapes_formula_injection(self):
        self._create_record(self.today, "=SUM(A1:A2)", "Emas")
        self.client.force_login(self.staff_user)
        resp = self.client.get(reverse("export_csv"))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("charset=utf-8", resp["Content-Type"])
        self.assertIn("'=SUM(A1:A2)", resp.content.decode("utf-8"))

    def test_index_custom_weekend_empty_fallback_renders_cleanly(self):
        self._create_record(self.today, "Logam Mulia", "Emas")
        days_since_sun = (self.today.weekday() - 6) % 7
        last_sun = self.today - timedelta(days=days_since_sun or 7)
        last_sat = last_sun - timedelta(days=1)
        if last_sat == self.today or last_sun == self.today:
            last_sat -= timedelta(days=7)
            last_sun -= timedelta(days=7)

        self.client.force_login(self.staff_user)
        resp = self.client.get(
            reverse("index"),
            {
                "start_date": last_sat.isoformat(),
                "end_date": last_sun.isoformat(),
                "komoditas": "Emas",
            },
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.context["charts_payload"]
        self.assertFalse(payload["chart_meta"]["has_data"])
        self.assertEqual(payload["chart_meta"]["trading_days"], 0)
        self.assertTrue(bool(payload["chart_meta"]["empty_reason"]))
        self.assertEqual(payload["bar_series"], [])
        self.assertEqual(payload["norm_series"], [])
        self.assertEqual(payload["dist_series"], [])
        self.assertEqual(payload["scatter_series"], [])
        self.assertContains(resp, "0 hari data")
        self.assertNotContains(resp, "Traceback")

    def test_index_explorer_renders_all_optional_ids_and_quick_link(self):
        self._create_record(date(2025, 1, 2), "Logam Mulia", "Emas", 16000.0, 2600.0)
        self._create_record(date(2025, 4, 15), "Logam Mulia", "Emas", 16100.0, 2700.0)
        self._create_record(date(2025, 1, 2), "Logam Industri", "Tembaga", 16000.0, 4.1)
        self._create_record(date(2025, 4, 15), "Logam Industri", "Tembaga", 16100.0, 4.4)
        self._create_record(date(2026, 6, 30), "Logam Mulia", "Emas", 16200.0, 2850.0)
        self._create_record(date(2026, 6, 30), "Logam Industri", "Tembaga", 16200.0, 4.7)

        self.client.force_login(self.staff_user)
        resp_single = self.client.get(reverse("index"), {"komoditas": "Emas", "range": "1Y"})
        self.assertEqual(resp_single.status_code, 200)
        html_single = resp_single.content.decode("utf-8")
        for eid in (
            "norm-summary-text",
            "yoy-comparison-note",
            "yoy-mode-badge",
            "scatter-summary-text",
            "btn-scatter-idr",
            "btn-scatter-usd",
            "btn-scatter-return",
            "dist-summary-text",
            "chart-normalized",
            "chart-bar-yoy",
            "chart-scatter",
            "chart-boxplot",
            "chart-histogram",
        ):
            self.assertEqual(html_single.count(f'id="{eid}"'), 1)
        m_single = re.search(r'id="btn-scatter-idr"[^>]*>(.*?)</button>', html_single, re.S)
        self.assertIsNotNone(m_single)
        self.assertEqual(m_single.group(1).strip(), "Harga IDR")
        self.assertIn("Bandingkan semua komoditas pada periode ini", html_single)
        self.assertIn("range=1Y", html_single)
        self.assertIn("komoditas=Semua", html_single)

        resp_multi = self.client.get(reverse("index"), {"komoditas": "Semua", "range": "ALL"})
        self.assertEqual(resp_multi.status_code, 200)
        html_multi = resp_multi.content.decode("utf-8")
        m_multi = re.search(r'id="btn-scatter-idr"[^>]*>(.*?)</button>', html_multi, re.S)
        self.assertIsNotNone(m_multi)
        self.assertEqual(m_multi.group(1).strip(), "Harga IDR (Indeks)")
        self.assertNotIn("Bandingkan semua komoditas pada periode ini", html_multi)

        resp_year = self.client.get(reverse("index"), {"tahun": "2025", "komoditas": "Emas"})
        self.assertEqual(resp_year.status_code, 200)
        self.assertIn("tahun=2025", resp_year.content.decode("utf-8"))

        resp_custom = self.client.get(
            reverse("index"),
            {"start_date": "2025-03-01", "end_date": "2025-06-01", "komoditas": "Emas"},
        )
        self.assertEqual(resp_custom.status_code, 200)
        html_custom = resp_custom.content.decode("utf-8")
        self.assertIn("start_date=2025-03-01", html_custom)
        self.assertIn("end_date=2025-06-01", html_custom)

    def test_index_1y_and_custom_365_days_produce_identical_yoy(self):
        start_all = self.today - timedelta(days=730)
        biz_dates = pd.date_range(start_all, self.today, freq="B")
        records = []
        for i, ts in enumerate(biz_dates):
            dt = ts.date()
            kurs = 15500.0 + (i * 1.5)
            records.append(
                KomoditasKurs(
                    tanggal=dt,
                    tahun=dt.year,
                    bulan=dt.month,
                    kategori="Logam Mulia",
                    komoditas="Emas",
                    kurs_usd_idr=kurs,
                    harga_usd=2200.0 + (i * 0.8),
                    harga_idr=kurs * (2200.0 + (i * 0.8)),
                )
            )
            records.append(
                KomoditasKurs(
                    tanggal=dt,
                    tahun=dt.year,
                    bulan=dt.month,
                    kategori="Logam Industri",
                    komoditas="Tembaga",
                    kurs_usd_idr=kurs,
                    harga_usd=4.0 + (i * 0.002),
                    harga_idr=kurs * (4.0 + (i * 0.002)),
                )
            )
        KomoditasKurs.objects.bulk_create(records)

        custom_start = self.today - timedelta(days=365)
        self.client.force_login(self.staff_user)
        resp1 = self.client.get(reverse("index"), {"range": "1Y", "komoditas": "Semua"})
        resp2 = self.client.get(
            reverse("index"),
            {
                "start_date": custom_start.isoformat(),
                "end_date": self.today.isoformat(),
                "komoditas": "Semua",
            },
        )
        self.assertEqual(resp1.status_code, 200)
        self.assertEqual(resp2.status_code, 200)
        p1 = resp1.context["charts_payload"]
        p2 = resp2.context["charts_payload"]
        self.assertEqual(p1["bar_series"], p2["bar_series"])
        self.assertEqual(p1["yoy_meta"], p2["yoy_meta"])

    def test_index_explorer_attributes_have_no_literal_newlines(self):
        template_path = (
            Path(__file__).resolve().parent.parent / "templates" / "dashboard" / "index" / "explorer.html"
        )
        raw = template_path.read_text(encoding="utf-8")
        for attr in ("href", "class", "onclick", "onkeydown"):
            for match in re.finditer(rf'\b{attr}="([^"]*)"', raw):
                self.assertNotIn("\n", match.group(1))
