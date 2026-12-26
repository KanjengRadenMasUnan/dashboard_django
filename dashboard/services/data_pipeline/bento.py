import numpy as np
import pandas as pd
from .core import fmt_id, fmt_id_signed, get_commodity_meta
def _allocate_int_percentages(values: list[float], target_sum: int = 100) -> list[int]:
    total = float(sum(values))
    if not values or total <= 0:
        return [0 for _ in values]
    exact = [(float(v) / total) * target_sum for v in values]
    floors = [int(np.floor(x)) for x in exact]
    remainder = target_sum - sum(floors)
    order = sorted(
        range(len(values)),
        key=lambda i: (exact[i] - floors[i], exact[i]),
        reverse=True,
    )
    for idx in order[:remainder]:
        floors[idx] += 1
    return floors
<<<<<<< HEAD
=======


def _build_sparkline_svg(values: list[float], width: int = 84, height: int = 28) -> tuple[str, str]:
    clean = [float(v) for v in values if v is not None and np.isfinite(float(v))]
    if len(clean) < 2:
        mid = round(height / 2, 1)
        return f"M0,{mid} L{width},{mid}", f"M0,{mid} L{width},{mid} L{width},{height} L0,{height} Z"
    if len(clean) > 28:
        idx = np.unique(np.round(np.linspace(0, len(clean) - 1, num=28)).astype(int))
        clean = [clean[int(i)] for i in idx]
    vmin = min(clean)
    vmax = max(clean)
    pad_y = 3.0
    usable_h = height - (pad_y * 2)
    step_x = width / (len(clean) - 1)
    pts = []
    for i, val in enumerate(clean):
        x = round(i * step_x, 1)
        if vmax == vmin:
            y = round(height / 2, 1)
        else:
            norm = (val - vmin) / (vmax - vmin)
            y = round(pad_y + (1.0 - norm) * usable_h, 1)
        pts.append((x, y))
    line_d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    area_d = f"{line_d} L{pts[-1][0]},{height} L{pts[0][0]},{height} Z"
    return line_d, area_d


>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
def compute_bento_summary(df_all: pd.DataFrame, df_active: pd.DataFrame) -> dict:
    source_cards_df = df_all if (df_all is not None and not df_all.empty) else df_active
    if source_cards_df is None or source_cards_df.empty:
        return {
            "commodity_cards": [],
            "sector_breakdown": [],
            "allocation_ticks": [],
            "window_total_rows_fmt": "0",
        }
    preferred_order = [
        "Minyak Mentah WTI",
        "Emas",
        "Tembaga",
        "Minyak Nabati (Soybean Oil)",
    ]
    grouped = {kom: grp.sort_values("tanggal") for kom, grp in source_cards_df.groupby("komoditas")}
    ordered_names = [k for k in preferred_order if k in grouped] + [
        k for k in sorted(grouped.keys()) if k not in preferred_order
    ]
    commodity_cards = []
    for kom in ordered_names:
        grp = grouped[kom]
        last_row = grp.iloc[-1]
        first_row = grp.iloc[0]
        meta = get_commodity_meta(kom)
        period_ret = (
            ((float(last_row["harga_idr"]) - float(first_row["harga_idr"])) / float(first_row["harga_idr"])) * 100.0
            if float(first_row["harga_idr"]) > 0
            else 0.0
        )
        spark_line, spark_area = _build_sparkline_svg(grp["harga_idr"].tolist())
        if round(period_ret, 2) > 0:
            spark_color = "#0F9D6B"
            spark_fill = "rgba(15, 157, 107, 0.14)"
        elif round(period_ret, 2) < 0:
            spark_color = "#D63B4D"
            spark_fill = "rgba(214, 59, 77, 0.12)"
        else:
            spark_color = "#64748B"
            spark_fill = "rgba(100, 116, 139, 0.10)"
        commodity_cards.append(
            {
                "nama": kom,
                "short_name": meta.get("short_name", kom),
                "symbol": meta.get("symbol", meta["ticker"][:2]),
                "ticker": meta["ticker"],
                "exchange": meta["exchange"],
                "image": meta["image"],
                "kategori": last_row["kategori"],
                "harga_idr": fmt_id(last_row["harga_idr"], 0),
                "harga_usd": fmt_id(last_row["harga_usd"], 2),
                "return_pct": round(period_ret, 2),
                "return_pct_fmt": fmt_id_signed(period_ret, 2),
                "badge_bg": meta["badge_bg"],
                "badge_text": meta["badge_text"],
                "accent": meta["accent"],
                "spark_line": spark_line,
                "spark_area": spark_area,
                "spark_color": spark_color,
                "spark_fill": spark_fill,
            }
        )
    sector_palette = [
        {"dot_class": "bg-[#0F9D6B]", "bar_color": "#0F9D6B"},
        {"dot_class": "bg-[#2563EB]", "bar_color": "#2563EB"},
        {"dot_class": "bg-[#D97706]", "bar_color": "#D97706"},
        {"dot_class": "bg-[#14191F]", "bar_color": "#14191F"},
    ]
    sector_counts = source_cards_df.groupby("kategori")["harga_idr"].agg(["count", "mean"])
    counts_list = [int(v) for v in sector_counts["count"].tolist()]
    total_obs = sum(counts_list) or 1
    total_ticks = 30
    pct_ints = _allocate_int_percentages(counts_list, target_sum=100)
    tick_counts = _allocate_int_percentages(counts_list, target_sum=total_ticks)
    sector_breakdown = []
    allocation_ticks = []
    for idx, (kat, row) in enumerate(sector_counts.iterrows()):
        style = sector_palette[idx % len(sector_palette)]
        cnt = int(row["count"])
        pct_num = round((cnt / total_obs) * 100, 1)
        allocation_ticks.extend([style["bar_color"]] * tick_counts[idx])
        sector_breakdown.append(
            {
                "kategori": kat,
                "count": fmt_id(cnt, 0),
                "count_num": cnt,
                "avg_idr": fmt_id(float(row["mean"]), 0),
                "pct": fmt_id(pct_ints[idx], 0),
                "pct_num": pct_num,
                "dot_class": style["dot_class"],
                "bar_color": style["bar_color"],
            }
        )
    return {
        "commodity_cards": commodity_cards,
        "sector_breakdown": sector_breakdown,
        "allocation_ticks": allocation_ticks,
        "window_total_rows_fmt": fmt_id(total_obs, 0),
    }