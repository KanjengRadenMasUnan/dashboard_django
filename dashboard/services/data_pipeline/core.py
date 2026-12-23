import numpy as np


REQUIRED_COLUMNS = ["tanggal", "kategori", "komoditas", "kurs_usd_idr", "harga_usd"]


COMMODITY_META = {
    "Minyak Mentah WTI": {
        "ticker": "CL=F",
        "exchange": "NYMEX",
        "image": "img/komoditas-minyak.svg",
        "badge_bg": "bg-[#F5E9DF]",
        "badge_text": "text-[#7A4B2A]",
        "accent": "#A66A44",
    },
    "Emas": {
        "ticker": "GC=F",
        "exchange": "COMEX",
        "image": "img/komoditas-emas.svg",
        "badge_bg": "bg-[#F4ECD8]",
        "badge_text": "text-[#6E501F]",
        "accent": "#C2955A",
    },
    "Tembaga": {
        "ticker": "HG=F",
        "exchange": "COMEX",
        "image": "img/komoditas-tembaga.svg",
        "badge_bg": "bg-[#E3ECE8]",
        "badge_text": "text-[#234238]",
        "accent": "#234238",
    },
    "Minyak Nabati (Soybean Oil)": {
        "ticker": "ZL=F",
        "exchange": "CBOT",
        "image": "img/komoditas-nabati.svg",
        "badge_bg": "bg-[#E6EFEA]",
        "badge_text": "text-[#2D5A47]",
        "accent": "#567A6C",
    },
}


def get_commodity_meta(nama: str) -> dict:
    return COMMODITY_META.get(
        nama,
        {
            "ticker": "IDX",
            "exchange": "GLOBAL",
            "image": "",
            "badge_bg": "bg-[#E3ECE8]",
            "badge_text": "text-[#234238]",
            "accent": "#234238",
        },
    )


def fmt_id(value: float, decimals: int = 2) -> str:
    val = float(value)
    if not np.isfinite(val) or round(val, decimals) == 0:
        val = 0.0
    formatted = f"{val:,.{decimals}f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_id_signed(value: float, decimals: int = 2) -> str:
    val = float(value)
    if not np.isfinite(val) or round(val, decimals) == 0:
        return fmt_id(0.0, decimals)
    sign = "+" if val > 0 else "-"
    return f"{sign}{fmt_id(abs(val), decimals)}"
