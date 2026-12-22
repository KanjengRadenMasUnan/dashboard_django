from datetime import datetime, timedelta, timezone
import math
import re
from django.db import transaction
from django.utils import timezone as dj_timezone
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import yfinance as yf

from dashboard.models import BeritaKomoditas
from dashboard.services.data_pipeline import fmt_id_signed
from dashboard.services.market_common import (
    COMMODITIES,
    DEFAULT_CSV_PATH,
    fetch_latest_kurs_fallback,
)

CSV_PATH = DEFAULT_CSV_PATH

NEWS_TICKERS = {c["ticker"]: c["komoditas"] for c in COMMODITIES}
NEWS_TICKERS["IDR=X"] = "Kurs USD/IDR"

FACTOR_THEMES = {
    "geopolitik_pasokan": {
        "label": "Geopolitik, Konflik & Gangguan Pasokan",
        "prototype": (
            "opec crude_oil wti brent petroleum barrel refinery output cut production "
            "supply shortage disruption strike war conflict sanction embargo shipping blockade "
            "mine smelter outage inventory drawdown stockpile geopolitical tension middle east "
            "ceasefire truce oversupply glut surplus export ban restriction"
        ),
        "up_note": "Potensi pengetatan pasokan atau ketegangan geopolitik cenderung mendorong harga naik.",
        "down_note": "Meredanya konflik, gencatan senjata, atau tambahan pasokan cenderung menekan harga turun.",
        "flat_note": "Keseimbangan sentimen pasokan dan geopolitik berkaitan dengan pergerakan harga yang cenderung stagnan.",
    },
    "suku_bunga_dolar": {
        "label": "Kebijakan Suku Bunga The Fed & Penguatan/Pelemahan Dolar AS",
        "prototype": (
            "fed federal reserve interest rate cut hike inflation cpi treasury yield "
            "powell monetary policy dollar index dxy safe haven central bank hawkish dovish"
        ),
        "up_note": "Ekspektasi pemangkasan suku bunga, inflasi, atau pelemahan Dolar AS sering menopang kenaikan harga komoditas global.",
        "down_note": "Sinyal suku bunga tinggi lebih lama atau penguatan Dolar AS sering menekan harga komoditas berdenominasi USD.",
        "flat_note": "Sikap pasar yang menunggu kepastian kebijakan suku bunga dan arah Dolar AS berkaitan dengan pergerakan harga yang terbatas.",
    },
    "permintaan_industri": {
        "label": "Permintaan Global, Data Ekonomi & Industri",
        "prototype": (
            "demand china stimulus manufacturing pmi gdp growth recession slowdown "
            "consumption import export recovery electric vehicle infrastructure factory industrial"
        ),
        "up_note": "Sinyal pemulihan ekonomi atau stimulus manufaktur meningkatkan ekspektasi permintaan global.",
        "down_note": "Kekhawatiran perlambatan ekonomi atau lemahnya data manufaktur menekan prospek permintaan.",
        "flat_note": "Sinyal permintaan global yang campuran berkaitan dengan pergerakan harga yang cenderung mendatar.",
    },
    "cuaca_pangan": {
        "label": "Cuaca Ekstrem, Panen & Kebijakan Biodiesel/Pangan",
        "prototype": (
            "weather drought flood harvest crop yield soybean soyoil soybean_oil palm_oil "
            "vegetable_oil cooking_oil edible_oil canola biodiesel biofuel el nino la nina "
            "agricultural usda acreage crush grain meal food inflation"
        ),
        "up_note": "Risiko cuaca buruk, penurunan panen, atau dorongan mandat biodiesel berpotensi mengangkat harga.",
        "down_note": "Prospek panen melimpah, cuaca kondusif, atau stok pertanian tinggi cenderung melemahkan harga.",
        "flat_note": "Prospek cuaca dan pasokan pangan yang relatif berimbang berkaitan dengan pergerakan harga yang stabil.",
    },
    "kurs_valas": {
        "label": "Pergerakan Nilai Tukar Rupiah (USD/IDR)",
        "prototype": (
            "rupiah idr usd_idr exchange rate forex currency depreciation appreciation "
            "bank indonesia capital outflow inflow emerging market dollar"
        ),
        "up_note": "Pelemahan kurs Rupiah terhadap Dolar AS memperbesar nilai konversi harga komoditas dalam IDR.",
        "down_note": "Penguatan kurs Rupiah terhadap Dolar AS meredam atau menurunkan nilai konversi harga dalam IDR.",
        "flat_note": "Kurs Rupiah terhadap Dolar AS yang relatif stabil menahan perubahan nilai konversi domestik.",
    },
}

