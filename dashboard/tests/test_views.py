from dashboard.models import KomoditasKurs
from datetime import timedelta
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
