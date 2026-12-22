COMMODITY_BULLISH_GROUPS = {
    "surge": ("surge", "surges", "surging", "surged"),
    "soar": ("soar", "soars", "soaring", "soared"),
    "rally": ("rally", "rallies", "rallying", "rallied"),
    "jump": ("jump", "jumps", "jumping", "jumped"),
    "gain": ("gain", "gains", "gaining", "gained"),
    "rise": ("rise", "rises", "rising", "rose", "risen"),
    "climb": ("climb", "climbs", "climbing", "climbed"),
    "higher": ("higher", "record high", "all time high"),
    "output_cut": (
        "output cut", "production cut", "supply cut", "opec cut",
        "cuts output", "cut output", "cuts production", "cut production",
    ),
    "shortage": ("shortage", "shortages", "deficit", "tight supply", "tightening", "squeeze"),
    "conflict": (
        "conflict", "war", "attack", "attacks", "sanction", "sanctions",
        "embargo", "blockade", "strike", "strikes", "outage", "outages",
        "disruption", "disruptions",
    ),
    "stimulus": (
        "stimulus", "strong demand", "demand recovery",
        "rebound", "rebounds", "rebounding", "boost", "boosts", "boosted",
    ),
    "dovish": ("rate cut", "rate cuts", "dovish", "weak dollar", "weaker dollar", "soft dollar"),
    "drought": ("drought", "droughts", "flood", "floods", "freeze", "crop loss"),
    "bullish": ("bullish", "safe haven", "drawdown", "inventory draw"),
}


COMMODITY_BEARISH_GROUPS = {
    "fall": ("fall", "falls", "falling", "fell", "fallen"),
    "drop": ("drop", "drops", "dropping", "dropped"),
    "plunge": ("plunge", "plunges", "plunging", "plunged"),
    "slump": ("slump", "slumps", "slumping", "slumped"),
    "decline": ("decline", "declines", "declining", "declined"),
    "sink": ("sink", "sinks", "sinking", "sank"),
    "lower": ("lower", "record low", "multi year low"),
    "glut": (
        "glut", "oversupply", "surplus", "excess supply",
        "inventory build", "stockpile build", "crude build",
    ),
    "slowdown": (
        "recession", "slowdown", "weak demand",
        "demand cut", "forecast cut", "contraction", "sluggish",
    ),
    "hawkish": ("rate hike", "rate hikes", "hawkish", "strong dollar", "stronger dollar", "firm dollar"),
    "peace": ("ceasefire", "truce", "peace deal", "peace talks", "de escalation"),
    "selloff": (
        "selloff", "sell off", "retreat", "retreats", "retreating",
        "ease", "eases", "easing", "eased",
        "under pressure", "downward pressure", "pressured",
    ),
    "bearish": (
        "bearish", "bumper crop", "record harvest",
        "output hike", "output increase", "production increase", "supply boost",
    ),
}


FX_IDR_UP_GROUPS = {
    "strong_dollar": (
        "strong dollar", "stronger dollar", "firm dollar",
        "dollar rises", "dollar gains", "dollar rallies", "dollar climbs",
        "dollar surge", "dollar surges", "dxy rises", "dxy gains",
    ),
    "idr_weak": (
        "rupiah weakens", "rupiah falls", "rupiah drops", "rupiah slips", "rupiah slides",
        "idr weakens", "idr falls", "rupiah depreciation", "currency depreciation",
    ),
    "hawkish": (
        "rate hike", "rate hikes", "hawkish", "higher yields",
        "treasury yields rise", "capital outflow", "capital outflows", "risk off",
    ),
    "surge": ("surge", "surges", "surging", "surged", "rally", "rallies", "jump", "jumps", "higher"),
}


FX_IDR_DOWN_GROUPS = {
    "weak_dollar": (
        "weak dollar", "weaker dollar", "soft dollar",
        "dollar falls", "dollar drops", "dollar weakens", "dollar slips",
        "dollar slides", "dollar retreat", "dxy falls", "dxy drops",
    ),
    "idr_strong": (
        "rupiah strengthens", "rupiah rises", "rupiah gains", "rupiah rallies",
        "idr strengthens", "idr rises", "rupiah appreciation", "currency appreciation",
    ),
    "dovish": (
        "rate cut", "rate cuts", "dovish", "lower yields",
        "capital inflow", "capital inflows", "risk on",
    ),
    "fall": (
        "fall", "falls", "falling", "fell", "drop", "drops",
        "decline", "declines", "lower", "retreat", "retreats",
        "ease", "eases", "easing",
    ),
}