_TOPIC_PHRASE_MAP = [
    (re.compile(r"\bsoybean\s+oil\b", re.IGNORECASE), "soybean_oil"),
    (re.compile(r"\bpalm\s+oil\b", re.IGNORECASE), "palm_oil"),
    (re.compile(r"\bvegetable\s+oil\b", re.IGNORECASE), "vegetable_oil"),
    (re.compile(r"\bcooking\s+oil\b", re.IGNORECASE), "cooking_oil"),
    (re.compile(r"\bedible\s+oil\b", re.IGNORECASE), "edible_oil"),
    (re.compile(r"\bcrude\s+oil\b", re.IGNORECASE), "crude_oil"),
    (re.compile(r"\bheating\s+oil\b", re.IGNORECASE), "heating_oil"),
    (re.compile(r"\bmineral\s+oil\b", re.IGNORECASE), "mineral_oil"),
    (re.compile(r"\busd\s*/\s*idr\b", re.IGNORECASE), "usd_idr"),
]

_NEGATION_TOKENS = {
    "no", "not", "never", "without", "unlikely",
    "denies", "denied", "fails", "failed", "avoid", "avoids", "ruled", "averted",
}

COMMODITY_BULLISH_GROUPS = {
    "surge": ("surge", "surges", "surging", "surged"),
    "soar": ("soar", "soars", "soaring", "soared"),
    "rally": ("rally", "rallies", "rallying", "rallied"),
    "jump": ("jump", "jumps", "jumping", "jumped"),
    "gain": ("gain", "gains", "gaining", "gained"),
    "rise": ("rise", "rises", "rising", "rose", "risen"),
    "climb": ("climb", "climbs", "climbing", "climbed"),
    "higher": ("higher", "record high", "all time high"),
    "output_cut": (
        "output cut", "production cut", "supply cut", "opec cut",
        "cuts output", "cut output", "cuts production", "cut production",
    ),
    "shortage": ("shortage", "shortages", "deficit", "tight supply", "tightening", "squeeze"),
    "conflict": (
        "conflict", "war", "attack", "attacks", "sanction", "sanctions",
        "embargo", "blockade", "strike", "strikes", "outage", "outages",
        "disruption", "disruptions",
    ),
    "stimulus": (
        "stimulus", "strong demand", "demand recovery",
        "rebound", "rebounds", "rebounding", "boost", "boosts", "boosted",
    ),
    "dovish": ("rate cut", "rate cuts", "dovish", "weak dollar", "weaker dollar", "soft dollar"),
    "drought": ("drought", "droughts", "flood", "floods", "freeze", "crop loss"),
    "bullish": ("bullish", "safe haven", "drawdown", "inventory draw"),
}

COMMODITY_BEARISH_GROUPS = {
    "fall": ("fall", "falls", "falling", "fell", "fallen"),
    "drop": ("drop", "drops", "dropping", "dropped"),
    "plunge": ("plunge", "plunges", "plunging", "plunged"),
    "slump": ("slump", "slumps", "slumping", "slumped"),
    "decline": ("decline", "declines", "declining", "declined"),
    "sink": ("sink", "sinks", "sinking", "sank"),
    "lower": ("lower", "record low", "multi year low"),
    "glut": (
        "glut", "oversupply", "surplus", "excess supply",
        "inventory build", "stockpile build", "crude build",
    ),
    "slowdown": (
        "recession", "slowdown", "weak demand",
        "demand cut", "forecast cut", "contraction", "sluggish",
    ),
    "hawkish": ("rate hike", "rate hikes", "hawkish", "strong dollar", "stronger dollar", "firm dollar"),
    "peace": ("ceasefire", "truce", "peace deal", "peace talks", "de escalation"),
    "selloff": (
        "selloff", "sell off", "retreat", "retreats", "retreating",
        "ease", "eases", "easing", "eased",
        "under pressure", "downward pressure", "pressured",
    ),
    "bearish": (
        "bearish", "bumper crop", "record harvest",
        "output hike", "output increase", "production increase", "supply boost",
    ),
}

