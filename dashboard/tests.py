from datetime import date, timedelta
from unittest.mock import MagicMock, patch
import pandas as pd
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone as dj_timezone

from dashboard.models import BeritaKomoditas, KomoditasKurs
from dashboard.services.data_pipeline import (
    build_charts_payload,
    clean_raw_dataframe,
    compute_insights,
    compute_kpis,
    enrich_dataframe,
    fmt_id,
    fmt_id_signed,
    reanchor_norm_index,
)
from dashboard.services.news_ml import (
    FACTOR_THEMES,
    _polarity_score,
    analyze_commodity_on_click,
    sync_latest_market_and_news,
)


class DataPipelineTests(SimpleTestCase):
    def test_fmt_id_and_signed_normalize_zero(self):
        self.assertEqual(fmt_id(-0.001, 2), "0,00")
        self.assertEqual(fmt_id_signed(-0.001, 2), "0,00")
        self.assertEqual(fmt_id_signed(0.0, 2), "0,00")
        self.assertEqual(fmt_id_signed(1234.5, 2), "+1.234,50")
        self.assertEqual(fmt_id_signed(-1234.5, 2), "-1.234,50")

    def test_clean_raw_dataframe_handles_bom_nan_strings_inf_and_tz(self):
        raw = pd.DataFrame(
            {
                "\ufeffTanggal": [
                    "2026-12-21T20:00:00Z",
                    "2026-12-21T20:00:00Z",
                    "2026-12-20T10:00:00Z",
                    "2026-12-19T10:00:00Z",
                ],
                "Kategori": ["Logam Mulia", "Logam Mulia", float("nan"), "Energi"],
                "Komoditas": ["Emas", "Emas", "Emas", "Minyak Mentah WTI"],
                "Kurs_USD_IDR": [16000.0, 16100.0, 16000.0, float("inf")],
                "Harga_USD": [2000.0, 2100.0, 2000.0, 70.0],
            }
        )
        cleaned = clean_raw_dataframe(raw)
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(cleaned.loc[0, "tanggal"], pd.Timestamp("2026-12-22"))
        self.assertEqual(cleaned.loc[0, "harga_usd"], 2100.0)
        self.assertEqual(cleaned.loc[0, "kurs_usd_idr"], 16100.0)

    def test_enrich_and_reanchor_preserve_cross_boundary_return(self):
        raw = pd.DataFrame(
            {
                "tanggal": ["2026-12-18", "2026-12-21", "2026-12-22"],
                "kategori": ["Logam Mulia", "Logam Mulia", "Logam Mulia"],
                "komoditas": ["Emas", "Emas", "Emas"],
                "kurs_usd_idr": [15000.0, 15000.0, 15000.0],
                "harga_usd": [100.0, 110.0, 121.0],
            }
        )
        enriched = enrich_dataframe(raw)
        self.assertTrue(pd.isna(enriched.loc[0, "daily_return_komoditas_pct"]))
        window = reanchor_norm_index(enriched[enriched["tanggal"] >= pd.Timestamp("2026-12-21")])
        self.assertAlmostEqual(window.loc[0, "daily_return_komoditas_pct"], 10.0, places=4)
        self.assertAlmostEqual(window.loc[0, "norm_index"], 100.0, places=4)
        self.assertAlmostEqual(window.loc[1, "norm_index"], 110.0, places=4)

    def test_kpis_and_insights_share_correlation_and_sort_by_conversion_gap(self):
        raw = pd.DataFrame(
            {
                "tanggal": ["2026-12-18", "2026-12-21", "2026-12-21", "2026-12-22"],
                "kategori": ["Logam Mulia", "Logam Mulia", "Logam Industri", "Logam Industri"],
                "komoditas": ["Emas", "Emas", "Tembaga", "Tembaga"],
                "kurs_usd_idr": [15000.0, 15000.0, 15000.0, 18000.0],
                "harga_usd": [100.0, 150.0, 100.0, 105.0],
            }
        )
        enriched = enrich_dataframe(raw)
        kpis = compute_kpis(enriched)
        insights = compute_insights(enriched)
        self.assertIn(f"r Level IDR: {kpis['corr_pearson_fmt']}", insights[0]["angka"])
        self.assertIn("Tembaga", insights[1]["judul"])

    def test_build_charts_payload_locks_axis_to_2026_and_preserves_first_day(self):
        dates = pd.date_range("2021-01-04", "2026-12-22", freq="B")
        raw = pd.DataFrame(
            {
                "tanggal": dates,
                "kategori": ["Logam Mulia"] * len(dates),
                "komoditas": ["Emas"] * len(dates),
                "kurs_usd_idr": [14000.0 + i for i in range(len(dates))],
                "harga_usd": [1800.0 + (i * 0.5) for i in range(len(dates))],
            }
        )
        enriched = enrich_dataframe(raw)
        payload = build_charts_payload(
            enriched,
            "Emas",
            axis_start_dt=pd.Timestamp("2021-01-01"),
            axis_end_dt=pd.Timestamp("2026-12-22"),
        )
        dual = payload["dual_axis"]
        self.assertEqual(dual["dates"][0], "2021-01-04")
        self.assertEqual(dual["axis_start"], "2021-01-01")
        self.assertEqual(dual["axis_end"], "2026-12-22")
        self.assertEqual(dual["x_ticktext"][0], "01 Jan 2021")
        self.assertEqual(dual["x_ticktext"][-1], "22 Des 2026")
        self.assertFalse(any("2027" in label for label in dual["x_ticktext"]))


