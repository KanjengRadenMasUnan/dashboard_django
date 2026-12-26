import pandas as pd
from dashboard.services.data_pipeline import (
    _build_scatter_series,
    _compute_adaptive_nbins,
    build_charts_payload,
    clean_raw_dataframe,
    compute_insights,
    compute_kpis,
    enrich_dataframe,
    fmt_id,
    fmt_id_signed,
    reanchor_norm_index,
)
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
<<<<<<< HEAD
class LegacyKategoriNormalizationTests(SimpleTestCase):
    def test_legacy_logam_kategori_split_by_commodity(self):
        raw = pd.DataFrame(
            {
                "tanggal": ["2026-12-18", "2026-12-18"],
                "kategori": ["Logam", "Logam"],
                "komoditas": ["Emas", "Tembaga"],
                "kurs_usd_idr": [15000.0, 15000.0],
                "harga_usd": [2000.0, 4.5],
            }
        )
        cleaned = clean_raw_dataframe(raw)
        pairs = dict(zip(cleaned["komoditas"], cleaned["kategori"]))
        self.assertEqual(pairs, {"Emas": "Logam Mulia", "Tembaga": "Logam Industri"})
        db_like = raw.drop(columns=["kategori"]).assign(kategori="Logam")
        enriched = enrich_dataframe(db_like)
        pairs_db = dict(zip(enriched["komoditas"], enriched["kategori"]))
        self.assertEqual(pairs_db, {"Emas": "Logam Mulia", "Tembaga": "Logam Industri"})
=======

    def test_combined_volatility_bars_are_non_negative(self):
        rows = [
            {"tanggal": "2026-12-21", "kategori": "Logam Mulia", "komoditas": "Emas", "kurs_usd_idr": 15000.0, "harga_usd": 100.0},
            {"tanggal": "2026-12-22", "kategori": "Logam Mulia", "komoditas": "Emas", "kurs_usd_idr": 15000.0, "harga_usd": 105.0},
            {"tanggal": "2026-12-21", "kategori": "Energi", "komoditas": "Minyak Mentah WTI", "kurs_usd_idr": 15000.0, "harga_usd": 70.0},
            {"tanggal": "2026-12-22", "kategori": "Energi", "komoditas": "Minyak Mentah WTI", "kurs_usd_idr": 15000.0, "harga_usd": 66.5},
        ]
        enriched = enrich_dataframe(pd.DataFrame(rows))
        payload = build_charts_payload(enriched, "Semua", range_key="ALL")
        dual = payload["dual_axis"]
        self.assertTrue(all(v >= 0 for v in dual["volatility"]))
        self.assertAlmostEqual(max(dual["volatility"]), 5.0, places=2)
        self.assertAlmostEqual(min(v for v in dual["sec_return_pct"] if v is not None), 0.0, places=2)


