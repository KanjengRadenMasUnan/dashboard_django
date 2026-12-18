from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import numpy as np
import pandas as pd
import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import yfinance as yf

from dashboard.models import BeritaKomoditas
from dashboard.services.data_pipeline import fmt_id_signed


BASE_DIR = Path(__file__).resolve().parent.parent.parent
CSV_PATH = BASE_DIR / "data" / "komoditas_kurs_2021_2026.csv"

COMMODITIES = [
    {"ticker": "CL=F", "kategori": "Energi", "komoditas": "Minyak Mentah WTI"},
    {"ticker": "GC=F", "kategori": "Logam Mulia", "komoditas": "Emas"},
    {"ticker": "HG=F", "kategori": "Logam Industri", "komoditas": "Tembaga"},
    {"ticker": "ZL=F", "kategori": "Pertanian", "komoditas": "Minyak Nabati (Soybean Oil)"},
]

NEWS_TICKERS = {c["ticker"]: c["komoditas"] for c in COMMODITIES}
NEWS_TICKERS["IDR=X"] = "Kurs USD/IDR"

FACTOR_THEMES = {
    "geopolitik_pasokan": {
        "label": "Geopolitik, Konflik & Gangguan Pasokan",
        "prototype": (
            "opec output cut production supply shortage disruption strike war "
            "conflict sanction embargo shipping blockade mine outage inventory drawdown "
            "geopolitical tension middle east export ban restriction"
        ),
        "up_note": "Potensi pengetatan pasokan atau ketegangan geopolitik cenderung mendorong harga naik.",
        "down_note": "Meredanya konflik, gencatan senjata, atau tambahan pasokan cenderung menekan harga turun.",
    },
    "suku_bunga_dolar": {
        "label": "Kebijakan Suku Bunga The Fed & Penguatan/Pelemahan Dolar AS",
        "prototype": (
            "fed federal reserve interest rate cut hike inflation cpi treasury yield "
            "powell monetary policy dollar index dxy safe haven central bank hawkish dovish"
        ),
        "up_note": "Ekspektasi pemangkasan suku bunga, inflasi, atau pelemahan Dolar AS sering menopang kenaikan harga komoditas global.",
        "down_note": "Sinyal suku bunga tinggi lebih lama atau penguatan Dolar AS sering menekan harga komoditas berdenominasi USD.",
    },
    "permintaan_industri": {
        "label": "Permintaan Global, Data Ekonomi & Industri",
        "prototype": (
            "demand china stimulus manufacturing pmi gdp growth recession slowdown "
            "consumption import export recovery electric vehicle infrastructure factory"
        ),
        "up_note": "Sinyal pemulihan ekonomi atau stimulus manufaktur meningkatkan ekspektasi permintaan global.",
        "down_note": "Kekhawatiran perlambatan ekonomi atau lemahnya data manufaktur menekan prospek permintaan.",
    },
    "cuaca_pangan": {
        "label": "Cuaca Ekstrem, Panen & Kebijakan Biodiesel/Pangan",
        "prototype": (
            "weather drought flood harvest crop yield soybean palm oil biodiesel biofuel "
            "el nino la nina agricultural usda acreage crush export tax food inflation"
        ),
        "up_note": "Risiko cuaca buruk, penurunan panen, atau dorongan mandat biodiesel berpotensi mengangkat harga.",
        "down_note": "Prospek panen melimpah, cuaca kondusif, atau stok pertanian tinggi cenderung melemahkan harga.",
    },
    "kurs_valas": {
        "label": "Pergerakan Nilai Tukar Rupiah (USD/IDR)",
        "prototype": (
            "rupiah idr usd exchange rate forex currency depreciation appreciation "
            "bank indonesia capital outflow emerging market dollar rupiah"
        ),
        "up_note": "Pelemahan kurs Rupiah terhadap Dolar AS memperbesar nilai konversi harga komoditas dalam IDR.",
        "down_note": "Penguatan kurs Rupiah terhadap Dolar AS meredam atau menurunkan nilai konversi harga dalam IDR.",
    },
}

BULLISH_TERMS = {
    "surge", "soar", "rally", "jump", "gain", "rise", "rose", "climb", "higher", "high",
    "cut", "cuts", "shortage", "conflict", "war", "sanction", "tight", "squeeze",
    "stimulus", "strong demand", "rate cut", "dovish", "weak dollar", "drought",
    "tariff", "outage", "rebound", "bullish", "record", "boost", "safe haven",
}

