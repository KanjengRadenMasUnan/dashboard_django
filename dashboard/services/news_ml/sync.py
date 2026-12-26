import logging
import numpy as np
import pandas as pd
import requests
import yfinance as yf
from dashboard.models import BeritaKomoditas
from dashboard.services.market_common import COMMODITIES, fetch_latest_kurs_fallback
from datetime import datetime, timezone
from django.db import transaction
from django.utils import timezone as dj_timezone
from .config import CSV_PATH, NEWS_TICKERS
logger = logging.getLogger(__name__)
def _fetch_balanced_news(
    komoditas: str,
    start_date=None,
    end_date=None,
    max_total: int = 25,
    max_fx: int = 8,
) -> list:
    fx_qs = BeritaKomoditas.objects.filter(komoditas="Kurs USD/IDR")
    if start_date is not None and end_date is not None:
        fx_qs = fx_qs.filter(tanggal__range=(start_date, end_date))
    if komoditas == "Kurs USD/IDR":
        return list(fx_qs.order_by("-tanggal", "-id")[:max_total])
    com_qs = BeritaKomoditas.objects.filter(komoditas=komoditas)
    if start_date is not None and end_date is not None:
        com_qs = com_qs.filter(tanggal__range=(start_date, end_date))
    fx_articles = list(fx_qs.order_by("-tanggal", "-id")[:max_fx])
    com_limit = max(0, max_total - len(fx_articles))
    com_articles = list(com_qs.order_by("-tanggal", "-id")[:com_limit])
    combined = com_articles + fx_articles
    combined.sort(key=lambda a: (a.tanggal, a.id), reverse=True)
    return combined[:max_total]
def _extract_history_close(ticker: str, period: str = "10d") -> pd.Series:
    hist = yf.Ticker(ticker).history(period=period, auto_adjust=False)
    if hist is None or hist.empty or "Close" not in hist.columns:
        return pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    close_col = hist["Close"]
    if isinstance(close_col, pd.DataFrame):
        close_col = close_col.iloc[:, 0]
    s = pd.to_numeric(close_col, errors="coerce")
    s = s.replace([np.inf, -np.inf], np.nan).dropna()
    if s.empty:
        return pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    idx = pd.to_datetime(s.index)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    s.index = idx.normalize()
    s = s.sort_index()
    return s[~s.index.duplicated(keep="last")]
