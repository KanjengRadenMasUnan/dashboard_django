import pandas as pd
import yfinance as yf

TICKERS = {
    "IDR=X": ("Kurs USD/IDR", "Mata Uang"),
    "CL=F": ("Minyak Mentah WTI", "Energi"),
    "GC=F": ("Emas", "Logam"),
    "HG=F": ("Tembaga", "Logam"),
    "ZL=F": ("Minyak Nabati (Soybean Oil)", "Pertanian"),
}


def main():
    print("Mengunduh data historis 5 tahun terakhir dari Yahoo Finance...")
    raw_series = {}

    for symbol, (nama, _) in TICKERS.items():
        df_temp = yf.Ticker(symbol).history(period="5y")
        if df_temp.empty:
            raise RuntimeError(f"Gagal mengunduh data untuk ticker {symbol}")
        df_temp.index = df_temp.index.tz_localize(None).normalize()
        raw_series[symbol] = df_temp["Close"]

    df_wide = pd.DataFrame(raw_series)
    df_wide = df_wide.ffill().dropna()

    records = []
    for symbol, (nama, kategori) in TICKERS.items():
        if symbol == "IDR=X":
            continue
        for tanggal, row in df_wide.iterrows():
            kurs = float(row["IDR=X"])
            harga_usd = float(row[symbol])
            records.append(
                {
                    "Tanggal": tanggal.strftime("%Y-%m-%d"),
                    "Tahun": int(tanggal.year),
                    "Bulan": int(tanggal.month),
                    "Kategori": kategori,
                    "Komoditas": nama,
                    "Kurs_USD_IDR": round(kurs, 2),
                    "Harga_USD": round(harga_usd, 4),
                    "Harga_IDR": round(harga_usd * kurs, 2),
                }
            )

    df_final = pd.DataFrame(records)
    output_file = "dataset_kurs_komoditas.csv"
    df_final.to_csv(output_file, index=False)
    print(f"Selesai! {len(df_final)} baris disimpan ke {output_file}.")


if __name__ == "__main__":
    main()