BEARISH_TERMS = {
    "fall", "fell", "drop", "plunge", "slump", "decline", "sink", "lower", "low",
    "glut", "oversupply", "surplus", "recession", "slowdown", "weak demand",
    "rate hike", "hawkish", "strong dollar", "ceasefire", "truce", "selloff",
    "retreat", "ease", "easing", "bearish", "bumper crop", "build", "builds", "pressure",
}

_ALL_POLARITY_TERMS = sorted(
    BULLISH_TERMS | BEARISH_TERMS,
    key=len,
    reverse=True,
)
_POLARITY_PATTERN = re.compile(
    "|".join(
        r"\b" + r"\s+".join(re.escape(part) for part in term.split()) + r"\b"
        for term in _ALL_POLARITY_TERMS
    )
)


def _polarity_score(text: str) -> float:
    lowered = text.lower()
    matched_bullish = set()
    matched_bearish = set()

    for match in _POLARITY_PATTERN.finditer(lowered):
        normalized = " ".join(match.group(0).split())
        if normalized in BULLISH_TERMS:
            matched_bullish.add(normalized)
        elif normalized in BEARISH_TERMS:
            matched_bearish.add(normalized)

    pos = len(matched_bullish)
    neg = len(matched_bearish)
    if pos == 0 and neg == 0:
        return 0.0
    return (pos - neg) / (pos + neg)


def _fetch_latest_kurs_fallback() -> tuple[pd.Timestamp, float] | None:
    try:
        resp = requests.get("https://api.frankfurter.dev/v2/rate/USD/IDR", timeout=8)
        resp.raise_for_status()
        data = resp.json()
        rate = float(data["rate"])
        dt = pd.to_datetime(data["date"]).normalize()
        if rate > 0:
            return dt, rate
    except Exception:
        return None
    return None


def _extract_history_close(ticker: str, period: str = "10d") -> pd.Series:
    hist = yf.Ticker(ticker).history(period=period, auto_adjust=False)
    if hist is None or hist.empty or "Close" not in hist.columns:
        return pd.Series(dtype=float)
    s = pd.to_numeric(hist["Close"], errors="coerce").dropna()
    s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
    return s[~s.index.duplicated(keep="last")]


def sync_latest_market_and_news() -> dict:
    kurs_series = _extract_history_close("IDR=X", period="10d")
    kurs_series = kurs_series[kurs_series > 0]
    fb = _fetch_latest_kurs_fallback()
    if fb is not None:
        fb_date, fb_rate = fb
        if fb_rate > 0 and fb_date not in kurs_series.index:
            kurs_series.loc[fb_date] = fb_rate
            kurs_series = kurs_series.sort_index()

    new_rows = []
    latest_date_str = None

    if not kurs_series.empty:
        for item in COMMODITIES:
            com_series = _extract_history_close(item["ticker"], period="10d")
            com_series = com_series[com_series > 0]
            if com_series.empty:
                continue

            merged = (
                pd.DataFrame({"Harga_USD": com_series})
                .join(pd.DataFrame({"Kurs_USD_IDR": kurs_series}), how="outer")
                .sort_index()
            )
            merged["Kurs_USD_IDR"] = merged["Kurs_USD_IDR"].ffill().bfill()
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

        combined = combined.sort_values(["Tanggal", "Komoditas"]).drop_duplicates(
            subset=["Tanggal", "Komoditas"], keep="last"
        ).reset_index(drop=True)
        combined.to_csv(CSV_PATH, index=False)
        rows_added = max(0, len(combined) - before_len)

    news_saved = 0
    for ticker, komoditas in NEWS_TICKERS.items():
        try:
            raw_news = yf.Ticker(ticker).news or []
        except Exception:
            continue

        for item in raw_news:
            content = item.get("content") if isinstance(item.get("content"), dict) else item
            title = str(content.get("title") or "").strip()
            if not title:
                continue

            summary = str(content.get("summary") or content.get("description") or "").strip()
            provider = content.get("provider")
            publisher = (
                provider.get("displayName") if isinstance(provider, dict) else content.get("publisher")
            ) or "Yahoo Finance"

            canonical = content.get("canonicalUrl")
            link = (
                canonical.get("url") if isinstance(canonical, dict) else (content.get("link") or item.get("link"))
            ) or ""
            if not link:
                continue

            pub_date_raw = content.get("pubDate") or content.get("displayTime")
            pub_ts = item.get("providerPublishTime")
            if pub_date_raw:
                dt = pd.to_datetime(pub_date_raw, errors="coerce")
                pub_date = dt.date() if pd.notna(dt) else datetime.now().date()
            elif pub_ts:
                pub_date = datetime.fromtimestamp(int(pub_ts), tz=timezone.utc).date()
            else:
                pub_date = datetime.now().date()

            _, created = BeritaKomoditas.objects.update_or_create(
                url=link[:700],
                komoditas=komoditas,
                defaults={
                    "tanggal": pub_date,
                    "ticker": ticker,
                    "judul": title[:500],
                    "ringkasan": summary,
                    "penerbit": str(publisher)[:150],
                },
            )
            if created:
                news_saved += 1

    return {
        "latest_date": latest_date_str,
        "price_rows_added": rows_added,
        "news_saved": news_saved,
        "latest_price_df": df_new if new_rows else pd.DataFrame(),
    }


