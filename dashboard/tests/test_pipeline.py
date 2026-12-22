import pandas as pd
from dashboard.services.data_pipeline import build_charts_payload, clean_raw_dataframe, compute_insights, compute_kpis, enrich_dataframe, fmt_id, fmt_id_signed, reanchor_norm_index
from django.test import SimpleTestCase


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
