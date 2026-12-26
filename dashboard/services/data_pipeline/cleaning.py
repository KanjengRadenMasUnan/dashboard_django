import numpy as np
import pandas as pd
from .core import REQUIRED_COLUMNS, normalize_kategori
def clean_raw_dataframe(df_raw: pd.DataFrame) -> pd.DataFrame:
    if df_raw is None or df_raw.empty:
        return pd.DataFrame(columns=REQUIRED_COLUMNS)
    df = df_raw.copy()
    df.columns = [
        str(c).replace("\ufeff", "").strip().lower().replace(" ", "_")
        for c in df.columns
    ]
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Kolom wajib tidak ditemukan pada CSV: {', '.join(missing_cols)}")
    df = df[REQUIRED_COLUMNS].copy()
    parsed_tanggal = pd.to_datetime(df["tanggal"], errors="coerce")
    if pd.api.types.is_datetime64tz_dtype(parsed_tanggal):
        df["tanggal"] = (
            parsed_tanggal.dt.tz_convert("Asia/Jakarta")
            .dt.tz_localize(None)
            .dt.normalize()
        )
    elif pd.api.types.is_datetime64_any_dtype(parsed_tanggal):
        df["tanggal"] = parsed_tanggal.dt.normalize()
    else:
        parsed_utc = parsed_tanggal.dt.tz_localize("UTC")
        df["tanggal"] = (
            parsed_utc.dt.tz_convert("Asia/Jakarta")
            .dt.tz_localize(None)
            .dt.normalize()
        )
    df["kurs_usd_idr"] = pd.to_numeric(df["kurs_usd_idr"], errors="coerce")
    df["harga_usd"] = pd.to_numeric(df["harga_usd"], errors="coerce")
    df = df.dropna(subset=REQUIRED_COLUMNS).copy()
    df["kategori"] = df["kategori"].astype(str).str.strip()
    df["komoditas"] = df["komoditas"].astype(str).str.strip()
    df["kategori"] = [
        normalize_kategori(k, c) for k, c in zip(df["kategori"], df["komoditas"])
    ]
    df = df[
        np.isfinite(df["kurs_usd_idr"])
        & np.isfinite(df["harga_usd"])
        & (df["kurs_usd_idr"] > 0)
        & (df["harga_usd"] > 0)
    ]
    df = df[(df["kategori"] != "") & (df["komoditas"] != "")]
    df = df.sort_values(["komoditas", "tanggal"]).drop_duplicates(
        subset=["tanggal", "komoditas"], keep="last"
    )
    return df.reset_index(drop=True)
def reanchor_norm_index(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame() if df is None else df.copy()
    out = df.sort_values(["komoditas", "tanggal"]).reset_index(drop=True).copy()
    first_harga = out.groupby("komoditas")["harga_idr"].transform("first")
    first_usd = out.groupby("komoditas")["harga_usd"].transform("first")
    out["norm_index"] = np.where(
        first_harga > 0, (out["harga_idr"] / first_harga) * 100.0, 100.0
    )
    out["norm_index_usd"] = np.where(
        first_usd > 0, (out["harga_usd"] / first_usd) * 100.0, 100.0
    )
    out["tahun"] = out["tanggal"].dt.year.astype(int)
    out["bulan"] = out["tanggal"].dt.month.astype(int)
    return out
def enrich_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.drop(columns=["daily_return_kurs_pct"], errors="ignore").copy()
    out["tanggal"] = pd.to_datetime(out["tanggal"]).dt.normalize()
    out["kurs_usd_idr"] = pd.to_numeric(out["kurs_usd_idr"], errors="coerce")
    out["harga_usd"] = pd.to_numeric(out["harga_usd"], errors="coerce")
    if "kategori" in out.columns and "komoditas" in out.columns:
        out["kategori"] = [
            normalize_kategori(k, c) for k, c in zip(out["kategori"], out["komoditas"])
        ]
    out = out.sort_values(["komoditas", "tanggal"]).reset_index(drop=True)
    out["harga_idr"] = out["harga_usd"] * out["kurs_usd_idr"]
    out["tahun"] = out["tanggal"].dt.year.astype(int)
    out["bulan"] = out["tanggal"].dt.month.astype(int)
    kurs_daily = (
        out[["tanggal", "kurs_usd_idr"]]
        .dropna(subset=["kurs_usd_idr"])
        .groupby("tanggal", as_index=False)["kurs_usd_idr"]
        .mean()
        .sort_values("tanggal")
    )
    kurs_daily["daily_return_kurs_pct"] = kurs_daily["kurs_usd_idr"].pct_change() * 100.0
    out = out.merge(
        kurs_daily[["tanggal", "daily_return_kurs_pct"]],
        on="tanggal",
        how="left",
    )
    out = out.sort_values(["komoditas", "tanggal"]).reset_index(drop=True)
    out["daily_return_usd_pct"] = (
        out.groupby("komoditas")["harga_usd"].pct_change() * 100.0
    )
    out["daily_return_komoditas_pct"] = (
        out.groupby("komoditas")["harga_idr"].pct_change() * 100.0
    )
    return reanchor_norm_index(out)