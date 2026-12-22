from datetime import datetime, timedelta
import pandas as pd
import yfinance as yf
from dashboard.services.market_common import (
    COMMODITIES,
    DEFAULT_CSV_PATH,
    fetch_latest_kurs_fallback,
)

OUTPUT_CSV = DEFAULT_CSV_PATH

START_DATE = "2021-01-01"
END_DATE = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")


def _extract_close_series(df: pd.DataFrame, ticker: str) -> pd.Series:
    if df is None or df.empty:
        return pd.Series(dtype=float)

    if isinstance(df.columns, pd.MultiIndex):
        if ("Close", ticker) in df.columns:
            s = df[("Close", ticker)]
        elif "Close" in df.columns.get_level_values(0):
            s = df["Close"].iloc[:, 0]
        else:
            return pd.Series(dtype=float)
    else:
        if "Close" not in df.columns:
            return pd.Series(dtype=float)
        s = df["Close"]

    if isinstance(s, pd.DataFrame):
        s = s.iloc[:, 0]

    s = pd.to_numeric(s, errors="coerce")
    s = s.replace([float("inf"), float("-inf")], float("nan")).dropna()
    if s.empty:
        return pd.Series(dtype=float)

    idx = pd.to_datetime(s.index)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    s.index = idx.normalize()
    s = s.sort_index()
    return s[~s.index.duplicated(keep="last")]


def main() -> None:
    print(f"Mengunduh data kurs USD/IDR ({START_DATE} s.d. {END_DATE})...")
    raw_kurs = yf.download("IDR=X", start=START_DATE, end=END_DATE, progress=False, auto_adjust=False)
    kurs_series = _extract_close_series(raw_kurs, "IDR=X")
    kurs_series = kurs_series[kurs_series > 0]

    if kurs_series.empty:
        raise RuntimeError("Gagal mengambil data historis kurs USD/IDR dari Yahoo Finance.")

    fallback = fetch_latest_kurs_fallback(timeout=10, log_errors=True)
    if fallback is not None:
        fb_date, fb_rate = fallback
        if fb_date > kurs_series.index.max():
            kurs_series.loc[fb_date] = fb_rate
            kurs_series = kurs_series.sort_index()
            print(f"[INFO] Menambahkan kurs terkini dari Frankfurter ({fb_date.date()}): Rp {fb_rate:,.2f}")

    all_frames = []
    for item in COMMODITIES:
        ticker = item["ticker"]
        print(f"Mengunduh {item['komoditas']} ({ticker})...")
        raw_com = yf.download(ticker, start=START_DATE, end=END_DATE, progress=False, auto_adjust=False)
        com_series = _extract_close_series(raw_com, ticker)
        com_series = com_series[com_series > 0]

        if com_series.empty:
            print(f"[PERINGATAN] Data kosong untuk {ticker}, dilewati.")
            continue

        merged = (
            pd.DataFrame({"harga_usd": com_series})
            .join(pd.DataFrame({"kurs_usd_idr": kurs_series}), how="outer")
            .sort_index()
        )
        merged["kurs_usd_idr"] = merged["kurs_usd_idr"].ffill()
        merged = merged.dropna(subset=["harga_usd", "kurs_usd_idr"])

        if merged.empty:
            print(f"[PERINGATAN] Tidak ada irisan tanggal valid untuk {ticker}, dilewati.")
            continue

        merged.index.name = "Tanggal"
        merged = merged.reset_index()
        merged["Tanggal"] = pd.to_datetime(merged["Tanggal"]).dt.strftime("%Y-%m-%d")
        merged["Kategori"] = item["kategori"]
        merged["Komoditas"] = item["komoditas"]
        merged["Kurs_USD_IDR"] = merged["kurs_usd_idr"].round(2)
        merged["Harga_USD"] = merged["harga_usd"].round(4)

        all_frames.append(
            merged[["Tanggal", "Kategori", "Komoditas", "Kurs_USD_IDR", "Harga_USD"]]
        )

    if not all_frames:
        raise RuntimeError("Tidak ada data komoditas yang berhasil diunduh.")

    final_df = pd.concat(all_frames, ignore_index=True)
    final_df = final_df.sort_values(["Tanggal", "Komoditas"]).reset_index(drop=True)

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    final_df.to_csv(OUTPUT_CSV, index=False)
    print(
        f"Selesai! {len(final_df):,} baris tersimpan ke {OUTPUT_CSV} "
        f"(tanggal terakhir: {final_df['Tanggal'].max()})."
    )
    
if __name__ == "__main__":
    main()
