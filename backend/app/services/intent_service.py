import re

from app.data.stock_universe import SECTOR_ALIASES, STOCK_UNIVERSE, NAME_TO_SYMBOL
from app.services.screening_filters import normalize_filters

TIMEFRAME_PATTERNS = [
    ("1M", re.compile(r"\b(1m|1 month|one month|monthly)\b", re.I)),
    ("3M", re.compile(r"\b(3m|3 month|three month|quarterly)\b", re.I)),
    ("6M", re.compile(r"\b(6m|6 month|six month|half year)\b", re.I)),
    ("1Y", re.compile(r"\b(1y|1 year|one year|52w|52-week|52 week|yearly)\b", re.I)),
]

# Build a set of known symbols for fast lookup
_KNOWN_SYMBOLS = {stock["symbol"].upper() for stock in STOCK_UNIVERSE}


def parse_sector(message: str) -> str | None:
    lowered = message.lower()
    for alias, sector in SECTOR_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", lowered):
            return sector
    return None


def parse_timeframes(message: str) -> list[str]:
    found = [timeframe for timeframe, pattern in TIMEFRAME_PATTERNS if pattern.search(message)]
    return list(dict.fromkeys(found)) or ["1M", "3M", "6M", "1Y"]


DEFAULT_FILTERS = {
    "market_cap_target_cr": None,
    "market_cap_tolerance_pct": 50.0,
    "min_market_cap_cr": 7000.0,
    "max_market_cap_cr": None,
    "min_promoter_holding": 70.0,
    "min_fii_holding": None,
    "min_dii_holding": None,
    "max_promoter_pledge": 20,
}


def parse_filters(message: str) -> dict:
    market_cap = re.search(r"(?:mkt|market)\s*cap\s*(?:>=|above|over|more than)?\s*(\d+(?:,\d+)?)", message, re.I)
    promoter = re.search(r"promoter\s*(?:holding)?\s*(?:>=|above|over|more than)?\s*(\d+(?:\.\d+)?)", message, re.I)
    fii = re.search(r"\bfii\s*(?:holding)?\s*(?:>=|above|over|more than)?\s*(\d+(?:\.\d+)?)", message, re.I)
    dii = re.search(r"\bdii\s*(?:holding)?\s*(?:>=|above|over|more than)?\s*(\d+(?:\.\d+)?)", message, re.I)
    return {
        "min_market_cap_cr": float(market_cap.group(1).replace(",", "")) if market_cap else DEFAULT_FILTERS["min_market_cap_cr"],
        "min_promoter_holding": float(promoter.group(1)) if promoter else DEFAULT_FILTERS["min_promoter_holding"],
        "min_fii_holding": float(fii.group(1)) if fii else None,
        "min_dii_holding": float(dii.group(1)) if dii else None,
        "max_promoter_pledge": DEFAULT_FILTERS["max_promoter_pledge"],
    }


def resolve_sector_label(label: str | None) -> str | None:
    if not label or not isinstance(label, str):
        return None
    lowered = label.strip().lower()
    if lowered in {"indian market", "all sectors", "all", "market"}:
        return None
    for alias, sector in SECTOR_ALIASES.items():
        if alias == lowered or alias in lowered or lowered in alias:
            return sector
    for stock in STOCK_UNIVERSE:
        if stock["sector"].lower() == lowered:
            return stock["sector"]
    return parse_sector(label)


def apply_api_filters(parsed_filters: dict, api_filters: dict | None) -> dict:
    """Merge structured filters sent from the frontend sidebar."""
    if not api_filters or not isinstance(api_filters, dict):
        return parsed_filters

    merged = {**parsed_filters}

    market_cap_rule = api_filters.get("marketCap")
    if isinstance(market_cap_rule, dict):
        if not market_cap_rule.get("enabled", True):
            merged["min_market_cap_cr"] = None
            merged["max_market_cap_cr"] = None
            merged["market_cap_target_cr"] = None
        else:
            target = market_cap_rule.get("target")
            if target is None:
                target = market_cap_rule.get("min")
            if target is not None:
                merged["market_cap_target_cr"] = float(target)
            if market_cap_rule.get("tolerancePct") is not None:
                merged["market_cap_tolerance_pct"] = float(market_cap_rule["tolerancePct"])
            if market_cap_rule.get("max") is not None:
                merged["max_market_cap_cr"] = float(market_cap_rule["max"])

    for api_key, filter_key in {
        "promoter": "min_promoter_holding",
        "fii": "min_fii_holding",
        "dii": "min_dii_holding",
    }.items():
        rule = api_filters.get(api_key)
        if not isinstance(rule, dict):
            continue
        if not rule.get("enabled", True):
            merged[filter_key] = None
            continue
        value = rule.get("min")
        if value is not None:
            merged[filter_key] = float(value)

    return merged