FX_IDR_UP_GROUPS = {
    "strong_dollar": (
        "strong dollar", "stronger dollar", "firm dollar",
        "dollar rises", "dollar gains", "dollar rallies", "dollar climbs",
        "dollar surge", "dollar surges", "dxy rises", "dxy gains",
    ),
    "idr_weak": (
        "rupiah weakens", "rupiah falls", "rupiah drops", "rupiah slips", "rupiah slides",
        "idr weakens", "idr falls", "rupiah depreciation", "currency depreciation",
    ),
    "hawkish": (
        "rate hike", "rate hikes", "hawkish", "higher yields",
        "treasury yields rise", "capital outflow", "capital outflows", "risk off",
    ),
    "surge": ("surge", "surges", "surging", "surged", "rally", "rallies", "jump", "jumps", "higher"),
}

FX_IDR_DOWN_GROUPS = {
    "weak_dollar": (
        "weak dollar", "weaker dollar", "soft dollar",
        "dollar falls", "dollar drops", "dollar weakens", "dollar slips",
        "dollar slides", "dollar retreat", "dxy falls", "dxy drops",
    ),
    "idr_strong": (
        "rupiah strengthens", "rupiah rises", "rupiah gains", "rupiah rallies",
        "idr strengthens", "idr rises", "rupiah appreciation", "currency appreciation",
    ),
    "dovish": (
        "rate cut", "rate cuts", "dovish", "lower yields",
        "capital inflow", "capital inflows", "risk on",
    ),
    "fall": (
        "fall", "falls", "falling", "fell", "drop", "drops",
        "decline", "declines", "lower", "retreat", "retreats",
        "ease", "eases", "easing",
    ),
}


def _normalize_topic_text(text: str) -> str:
    result = text
    for pattern, replacement in _TOPIC_PHRASE_MAP:
        result = pattern.sub(replacement, result)
    return result


def _build_polarity_matcher(
    pos_groups: dict[str, tuple[str, ...]],
    neg_groups: dict[str, tuple[str, ...]],
) -> tuple[re.Pattern, dict[str, tuple[int, str]]]:
    lookup: dict[str, tuple[int, str]] = {}
    for canonical, phrases in pos_groups.items():
        for phrase in phrases:
            key = " ".join(re.split(r"[\s-]+", phrase.strip().lower()))
            lookup[key] = (1, canonical)
    for canonical, phrases in neg_groups.items():
        for phrase in phrases:
            key = " ".join(re.split(r"[\s-]+", phrase.strip().lower()))
            lookup[key] = (-1, canonical)

    ordered_terms = sorted(lookup.keys(), key=len, reverse=True)
    pattern = re.compile(
        "|".join(
            r"\b" + r"[\s-]+".join(re.escape(part) for part in term.split()) + r"\b"
            for term in ordered_terms
        )
    )
    return pattern, lookup


_COMMODITY_POLARITY_PATTERN, _COMMODITY_POLARITY_LOOKUP = _build_polarity_matcher(
    COMMODITY_BULLISH_GROUPS,
    COMMODITY_BEARISH_GROUPS,
)
_FX_POLARITY_PATTERN, _FX_POLARITY_LOOKUP = _build_polarity_matcher(
    FX_IDR_UP_GROUPS,
    FX_IDR_DOWN_GROUPS,
)


def _is_negated(text: str, start_idx: int) -> bool:
    prefix = text[max(0, start_idx - 36):start_idx]
    clause_tail = re.split(r"[.,;:!?]|\b(?:but|however|while|although|yet)\b", prefix)[-1]
    tokens = re.findall(r"[a-z]+", clause_tail)
    return any(tok in _NEGATION_TOKENS for tok in tokens[-3:])


def _polarity_score(text: str, is_fx: bool = False) -> float:
    lowered = text.lower()
    pattern, lookup = (
        (_FX_POLARITY_PATTERN, _FX_POLARITY_LOOKUP)
        if is_fx
        else (_COMMODITY_POLARITY_PATTERN, _COMMODITY_POLARITY_LOOKUP)
    )
    matched_pos = set()
    matched_neg = set()

    for match in pattern.finditer(lowered):
        normalized = " ".join(re.split(r"[\s-]+", match.group(0)))
        entry = lookup.get(normalized)
        if entry is None:
            continue
        direction, canonical = entry
        if _is_negated(lowered, match.start()):
            direction = -direction
        if direction > 0:
            matched_pos.add(canonical)
        else:
            matched_neg.add(canonical)

    pos = len(matched_pos)
    neg = len(matched_neg)
    if pos == 0 and neg == 0:
        return 0.0
    return (pos - neg) / (pos + neg)