def sync_latest_market_and_news() -> dict:
    today_ts = pd.Timestamp(dj_timezone.localdate()).normalize()
    kurs_series = _extract_history_close("IDR=X", period="10d")
    if not kurs_series.empty:
        kurs_series = kurs_series[(kurs_series > 0) & (kurs_series.index <= today_ts)]
    if not kurs_series.empty:
        fb = fetch_latest_kurs_fallback(timeout=8, log_errors=False)
        if fb is not None:
            fb_date, fb_rate = fb
            if fb_date > kurs_series.index.max() and fb_date <= today_ts:
                kurs_series.loc[fb_date] = fb_rate
                kurs_series = kurs_series.sort_index()
    if kurs_series.empty and CSV_PATH.exists():
        try:
            csv_kurs = pd.read_csv(CSV_PATH)
            if not csv_kurs.empty and "Kurs_USD_IDR" in csv_kurs.columns and "Tanggal" in csv_kurs.columns:
                csv_kurs["Tanggal"] = pd.to_datetime(csv_kurs["Tanggal"]).dt.normalize()
                csv_kurs = csv_kurs[csv_kurs["Tanggal"] <= today_ts]
                if not csv_kurs.empty:
                    kurs_series = (
                        csv_kurs.set_index("Tanggal")["Kurs_USD_IDR"]
                        .sort_index()
                    )
                    kurs_series = kurs_series[kurs_series > 0]
                    logger.info(
                        "Menggunakan kurs USD/IDR dari CSV lokal (%d baris) karena Yahoo Finance dan fallback API gagal.",
                        len(kurs_series),
                    )
        except Exception as exc:
            logger.warning("Gagal memuat kurs dari CSV lokal: %s", exc)
    if kurs_series.empty:
        logger.warning(
            "Tidak dapat memperoleh data kurs USD/IDR dari Yahoo Finance, fallback API Frankfurter, atau CSV lokal. "
            "Sinkronisasi harga komoditas akan dilewati."
        )
    new_rows = []
    latest_date_str = None
    if not kurs_series.empty:
        for item in COMMODITIES:
            com_series = _extract_history_close(item["ticker"], period="10d")
            if com_series.empty:
                continue
            com_series = com_series[(com_series > 0) & (com_series.index <= today_ts)]
            if com_series.empty:
                continue
            merged = (
                pd.DataFrame({"Harga_USD": com_series})
                .join(pd.DataFrame({"Kurs_USD_IDR": kurs_series}), how="outer")
                .sort_index()
            )
            merged["Kurs_USD_IDR"] = merged["Kurs_USD_IDR"].ffill()
            merged = merged.dropna(subset=["Harga_USD", "Kurs_USD_IDR"])
            if merged.empty:
                continue
            merged.index.name = "Tanggal"
            merged = merged.reset_index()
            merged["Tanggal"] = pd.to_datetime(merged["Tanggal"]).dt.strftime("%Y-%m-%d")
            merged["Kategori"] = item["kategori"]
            merged["Komoditas"] = item["komoditas"]
            merged["Kurs_USD_IDR"] = merged["Kurs_USD_IDR"].round(2)
            merged["Harga_USD"] = merged["Harga_USD"].round(4)
            new_rows.append(
                merged[["Tanggal", "Kategori", "Komoditas", "Kurs_USD_IDR", "Harga_USD"]]
            )
    rows_added = 0
    df_new = pd.DataFrame()
    if new_rows:
        df_new = pd.concat(new_rows, ignore_index=True)
        latest_date_str = str(df_new["Tanggal"].max())
        CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
        if CSV_PATH.exists():
            df_existing = pd.read_csv(CSV_PATH)
            before_len = len(df_existing)
            combined = pd.concat([df_existing, df_new], ignore_index=True)
        else:
            before_len = 0
            combined = df_new
        combined = (
            combined.sort_values(["Tanggal", "Komoditas"])
            .drop_duplicates(subset=["Tanggal", "Komoditas"], keep="last")
            .reset_index(drop=True)
        )
        combined.to_csv(CSV_PATH, index=False)
        rows_added = max(0, len(combined) - before_len)
    news_map: dict[tuple[str, str], BeritaKomoditas] = {}
    jakarta_tz = dj_timezone.get_default_timezone()
    for ticker, komoditas in NEWS_TICKERS.items():
        try:
            raw_news = yf.Ticker(ticker).news or []
        except (ValueError, TypeError, KeyError, OSError, AttributeError, requests.RequestException):
            continue
        for item in raw_news:
            if not isinstance(item, dict):
                continue
            content = item.get("content") if isinstance(item.get("content"), dict) else item
            if not isinstance(content, dict):
                content = item
            title = str(content.get("title") or "").strip()
            if not title:
                continue
            summary = str(content.get("summary") or content.get("description") or "").strip()
            provider = content.get("provider")
            publisher = (
                provider.get("displayName")
                if isinstance(provider, dict)
                else (content.get("publisher") or "Yahoo Finance")
            )
            canonical = content.get("canonicalUrl")
            link = str(
                canonical.get("url")
                if isinstance(canonical, dict)
                else (content.get("link") or item.get("link") or "")
            ).strip()
            if not link or not link.startswith(("http://", "https://")) or len(link) > 700:
                continue
            pub_date_raw = content.get("pubDate") or content.get("displayTime")
            pub_ts = item.get("providerPublishTime")
            if pub_date_raw:
                dt = pd.to_datetime(pub_date_raw, errors="coerce")
                if pd.notna(dt):
                    pub_date = (
                        dt.tz_convert(jakarta_tz).date()
                        if dt.tzinfo is not None
                        else dt.date()
                    )
                else:
                    pub_date = dj_timezone.localdate()
            elif pub_ts:
                try:
                    pub_date = (
                        datetime.fromtimestamp(int(pub_ts), tz=timezone.utc)
                        .astimezone(jakarta_tz)
                        .date()
                    )
                except (TypeError, ValueError, OSError):
                    pub_date = dj_timezone.localdate()
            else:
                pub_date = dj_timezone.localdate()
            news_map[(link, komoditas)] = BeritaKomoditas(
                tanggal=pub_date,
                ticker=ticker,
                komoditas=komoditas,
                judul=title[:500],
                ringkasan=summary,
                penerbit=str(publisher)[:150],
                url=link,
            )
    news_saved = 0
    if news_map:
        with transaction.atomic():
            before_news = BeritaKomoditas.objects.count()
            BeritaKomoditas.objects.bulk_create(
                list(news_map.values()),
                batch_size=200,
                update_conflicts=True,
                unique_fields=["url", "komoditas"],
                update_fields=["tanggal", "ticker", "judul", "ringkasan", "penerbit"],
            )
            news_saved = max(0, BeritaKomoditas.objects.count() - before_news)
    return {
        "latest_date": latest_date_str,
        "price_rows_added": rows_added,
        "news_saved": news_saved,
        "latest_price_df": df_new,
    }