def build_intent(message: str, api_payload: dict | None = None) -> dict:
    api_payload = api_payload or {}
    intent = parse_intent(message)

    sector_label = api_payload.get("sector")
    if sector_label:
        resolved = resolve_sector_label(sector_label)
        if resolved:
            intent["sector"] = resolved

    timeframes = api_payload.get("timeframes")
    if isinstance(timeframes, list) and timeframes:
        intent["timeframes"] = [tf for tf in timeframes if tf in {"1M", "3M", "6M", "1Y"}] or intent["timeframes"]

    intent["filters"] = apply_api_filters(intent["filters"], api_payload.get("filters"))
    intent["filters"] = normalize_filters(intent["filters"], intent.get("raw", message))
    intent["wants_penny"] = bool(
        re.search(r"\b(penny|penny stock|small\s*cap|smallcap|micro\s*cap)\b", message, re.I)
    )
    return intent


def parse_requested_stocks(message: str) -> list[str]:
    """
    Extract explicitly mentioned stock names/symbols from the user message.
    Matches against STOCK_UNIVERSE symbols, name aliases, and fallback capitalized words.

    Examples:
        "tell me about TCS" → ["TCS"]
        "analyze INFY and HDFCBANK" → ["INFY", "HDFCBANK"]
        "check Reliance" → ["RELIANCE"]
        "CUPID stock analysis" → ["CUPID"]
    """
    found: list[str] = []

    # 1. Clean message and split into words
    # Replace punctuation with spaces
    cleaned_message = re.sub(r"[^\w\s&]", " ", message)
    words = cleaned_message.split()

    # 2. Check each word (case-insensitively) against known symbols and name aliases
    for word in words:
        upper_word = word.upper()
        lower_word = word.lower()

        # Is it an exact symbol?
        if upper_word in _KNOWN_SYMBOLS and upper_word not in found:
            found.append(upper_word)
            continue

        # Is it a known alias?
        if lower_word in NAME_TO_SYMBOL and NAME_TO_SYMBOL[lower_word] not in found:
            found.append(NAME_TO_SYMBOL[lower_word])
            continue

    # 3. Check for any title-case or uppercase words that are not common stop words,
    # and treat them as potential custom stock symbols (e.g. "Cupid", "CUPID", "Suzlon")
    skip_words = {
        "THE", "AND", "FOR", "ARE", "NOT", "BUT", "ALL", "CAN", "HAS", "HER",
        "WAS", "ONE", "OUR", "OUT", "DAY", "GET", "HIS", "HOW", "ITS", "LET",
        "MAY", "NEW", "NOW", "OLD", "SEE", "WAY", "WHO", "BOY", "DID", "OWN",
        "SAY", "SHE", "TOO", "USE", "MKT", "CAP", "NSE", "BSE", "NEAR",
        "HIGH", "LOW", "BUY", "SELL", "HOLD", "STOCK", "STOCKS", "SECTOR",
        "SCAN", "SHOW", "FIND", "GIVE", "TELL", "CHECK", "ANALYZE", "ANALYSIS",
        "BREAKOUT", "MARKET", "MONTH", "YEAR", "WEEKLY", "DAILY", "ABOUT",
        "NIFTY", "SENSEX", "INDEX", "MORE", "DETAIL", "DEEP", "STOCKS",
        "GENERATE", "SUMMARY", "CONTEXT", "DETAILS", "WEBSITE", "SCRAPE",
        "WHOLE", "PAGE", "ACCURATE", "HALLUCINATE", "DATA", "UPDATE", "PROJECT",
        "RUN", "AGENT", "MAKE", "GOOD", "AFTER", "GETTING", "FROM", "YAHOO",
    }
    
    for word in words:
        if len(word) >= 2 and word[0].isalpha() and (word[0].isupper() or word.isupper()):
            upper_word = word.upper()
            if upper_word not in found and upper_word not in skip_words:
                found.append(upper_word)

    return found


def parse_intent(message: str) -> dict:
    requested_stocks = parse_requested_stocks(message)
    return {
        "raw": message,
        "sector": parse_sector(message),
        "timeframes": parse_timeframes(message),
        "filters": parse_filters(message),
        "wants_deep_dive": bool(re.search(r"\b(deep|detail|hidden gems|more stocks|only)\b", message, re.I)),
        "requested_stocks": requested_stocks,
    }


# Backwards-compatible alias
parse_intent_from_request = build_intent
