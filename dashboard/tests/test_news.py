import pandas as pd
from dashboard.models import BeritaKomoditas
from dashboard.services.news_ml import FACTOR_THEMES, _polarity_score, analyze_commodity_on_click, sync_latest_market_and_news
from datetime import date
from django.test import TestCase
from unittest.mock import MagicMock, patch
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
    @patch("dashboard.services.news_ml.sync.yf.Ticker")
    @patch("dashboard.services.news_ml.sync.fetch_latest_kurs_fallback")
    @patch("dashboard.services.news_ml.sync._extract_history_close")
    @patch("dashboard.services.news_ml.sync.CSV_PATH")
    def test_sync_skips_price_update_when_kurs_history_empty(
        self,
        mock_csv_path,
        mock_extract,
        mock_fallback,
        mock_ticker,
    ):
        mock_csv_path.exists.return_value = False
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