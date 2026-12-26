import numpy as np
REQUIRED_COLUMNS = ["tanggal", "kategori", "komoditas", "kurs_usd_idr", "harga_usd"]
COMMODITY_META = {
    "Minyak Mentah WTI": {
        "ticker": "CL=F",
        "symbol": "CL",
        "short_name": "Minyak WTI",
        "exchange": "NYMEX",
        "image": "img/komoditas-minyak.svg",
        "badge_bg": "bg-[#FFF3E6]",
        "badge_text": "text-[#B45309]",
        "accent": "#D97706",
    },
    "Emas": {
        "ticker": "GC=F",
        "symbol": "GC",
        "short_name": "Emas",
        "exchange": "COMEX",
        "image": "img/komoditas-emas.svg",
        "badge_bg": "bg-[#FEF6DC]",
        "badge_text": "text-[#92400E]",
        "accent": "#CA8A04",
    },
    "Tembaga": {
        "ticker": "HG=F",
        "symbol": "HG",
        "short_name": "Tembaga",
        "exchange": "COMEX",
        "image": "img/komoditas-tembaga.svg",
        "badge_bg": "bg-[#EAF2FF]",
        "badge_text": "text-[#1D4ED8]",
        "accent": "#2563EB",
    },
    "Minyak Nabati (Soybean Oil)": {
        "ticker": "ZL=F",
        "symbol": "ZL",
        "short_name": "Minyak Nabati",
        "exchange": "CBOT",
        "image": "img/komoditas-nabati.svg",
        "badge_bg": "bg-[#E8F7F1]",
        "badge_text": "text-[#0B7A53]",
        "accent": "#0F9D6B",
    },
}
LEGACY_KATEGORI = {
    ("Logam", "Emas"): "Logam Mulia",
    ("Logam", "Tembaga"): "Logam Industri",
}
def normalize_kategori(kategori: str, komoditas: str) -> str:
    return LEGACY_KATEGORI.get((str(kategori).strip(), str(komoditas).strip()), kategori)
def get_commodity_meta(nama: str) -> dict:
<<<<<<< HEAD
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
=======
    clean_name = (nama or "").strip()
    if clean_name in COMMODITY_META:
        return COMMODITY_META[clean_name]
    is_all = not clean_name or clean_name == "Semua"
    return {
        "ticker": "IDX",
        "symbol": "IX" if is_all else clean_name[:2].upper(),
        "short_name": "Semua Komoditas" if is_all else clean_name,
        "exchange": "GLOBAL",
        "image": "",
        "badge_bg": "bg-[#E8F7F1]",
        "badge_text": "text-[#0B7A53]",
        "accent": "#0F9D6B",
    }


>>>>>>> 7c3d3de05df0e41789c8fc1ff15666d95ce603ce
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