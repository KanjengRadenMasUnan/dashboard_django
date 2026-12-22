import re
from dashboard.services.market_common import COMMODITIES, DEFAULT_CSV_PATH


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