def analyze_commodity_on_click(
    komoditas: str,
    tanggal_iso: str,
    ret_idr: float,
    ret_usd: float,
    ret_kurs: float,
) -> dict:
    is_up = ret_idr >= 0
    arah_label = "Naik" if is_up else "Turun"

    try:
        target_date = datetime.strptime(tanggal_iso, "%Y-%m-%d").date()
    except ValueError:
        target_date = datetime.now().date()

    articles = list(
        BeritaKomoditas.objects.filter(
            komoditas__in=[komoditas, "Kurs USD/IDR"],
            tanggal__range=(target_date - timedelta(days=7), target_date + timedelta(days=2)),
        ).order_by("-tanggal")[:25]
    )
    used_fallback_news = False
    if len(articles) < 3:
        fallback_articles = list(
            BeritaKomoditas.objects.filter(
                komoditas__in=[komoditas, "Kurs USD/IDR"]
            ).order_by("-tanggal")[:25]
        )
        if len(fallback_articles) > len(articles):
            articles = fallback_articles
            used_fallback_news = True

    theme_keys = list(FACTOR_THEMES.keys())
    theme_scores = {k: 0.0 for k in theme_keys}
    theme_articles = {k: [] for k in theme_keys}
    counter_articles = []

    if articles:
        theme_docs = [FACTOR_THEMES[k]["prototype"] for k in theme_keys]
        article_docs = [f"{a.judul}. {a.ringkasan}" for a in articles]

        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1)
        tfidf_matrix = vectorizer.fit_transform(theme_docs + article_docs)
        theme_vecs = tfidf_matrix[: len(theme_keys)]
        article_vecs = tfidf_matrix[len(theme_keys) :]
        sim_matrix = cosine_similarity(article_vecs, theme_vecs)

        for idx, art in enumerate(articles):
            row_sims = sim_matrix[idx]
            best_t_idx = int(np.argmax(row_sims))
            best_sim = float(row_sims[best_t_idx])
            if best_sim < 0.02:
                continue

            best_key = theme_keys[best_t_idx]
            text = article_docs[idx]
            pol = _polarity_score(text)

            is_bullish = pol > 0.1
            is_bearish = pol < -0.1
            is_aligned = (is_up and is_bullish) or ((not is_up) and is_bearish)
            is_counter = (is_up and is_bearish) or ((not is_up) and is_bullish)
            sentimen_label = (
                "Bullish / Naik"
                if is_bullish
                else ("Bearish / Turun" if is_bearish else "Netral")
            )

            art_payload = {
                "judul": art.judul,
                "penerbit": art.penerbit,
                "tanggal": art.tanggal.strftime("%d %b %Y"),
                "url": art.url,
                "sentimen": sentimen_label,
                "relevansi": round(min(99.0, best_sim * 100.0), 1),
            }

            if is_counter:
                counter_articles.append(art_payload)
                continue

            if is_aligned:
                direction_weight = 1.0 + abs(pol)
                priority = 2
            else:
                direction_weight = 0.45
                priority = 1

            day_gap = abs((target_date - art.tanggal).days)
            recency_weight = 1.0 / (1.0 + 0.25 * day_gap)
            evidence = best_sim * recency_weight * direction_weight

            theme_scores[best_key] += evidence
            theme_articles[best_key].append((priority, evidence, art_payload))

    total_move = abs(ret_usd) + abs(ret_kurs)
    if total_move > 0:
        kurs_share = abs(ret_kurs) / total_move
        kurs_aligned = (is_up and ret_kurs > 0) or ((not is_up) and ret_kurs < 0)
        if kurs_aligned:
            theme_scores["kurs_valas"] += max(0.05, kurs_share * 0.45)

    active_items = [(k, v) for k, v in theme_scores.items() if v > 0]
    active_items.sort(key=lambda x: x[1], reverse=True)

    ret_idr_fmt = f"{fmt_id_signed(ret_idr, 2)}%"
    ret_usd_fmt = f"{fmt_id_signed(ret_usd, 2)}%"
    ret_kurs_fmt = f"{fmt_id_signed(ret_kurs, 2)}%"

    if not active_items:
        raw_usd = max(0.1, abs(ret_usd))
        raw_kurs = max(0.05, abs(ret_kurs))
        s = raw_usd + raw_kurs
        pct_usd = round((raw_usd / s) * 100)
        pct_kurs = 100 - pct_usd
        empty_reason = (
            "Belum ada berita tersimpan untuk diolah ML. Tekan tombol Sinkronkan Data Terbaru agar sistem dapat mengekstrak faktor dari berita yfinance."
            if not articles
            else "Belum ada berita dengan kemiripan topik yang memadai untuk mendukung arah pergerakan ini."
        )
        possibilities = [
            {
                "tema": "Pergerakan Pasar Global (USD)",
                "probabilitas": pct_usd,
                "penjelasan": empty_reason,
                "berita": [],
            },
            {
                "tema": FACTOR_THEMES["kurs_valas"]["label"],
                "probabilitas": pct_kurs,
                "penjelasan": FACTOR_THEMES["kurs_valas"]["up_note" if is_up else "down_note"],
                "berita": [],
            },
        ]
        summary_text = (
            "Belum ada artikel berita di database. Persentase di bawah sementara dihitung "
            "dari perbandingan perubahan harga global (USD) dan kurs USD/IDR."
            if not articles
            else "Artikel yang tersedia tidak memiliki kemiripan topik yang cukup tinggi dengan tema faktor. "
            "Persentase sementara dihitung dari perbandingan perubahan harga global (USD) dan kurs USD/IDR."
        )
    else:
        top_items = active_items[:4]
        total_score = sum(v for _, v in top_items) or 1.0
        raw_pcts = [int(round((v / total_score) * 100)) for _, v in top_items]
        diff = 100 - sum(raw_pcts)
        raw_pcts[0] = max(1, raw_pcts[0] + diff)

        possibilities = []
        for (k, _), pct in zip(top_items, raw_pcts):
            info = FACTOR_THEMES[k]
            note = info["up_note"] if is_up else info["down_note"]
            ranked_articles = sorted(
                theme_articles[k],
                key=lambda item: (item[0], item[1]),
                reverse=True,
            )
            possibilities.append(
                {
                    "tema": info["label"],
                    "probabilitas": pct,
                    "penjelasan": note,
                    "berita": [item[2] for item in ranked_articles[:2]],
                }
            )

        lead = possibilities[0]
        summary_text = (
            f"Berdasarkan analisis {len(articles)} berita dan pergerakan kurs, "
            f"{arah_label.lower()} sebesar {ret_idr_fmt} paling mungkin berkaitan dengan "
            f"\"{lead['tema']}\" (~{lead['probabilitas']}%). Angka ini bersifat estimasi kemungkinan, bukan kepastian mutlak."
        )

    if used_fallback_news:
        summary_text += (
            " Catatan: berita pada rentang tanggal kejadian kurang dari 3 artikel, "
            "sehingga analisis turut menggunakan berita terbaru yang tersimpan di database (bukan khusus dari tanggal tersebut)."
        )

    return {
        "komoditas": komoditas,
        "tanggal": target_date.strftime("%d %b %Y"),
        "is_up": is_up,
        "arah_label": arah_label,
        "ret_idr": ret_idr_fmt,
        "ret_usd": ret_usd_fmt,
        "ret_kurs": ret_kurs_fmt,
        "jumlah_berita_dianalisis": len(articles),
        "menggunakan_fallback_berita": used_fallback_news,
        "ringkasan": summary_text,
        "kemungkinan": possibilities,
        "sentimen_kontra": counter_articles[:2],
    }