>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
class ChartPayloadContractTests(SimpleTestCase):
    def _make_enriched(self, start_date, end_date, commodities):
        dates = pd.date_range(start_date, end_date, freq="B")
        rows = []
        for i, dt in enumerate(dates):
            kurs = 14500.0 + (i * 2.5) + ((i % 7) * 8.0)
            for kom, kat, base, step in commodities:
                rows.append(
                    {
                        "tanggal": dt,
                        "kategori": kat,
                        "komoditas": kom,
                        "kurs_usd_idr": kurs,
                        "harga_usd": base + (i * step) + ((i % 5) * 0.4),
                    }
                )
        return enrich_dataframe(pd.DataFrame(rows))
    def test_yoy_1y_matches_custom_365_days_and_uses_indonesian_months(self):
        df_ref = self._make_enriched(
            "2023-01-02",
            "2026-10-20",
            [("Emas", "Logam Mulia", 1800.0, 0.7), ("Tembaga", "Logam Industri", 4.0, 0.002)],
        )
        s_dt = pd.Timestamp("2025-10-20")
        e_dt = pd.Timestamp("2026-10-20")
        df_win = df_ref[(df_ref["tanggal"] >= s_dt) & (df_ref["tanggal"] <= e_dt)].copy()
        p_1y = build_charts_payload(
            df_win,
            "Semua",
            df_ref=df_ref,
            range_key="1Y",
            axis_start_dt=s_dt,
            axis_end_dt=e_dt,
            as_of_dt=e_dt,
        )
        p_custom = build_charts_payload(
            df_win,
            "Semua",
            df_ref=df_ref,
            range_key="CUSTOM",
            axis_start_dt=s_dt,
            axis_end_dt=e_dt,
            as_of_dt=e_dt,
        )
        self.assertEqual(p_1y["bar_series"], p_custom["bar_series"])
        self.assertEqual(p_1y["yoy_meta"], p_custom["yoy_meta"])
        meta = p_1y["yoy_meta"]
        self.assertEqual(meta["mode"], "same_period")
        self.assertFalse(meta["has_ytd"])
        label = p_1y["bar_series"][0]["years"][0]
        self.assertIn("Okt", label)
        for en_mon in ("Oct", "Aug", "Dec", "May"):
            self.assertNotIn(en_mon, label)
        self.assertIn("20 Okt 2025 – 20 Okt 2026", meta["comparison_note"])
        self.assertIn("20 Okt 2024 – 20 Okt 2025", meta["comparison_note"])
    def test_yoy_all_marks_ytd_and_skips_baseline_year(self):
        df_ref = self._make_enriched(
            "2021-01-04",
            "2026-06-30",
            [("Emas", "Logam Mulia", 1800.0, 0.6)],
        )
        payload = build_charts_payload(
            df_ref,
            "Semua",
            df_ref=df_ref,
            range_key="ALL",
            as_of_dt=pd.Timestamp("2026-06-30"),
        )
        meta = payload["yoy_meta"]
        self.assertEqual(meta["mode"], "calendar")
        self.assertTrue(meta["has_ytd"])
        self.assertEqual(meta["skipped_baseline_year"], 2021)
        self.assertIn("2026 (YTD)", meta["years_included"])
        self.assertNotIn("2021", meta["years_included"])
    def test_yoy_single_year_2021_returns_empty_reason(self):
        df_ref = self._make_enriched(
            "2021-01-04",
            "2022-12-30",
            [("Emas", "Logam Mulia", 1800.0, 0.5)],
        )
        df_2021 = df_ref[df_ref["tahun"] == 2021].copy()
        payload = build_charts_payload(
            df_2021,
            "Semua",
            df_ref=df_ref,
            range_key="YEAR",
            tahun="2021",
            axis_start_dt=pd.Timestamp("2021-01-01"),
            axis_end_dt=pd.Timestamp("2021-12-31"),
        )
        self.assertEqual(payload["bar_series"], [])
        self.assertIn("2020", payload["yoy_meta"]["empty_reason"])
        self.assertIn("2021", payload["yoy_meta"]["empty_reason"])
    def test_yoy_3y_excludes_partial_first_year_under_20_days(self):
        df_ref = self._make_enriched(
            "2022-01-03",
            "2026-12-22",
            [("Emas", "Logam Mulia", 1800.0, 0.5)],
        )
        s_dt = pd.Timestamp("2023-12-22")
        e_dt = pd.Timestamp("2026-12-22")
        df_work = df_ref[df_ref["tanggal"] >= s_dt].copy()
        payload = build_charts_payload(
            df_work,
            "Semua",
            df_ref=df_ref,
            range_key="3Y",
            axis_start_dt=s_dt,
            axis_end_dt=e_dt,
            as_of_dt=e_dt,
        )
        meta = payload["yoy_meta"]
        self.assertNotIn("2023", meta["years_included"])
        self.assertIn("2024", meta["years_included"])
        self.assertTrue(bool(meta["comparison_note"]))
    def test_norm_series_and_norm_summary_contain_delta_peak_low(self):
        df = self._make_enriched(
            "2025-01-02",
            "2025-06-30",
            [("Emas", "Logam Mulia", 100.0, 0.8), ("Tembaga", "Logam Industri", 100.0, 0.1)],
        )
        payload = build_charts_payload(df, "Semua", df_ref=df, range_key="6M")
        required = (
            "delta_pct",
            "delta_pct_fmt",
            "peak_val",
            "peak_date",
            "peak_date_fmt",
            "low_val",
            "low_date",
            "low_date_fmt",
            "trading_days",
        )
        for item in payload["norm_series"]:
            for key in required:
                self.assertIn(key, item)
        self.assertEqual(payload["norm_summary"]["leader_name"], "Emas (IDR)")
        self.assertTrue(bool(payload["norm_summary"]["summary_text"]))
    def test_scatter_regression_uses_full_data_and_handles_small_or_constant_samples(self):
        dates_600 = pd.date_range("2023-01-02", periods=600, freq="B")
        rows_600 = []
        for i, dt in enumerate(dates_600):
            kurs = 15000.0 + (i * 3.0)
            rows_600.append(
                {
                    "tanggal": dt,
                    "kategori": "Logam Mulia",
                    "komoditas": "Emas",
                    "kurs_usd_idr": kurs,
                    "harga_usd": 1800.0 + (i * 0.5) + ((i % 9) * 2.0),
                }
            )
            rows_600.append(
                {
                    "tanggal": dt,
                    "kategori": "Energi",
                    "komoditas": "WTI",
                    "kurs_usd_idr": kurs,
                    "harga_usd": 70.0 + (i * 0.04) + ((i % 5) * 0.6),
                }
            )
        df_600 = enrich_dataframe(pd.DataFrame(rows_600))
        p_multi = build_charts_payload(df_600, "Semua", df_ref=df_600, range_key="ALL")
        self.assertEqual(p_multi["scatter_meta"]["default_idr_mode"], "idr_index")
        s0 = p_multi["scatter_series"][0]
        self.assertFalse(s0["is_downsampled"])
        self.assertEqual(len(s0["x"]), 600)
        n_pts = len(s0["x"])
        for arr_key in ("y", "y_index", "y_usd", "x_ret", "y_ret", "dates", "dates_fmt"):
            self.assertEqual(len(s0[arr_key]), n_pts)
        self.assertIsNone(s0["x_ret"][0])
        self.assertIsNone(s0["y_ret"][0])
        self.assertEqual(s0["stats"]["idr"]["n"], 600)
        s450 = _build_scatter_series(df_600, max_points=450)[0]
        self.assertTrue(s450["is_downsampled"])
        self.assertEqual(len(s450["x"]), 450)
        self.assertEqual(s450["stats"]["idr"]["n"], 600)
        df_single = df_600[df_600["komoditas"] == "Emas"].copy()
        p_single = build_charts_payload(df_single, "Emas", df_ref=df_single, range_key="ALL")
        self.assertEqual(p_single["scatter_meta"]["default_idr_mode"], "idr")
        df_small = df_single.iloc[:3].copy()
        p_small = build_charts_payload(df_small, "Emas", df_ref=df_small, range_key="1M")
        self.assertFalse(p_small["scatter_series"][0]["stats"]["idr"]["is_representative"])
        self.assertEqual(p_small["scatter_series"][0]["stats"]["idr"]["x_line"], [])
        const_rows = [
            {
                "tanggal": pd.Timestamp("2026-01-02") + pd.Timedelta(days=i),
                "kategori": "Logam Mulia",
                "komoditas": "Emas",
                "kurs_usd_idr": 16000.0,
                "harga_usd": 2000.0 + i,
            }
            for i in range(6)
        ]
        df_const = enrich_dataframe(pd.DataFrame(const_rows))
        p_const = build_charts_payload(df_const, "Emas", df_ref=df_const, range_key="1M")
        st_const = p_const["scatter_series"][0]["stats"]["idr"]
        self.assertFalse(st_const["is_representative"])
        self.assertEqual(st_const["r"], 0.0)
    def test_dist_adaptive_nbins_and_small_sample_flag(self):
        small_bins = _compute_adaptive_nbins([float(i) for i in range(10)])
        large_bins = _compute_adaptive_nbins([float(i) for i in range(2000)])
        self.assertIsInstance(small_bins, int)
        self.assertGreaterEqual(small_bins, 8)
        self.assertLessEqual(small_bins, 40)
        self.assertLessEqual(large_bins, 40)
        df_3 = self._make_enriched("2026-01-05", "2026-01-07", [("Emas", "Logam Mulia", 2000.0, 10.0)])
        p_3 = build_charts_payload(df_3, "Emas", df_ref=df_3, range_key="1M")
        self.assertFalse(p_3["dist_meta"]["has_enough_samples"])
        self.assertEqual(p_3["dist_series"][0]["stats"]["n"], 2)
        df_1 = df_3.iloc[:1].copy()
        p_1 = build_charts_payload(df_1, "Emas", df_ref=df_1, range_key="1M")
        self.assertEqual(p_1["dist_series"][0]["returns"], [])
        self.assertEqual(p_1["dist_meta"]["total_obs"], 0)
        self.assertTrue(bool(p_1["dist_meta"]["empty_reason"]))
    def test_single_day_custom_axis_info(self):
        day = pd.Timestamp("2026-05-15")
        df = enrich_dataframe(
            pd.DataFrame(
                {
                    "tanggal": [day],
                    "kategori": ["Logam Mulia"],
                    "komoditas": ["Emas"],
                    "kurs_usd_idr": [16200.0],
                    "harga_usd": [2300.0],
                }
            )
        )
        payload = build_charts_payload(
            df,
            "Emas",
            df_ref=df,
            range_key="CUSTOM",
            axis_start_dt=day,
            axis_end_dt=day,
        )
        self.assertTrue(payload["dual_axis"]["axis_start"].endswith("00:00:00"))
        self.assertTrue(payload["dual_axis"]["axis_end"].endswith("23:59:59"))
        self.assertEqual(payload["chart_meta"]["trading_days"], 1)
    def test_dual_axis_and_norm_preserve_full_daily_resolution_over_5_years(self):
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
        self.assertTrue(dual["is_daily"])
        unique_days = int(enriched["tanggal"].nunique())
        self.assertEqual(len(dual["dates"]), unique_days)
        self.assertEqual(len(dual["sec_return_pct"]), unique_days)
        self.assertEqual(len(dual["kurs_return_pct"]), unique_days)
        self.assertEqual(len(dual["harga_usd"]), unique_days)
        self.assertEqual(payload["norm_granularity"], "Harian")
        for item in payload["norm_series"]:
            self.assertEqual(len(item["raw_values"]), len(item["dates"]))