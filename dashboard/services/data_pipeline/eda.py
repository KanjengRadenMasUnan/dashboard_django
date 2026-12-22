import pandas as pd
from .core import fmt_id, fmt_id_signed


def compute_eda(df: pd.DataFrame) -> dict:
    if df is None or df.empty:
        return {"desc_rows": [], "outlier_summary": [], "extreme_events": [], "corr_matrix": {}}

    target_cols = {
        "kurs_usd_idr": "Kurs USD/IDR (Rp)",
        "harga_usd": "Harga Komoditas (USD)",
        "harga_idr": "Harga Konversi (IDR)",
        "daily_return_kurs_pct": "Daily Return Kurs (%)",
        "daily_return_komoditas_pct": "Daily Return Komoditas (%)",
    }
    desc = df[list(target_cols.keys())].describe().T
    desc_rows = []
    for col, label in target_cols.items():
        row = desc.loc[col]
        desc_rows.append(
            {
                "variable": label,
                "count": fmt_id(row["count"], 0),
                "mean": fmt_id(0.0 if pd.isna(row["mean"]) else row["mean"], 2),
                "std": fmt_id(0.0 if pd.isna(row["std"]) else row["std"], 2),
                "min": fmt_id(0.0 if pd.isna(row["min"]) else row["min"], 2),
                "q25": fmt_id(0.0 if pd.isna(row["25%"]) else row["25%"], 2),
                "median": fmt_id(0.0 if pd.isna(row["50%"]) else row["50%"], 2),
                "q75": fmt_id(0.0 if pd.isna(row["75%"]) else row["75%"], 2),
                "max": fmt_id(0.0 if pd.isna(row["max"]) else row["max"], 2),
            }
        )

    outlier_summary = []
    outlier_frames = []
    for kom, grp in df.groupby("komoditas"):
        valid_grp = grp.dropna(subset=["daily_return_komoditas_pct"])
        if valid_grp.empty:
            continue
        s = valid_grp["daily_return_komoditas_pct"]
        q1 = float(s.quantile(0.25))
        q3 = float(s.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        mask = (s < lower) | (s > upper)
        outlier_frames.append(valid_grp[mask])
        outlier_summary.append(
            {
                "komoditas": kom,
                "q1": fmt_id_signed(q1, 2),
                "q3": fmt_id_signed(q3, 2),
                "iqr": fmt_id(iqr, 2),
                "lower_bound": fmt_id_signed(lower, 2),
                "upper_bound": fmt_id_signed(upper, 2),
                "outlier_count": fmt_id(mask.sum(), 0),
            }
        )

    df_outliers = pd.concat(outlier_frames, ignore_index=True) if outlier_frames else pd.DataFrame()
    extreme_events = []
    if not df_outliers.empty:
        df_outliers["abs_ret"] = df_outliers["daily_return_komoditas_pct"].abs()
        top_out = df_outliers.sort_values("abs_ret", ascending=False).head(15)
        for _, r in top_out.iterrows():
            ret_val = float(r["daily_return_komoditas_pct"])
            extreme_events.append(
                {
                    "tanggal": r["tanggal"].strftime("%d %b %Y"),
                    "komoditas": r["komoditas"],
                    "kategori": r["kategori"],
                    "kurs": fmt_id(r["kurs_usd_idr"], 2),
                    "harga_usd": fmt_id(r["harga_usd"], 2),
                    "daily_return": round(ret_val, 2),
                    "daily_return_fmt": fmt_id_signed(ret_val, 2),
                }
            )

    corr_cols = list(target_cols.keys())
    corr_labels = list(target_cols.values())
    corr_df = df[corr_cols].corr().round(3)
    corr_z = [
        [None if pd.isna(val) else float(val) for val in row]
        for row in corr_df.values.tolist()
    ]
    corr_matrix = {
        "labels": corr_labels,
        "z": corr_z,
    }

    return {
        "desc_rows": desc_rows,
        "outlier_summary": outlier_summary,
        "extreme_events": extreme_events,
        "corr_matrix": corr_matrix,
    }