def _allocate_percentages(items: list[tuple[str, float]]) -> list[int]:
    total = sum(v for _, v in items)
    if total <= 0:
        return [0 for _ in items]
    exact = [(v / total) * 100.0 for _, v in items]
    floors = [int(math.floor(x)) for x in exact]
    remainder = 100 - sum(floors)
    order = sorted(
        range(len(items)),
        key=lambda i: (exact[i] - floors[i], exact[i]),
        reverse=True,
    )
    for idx in order[:remainder]:
        floors[idx] += 1
    return floors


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
        return pd.Series(dtype=float)
    close_col = hist["Close"]
    if isinstance(close_col, pd.DataFrame):
        close_col = close_col.iloc[:, 0]
    s = pd.to_numeric(close_col, errors="coerce")
    s = s.replace([np.inf, -np.inf], np.nan).dropna()
    if s.empty:
        return pd.Series(dtype=float)
    idx = pd.to_datetime(s.index)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    s.index = idx.normalize()
    s = s.sort_index()
    return s[~s.index.duplicated(keep="last")]


def sync_latest_market_and_news() -> dict:
    today_ts = pd.Timestamp(dj_timezone.localdate()).normalize()
    kurs_series = _extract_history_close("IDR=X", period="10d")
    kurs_series = kurs_series[(kurs_series > 0) & (kurs_series.index <= today_ts)]

    if not kurs_series.empty:
        fb = fetch_latest_kurs_fallback(timeout=8, log_errors=False)
        if fb is not None:
            fb_date, fb_rate = fb
            if fb_date > kurs_series.index.max() and fb_date <= today_ts:
                kurs_series.loc[fb_date] = fb_rate
                kurs_series = kurs_series.sort_index()

    new_rows = []
    latest_date_str = None

    if not kurs_series.empty:
        for item in COMMODITIES:
            com_series = _extract_history_close(item["ticker"], period="10d")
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
        except Exception:
            continue

        for item in raw_news:
            if not isinstance(item, dict):
                continue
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