class NewsMLTests(TestCase):
    def test_polarity_negation_and_fx_direction(self):
        self.assertGreater(_polarity_score("Crude oil surges on tight supply", is_fx=False), 0.0)
        self.assertGreater(_polarity_score("Oil rallies despite no ceasefire", is_fx=False), 0.0)
        self.assertLess(_polarity_score("Strong dollar weighs on emerging markets", is_fx=False), 0.0)
        self.assertGreater(_polarity_score("Strong dollar weighs on emerging markets", is_fx=True), 0.0)

    def test_crude_oil_classified_to_geopolitik_not_cuaca_pangan(self):
        for idx in range(3):
            BeritaKomoditas.objects.create(
                tanggal=date(2026, 12, 20),
                ticker="CL=F",
                komoditas="Minyak Mentah WTI",
                judul=f"Crude oil surges on OPEC supply cut {idx}",
                ringkasan="Middle East geopolitical tension raises crude oil supply disruption risk.",
                penerbit="Reuters",
                url=f"https://example.com/wti-{idx}",
            )
        result = analyze_commodity_on_click("Minyak Mentah WTI", "2026-12-20", 2.0, 1.8, 0.2)
        self.assertEqual(
            result["kemungkinan"][0]["tema"],
            FACTOR_THEMES["geopolitik_pasokan"]["label"],
        )

    def test_analyze_stagnant_day_sets_is_flat(self):
        result = analyze_commodity_on_click("Emas", "2026-12-20", 0.0, 0.0, 0.0)
        self.assertTrue(result["is_flat"])
        self.assertFalse(result["is_up"])
        self.assertEqual(result["arah_label"], "Stagnan")

    @patch("dashboard.services.news_ml.yf.Ticker")
    @patch("dashboard.services.news_ml.fetch_latest_kurs_fallback")
    @patch("dashboard.services.news_ml._extract_history_close")
    def test_sync_skips_price_update_when_kurs_history_empty(
        self,
        mock_extract,
        mock_fallback,
        mock_ticker,
    ):
        def fake_extract(ticker, period="10d"):
            if ticker == "IDR=X":
                return pd.Series(dtype=float)
            return pd.Series([2500.0], index=[pd.Timestamp("2026-12-21")])

        mock_extract.side_effect = fake_extract
        mock_fallback.return_value = (pd.Timestamp("2026-12-22"), 16000.0)
        fake_ticker_instance = MagicMock()
        fake_ticker_instance.news = []
        mock_ticker.return_value = fake_ticker_instance

        result = sync_latest_market_and_news()
        self.assertTrue(result["latest_price_df"].empty)
        mock_fallback.assert_not_called()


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