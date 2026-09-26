"""
Thematic tags for RAG — maps natural-language queries (EV, power whales, etc.) to verified symbols.
"""

from __future__ import annotations

THEME_DEFINITIONS: dict[str, dict] = {
    "ev": {
        "label": "Electric vehicles & mobility",
        "sectors": ["Auto & Auto Ancillaries", "Energy"],
        "symbols": [
            "TATAMOTORS",
            "M&M",
            "MARUTI",
            "TVSMOTOR",
            "HEROMOTOCO",
            "EICHERMOT",
            "BAJAJ-AUTO",
            "ASHOKLEY",
            "EXIDEIND",
            "AMARAJABAT",
            "MOTHERSON",
            "BOSCHLTD",
            "BHARATFORG",
            "ADANIGREEN",
            "TATAPOWER",
        ],
        "keywords": [
            "ev",
            "electric vehicle",
            "electric mobility",
            "battery",
            "mobility",
            "ev sector",
            "ev stocks",
            "ev leader",
        ],
    },
    "power": {
        "label": "Power & utilities",
        "sectors": ["Energy"],
        "symbols": [
            "NTPC",
            "POWERGRID",
            "TATAPOWER",
            "ADANIGREEN",
            "ADANIPOWER",
            "RELIANCE",
            "ONGC",
            "COALINDIA",
            "GAIL",
            "BPCL",
            "IOC",
            "HINDPETRO",
            "NHPC",
            "SJVN",
            "TORNTPOWER",
            "CESC",
            "PETRONET",
            "MGL",
            "IGL",
        ],
        "keywords": [
            "power sector",
            "power stocks",
            "power whale",
            "electricity",
            "utility",
            "utilities",
            "generation",
            "transmission",
        ],
    },
    "defence": {
        "label": "Defence & aerospace",
        "sectors": ["Defence & Aerospace"],
        "symbols": ["HAL", "BEL", "BEML", "COCHINSHIP", "GRSE", "MAZDOCK", "BHARATFORG"],
        "keywords": ["defence", "defense", "aerospace", "drone", "ordnance"],
    },
    "pharma": {
        "label": "Pharma & healthcare",
        "sectors": ["Pharma & Healthcare"],
        "symbols": [],
        "keywords": ["pharma", "healthcare", "hospital", "drug", "api"],
    },
    "banking": {
        "label": "Banking & financial services",
        "sectors": ["Banking & Financial Services"],
        "symbols": [],
        "keywords": ["bank", "banking", "nbfc", "insurance", "lender"],
    },
    "it": {
        "label": "IT & technology",
        "sectors": ["IT & Technology"],
        "symbols": [],
        "keywords": ["it sector", "software", "tech", "saas", "digital"],
    },
}

THEME_QUERY_PATTERNS: list[tuple[str, str]] = [
    ("ev", r"\b(ev\s+sector|ev\s+stocks?|electric\s+vehicles?|electric\s+mobility|ev\s+leader)\b"),
    ("ev", r"\bev\b(?=\s+(sector|stocks?|names?|leaders?|market))"),
    ("power", r"\b(power\s+sector|power\s+stocks?|power\s+whales?|electricity|utilities?)\b"),
    ("defence", r"\b(defence|defense|aerospace)\b"),
    ("pharma", r"\b(pharma|healthcare|hospital)\b"),
    ("banking", r"\b(bank(?:ing)?|nbfc|insurance)\b"),
    ("it", r"\b(it\s+sector|software|technology)\b"),
]