def analyze_commodity_on_click(
    komoditas: str,
    tanggal_iso: str,
    ret_idr: float,
    ret_usd: float,
    ret_kurs: float,
) -> dict:
    is_flat = abs(ret_idr) < 1e-6
    is_up = ret_idr > 0 and not is_flat
    arah_label = "Stagnan" if is_flat else ("Naik" if is_up else "Turun")
    note_key = "flat_note" if is_flat else ("up_note" if is_up else "down_note")

    try:
        target_date = datetime.strptime(tanggal_iso, "%Y-%m-%d").date()
    except ValueError:
        target_date = dj_timezone.localdate()

    window_articles = _fetch_balanced_news(
        komoditas,
        start_date=target_date - timedelta(days=7),
        end_date=target_date + timedelta(days=2),
    )
    in_window_ids = {a.id for a in window_articles}
    articles = window_articles
    used_fallback_news = False

    if len(articles) < 3:
        fallback_articles = _fetch_balanced_news(komoditas)
        if len(fallback_articles) > len(articles):
            articles = fallback_articles
            used_fallback_news = True

    theme_keys = list(FACTOR_THEMES.keys())
    theme_scores = {k: 0.0 for k in theme_keys}
    theme_articles = {k: [] for k in theme_keys}
    counter_articles = []

    if articles:
        theme_docs = [FACTOR_THEMES[k]["prototype"] for k in theme_keys]
        raw_article_docs = [f"{a.judul}. {a.ringkasan}" for a in articles]
        normalized_docs = [_normalize_topic_text(doc) for doc in raw_article_docs]

        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
            min_df=1,
        )
        tfidf_matrix = vectorizer.fit_transform(theme_docs + normalized_docs)
        theme_vecs = tfidf_matrix[: len(theme_keys)]
        article_vecs = tfidf_matrix[len(theme_keys) :]
        sim_matrix = cosine_similarity(article_vecs, theme_vecs)

        for idx, art in enumerate(articles):
            row_sims = sim_matrix[idx]
            best_t_idx = int(np.argmax(row_sims))
            best_sim = float(row_sims[best_t_idx])
            if best_sim < 0.05:
                continue

            best_key = theme_keys[best_t_idx]
            is_fx_article = art.komoditas == "Kurs USD/IDR"
            pol = _polarity_score(raw_article_docs[idx], is_fx=is_fx_article)

            is_bullish = pol > 0.1
            is_bearish = pol < -0.1

            if is_flat:
                is_aligned = not (is_bullish or is_bearish)
                is_counter = is_bullish or is_bearish
            else:
                is_aligned = (is_up and is_bullish) or ((not is_up) and is_bearish)
                is_counter = (is_up and is_bearish) or ((not is_up) and is_bullish)

            if is_fx_article:
                sentimen_label = (
                    "Kurs Naik / IDR Melemah"
                    if is_bullish
                    else ("Kurs Turun / IDR Menguat" if is_bearish else "Netral")
                )
            else:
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
                direction_weight = 1.0 if is_flat else (1.0 + abs(pol))
                priority = 2
            else:
                direction_weight = 0.45
                priority = 1

            if art.id in in_window_ids:
                day_gap = abs((target_date - art.tanggal).days)
                recency_weight = 1.0 / (1.0 + 0.25 * day_gap)
            elif in_window_ids:
                recency_weight = 0.15
            else:
                recency_weight = 0.5

            evidence = best_sim * recency_weight * direction_weight
            theme_scores[best_key] += evidence
            theme_articles[best_key].append((priority, evidence, art_payload))

    total_move = abs(ret_usd) + abs(ret_kurs)
    if total_move > 0 and not is_flat:
        kurs_share = abs(ret_kurs) / total_move
        kurs_aligned = (is_up and ret_kurs > 0) or ((not is_up) and ret_kurs < 0)
        if kurs_aligned:
            theme_scores["kurs_valas"] += kurs_share * 0.45

    active_items = [(k, v) for k, v in theme_scores.items() if v > 0]
    active_items.sort(key=lambda x: x[1], reverse=True)

    ret_idr_fmt = f"{fmt_id_signed(ret_idr, 2)}%"
    ret_usd_fmt = f"{fmt_id_signed(ret_usd, 2)}%"
    ret_kurs_fmt = f"{fmt_id_signed(ret_kurs, 2)}%"

    if not active_items:
        if total_move == 0:
            pct_usd = 50
            pct_kurs = 50
        else:
            raw_usd = max(0.1, abs(ret_usd))
            raw_kurs = max(0.05, abs(ret_kurs))
            denom = raw_usd + raw_kurs
            pct_usd = round((raw_usd / denom) * 100)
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
                "penjelasan": FACTOR_THEMES["kurs_valas"][note_key],
                "berita": [],
            },
        ]
        summary_text = (
            "Belum ada artikel berita di database. Bobot relatif sementara dihitung "
            "dari perbandingan perubahan harga global (USD) dan kurs USD/IDR."
            if not articles
            else "Artikel yang tersedia tidak memiliki kemiripan topik yang cukup tinggi dengan tema faktor. "
            "Bobot relatif sementara dihitung dari perbandingan perubahan harga global (USD) dan kurs USD/IDR."
        )
    else:
        top_items = active_items[:4]
        raw_pcts = _allocate_percentages(top_items)

        possibilities = []
        for (k, _), pct in zip(top_items, raw_pcts):
            info = FACTOR_THEMES[k]
            ranked_articles = sorted(
                theme_articles[k],
                key=lambda item: (item[0], item[1]),
                reverse=True,
            )
            possibilities.append(
                {
                    "tema": info["label"],
                    "probabilitas": pct,
                    "penjelasan": info[note_key],
                    "berita": [item[2] for item in ranked_articles[:2]],
                }
            )

        lead = possibilities[0]
        if is_flat:
            summary_text = (
                f"Berdasarkan analisis {len(articles)} berita dan pergerakan kurs, "
                f"pergerakan yang cenderung stagnan ({ret_idr_fmt}) paling berkaitan dengan tema "
                f"\"{lead['tema']}\" (bobot relatif ~{lead['probabilitas']}%). Angka ini merupakan estimasi heuristik kemiripan teks, bukan probabilitas statistik pasti."
            )
        else:
            summary_text = (
                f"Berdasarkan analisis {len(articles)} berita dan pergerakan kurs, "
                f"{arah_label.lower()} sebesar {ret_idr_fmt} paling berkaitan dengan "
                f"\"{lead['tema']}\" (bobot relatif ~{lead['probabilitas']}%). Angka ini merupakan estimasi heuristik kemiripan teks, bukan probabilitas statistik pasti."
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
        "is_flat": is_flat,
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
