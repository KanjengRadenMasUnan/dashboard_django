import math
from pathlib import Path
import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_CSV_PATH = BASE_DIR / "data" / "komoditas_kurs_2021_2026.csv"
FRANKFURTER_USD_IDR_URL = "https://api.frankfurter.app/latest?from=USD&to=IDR"

COMMODITIES = [
    {"ticker": "CL=F", "kategori": "Energi", "komoditas": "Minyak Mentah WTI"},
    {"ticker": "GC=F", "kategori": "Logam Mulia", "komoditas": "Emas"},
    {"ticker": "HG=F", "kategori": "Logam Industri", "komoditas": "Tembaga"},
    {"ticker": "ZL=F", "kategori": "Pertanian", "komoditas": "Minyak Nabati (Soybean Oil)"},
]


def fetch_latest_kurs_fallback(
    timeout: int = 10,
    log_errors: bool = False,
) -> tuple[pd.Timestamp, float] | None:
    try:
        resp = requests.get(FRANKFURTER_USD_IDR_URL, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json()
        if not isinstance(payload, dict):
            return None
        rates = payload.get("rates")
        if not isinstance(rates, dict):
            return None
        rate = float(rates["IDR"])
        dt = pd.to_datetime(payload.get("date"), errors="coerce")
        if pd.isna(dt) or not math.isfinite(rate) or rate <= 0:
            return None
        if dt.tzinfo is not None:
            dt = dt.tz_convert("Asia/Jakarta").tz_localize(None)
        return dt.normalize(), rate
    except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
        if log_errors:
            print(f"[PERINGATAN] Fallback Frankfurter API gagal: {exc}")
    return None