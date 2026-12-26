import numpy as np
REQUIRED_COLUMNS = ["tanggal", "kategori", "komoditas", "kurs_usd_idr", "harga_usd"]
COMMODITY_META = {
    "Minyak Mentah WTI": {
        "ticker": "CL=F",
        "exchange": "NYMEX",
        "image": "img/komoditas-minyak.svg",
        "badge_bg": "bg-[#FFEDD5]",
        "badge_text": "text-[#9A3412]",
        "accent": "#D55E00",
    },
    "Emas": {
        "ticker": "GC=F",
        "exchange": "COMEX",
        "image": "img/komoditas-emas.svg",
        "badge_bg": "bg-[#FEF3C7]",
        "badge_text": "text-[#92400E]",
        "accent": "#E69F00",
    },
    "Tembaga": {
        "ticker": "HG=F",
        "exchange": "COMEX",
        "image": "img/komoditas-tembaga.svg",
        "badge_bg": "bg-[#E0F2FE]",
        "badge_text": "text-[#0369A1]",
        "accent": "#0072B2",
    },
    "Minyak Nabati (Soybean Oil)": {
        "ticker": "ZL=F",
        "exchange": "CBOT",
        "image": "img/komoditas-nabati.svg",
        "badge_bg": "bg-[#CCFBF1]",
        "badge_text": "text-[#0F766E]",
        "accent": "#009E73",
    },
}
LEGACY_KATEGORI = {
    ("Logam", "Emas"): "Logam Mulia",
    ("Logam", "Tembaga"): "Logam Industri",
}
def normalize_kategori(kategori: str, komoditas: str) -> str:
    return LEGACY_KATEGORI.get((str(kategori).strip(), str(komoditas).strip()), kategori)
def get_commodity_meta(nama: str) -> dict:
    return COMMODITY_META.get(
        nama,
        {
            "ticker": "IDX",
            "exchange": "GLOBAL",
            "image": "",
            "badge_bg": "bg-[#E0F2FE]",
            "badge_text": "text-[#0369A1]",
            "accent": "#0072B2",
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