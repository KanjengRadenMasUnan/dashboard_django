import numpy as np
from dashboard.services.data_pipeline import fmt_id_signed
from datetime import datetime, timedelta
from django.utils import timezone as dj_timezone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .config import FACTOR_THEMES
from .sync import _fetch_balanced_news
from .text import _allocate_percentages, _normalize_topic_text, _polarity_score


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
