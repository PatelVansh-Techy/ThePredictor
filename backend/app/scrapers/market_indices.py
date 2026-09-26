"""
Live Indian index quotes — NSE (Nifty, Bank Nifty, India VIX) + Yahoo Sensex fallback.
"""

from __future__ import annotations

import logging
import time
from typing import Any

import requests

from app.scrapers.yahoo_finance import USER_AGENT

logger = logging.getLogger(__name__)

INDEX_SYMBOLS = {
    "nifty50": "^NSEI",
    "sensex": "^BSESN",
    "bankNifty": "^NSEBANK",
    "indiaVix": "^INDIAVIX",
}

NSE_INDEX_NAMES = {
    "nifty50": "NIFTY 50",
    "bankNifty": "NIFTY BANK",
    "indiaVix": "INDIA VIX",
}

_YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
_NSE_ALL_INDICES_URL = "https://www.nseindia.com/api/allIndices"

_cache: tuple[float, dict[str, dict]] = (0.0, {})
_FETCH_INTERVAL_SEC = 2.0
_sensex_cache: tuple[float, dict] = (0.0, {})
_SENSEX_FETCH_INTERVAL_SEC = 5.0

_nse_session = requests.Session()
_nse_session.headers.update(
    {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.nseindia.com/",
    }
)
_nse_session_warmed = False


def _empty_tick() -> dict[str, Any]:
    return {"value": None, "change": None, "changePct": None}


def _from_nse_row(row: dict) -> dict[str, Any]:
    last = row.get("last")
    variation = row.get("variation")
    change_pct = row.get("percentChange")
    return {
        "value": round(float(last), 2) if last is not None else None,
        "change": round(float(variation), 2) if variation is not None else None,
        "changePct": round(float(change_pct), 2) if change_pct is not None else None,
    }


def _warm_nse_session() -> None:
    global _nse_session_warmed
    if _nse_session_warmed:
        return
    _nse_session.get("https://www.nseindia.com/", timeout=10)
    _nse_session_warmed = True


def _fetch_nse_indices() -> dict[str, dict]:
    _warm_nse_session()
    response = _nse_session.get(_NSE_ALL_INDICES_URL, timeout=12)
    response.raise_for_status()
    rows = response.json().get("data", []) or []
    by_name = {row.get("index"): row for row in rows if row.get("index")}

    pulse: dict[str, dict] = {key: _empty_tick() for key in INDEX_SYMBOLS}
    for key, index_name in NSE_INDEX_NAMES.items():
        row = by_name.get(index_name)
        if row:
            pulse[key] = _from_nse_row(row)
    return pulse


def _parse_yahoo_chart_meta(meta: dict) -> dict[str, Any]:
    price = meta.get("regularMarketPrice")
    prev = meta.get("chartPreviousClose") or meta.get("previousClose")
    change = None
    change_pct = None

    if price is not None and prev not in (None, 0):
        change = float(price) - float(prev)
        change_pct = (change / float(prev)) * 100

    return {
        "value": round(float(price), 2) if price is not None else None,
        "change": round(change, 2) if change is not None else None,
        "changePct": round(change_pct, 2) if change_pct is not None else None,
    }


def _fetch_sensex_yahoo() -> dict[str, Any]:
    global _sensex_cache
    now = time.time()
    if _sensex_cache[1] and now - _sensex_cache[0] < _SENSEX_FETCH_INTERVAL_SEC:
        return _sensex_cache[1]

    symbol = INDEX_SYMBOLS["sensex"]
    response = requests.get(
        _YAHOO_CHART_URL.format(symbol=requests.utils.quote(symbol, safe="")),
        params={"interval": "1d", "range": "1d"},
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        timeout=10,
    )
    response.raise_for_status()
    meta = response.json().get("chart", {}).get("result", [{}])[0].get("meta", {}) or {}
    tick = _parse_yahoo_chart_meta(meta)
    _sensex_cache = (now, tick)
    return tick


def _fetch_live_pulse() -> dict[str, dict]:
    pulse = _fetch_nse_indices()

    try:
        pulse["sensex"] = _fetch_sensex_yahoo()
    except Exception as error:
        logger.warning("Sensex Yahoo fetch failed: %s", error)
        if _sensex_cache[1]:
            pulse["sensex"] = _sensex_cache[1]
        elif pulse["sensex"].get("value") is None:
            pulse["sensex"] = {**_empty_tick(), "error": str(error)}

    return pulse


def fetch_market_pulse(force: bool = False) -> dict[str, dict]:
    """Return index snapshot; backend refreshes at most every ~2s (UI polls every 500ms)."""
    global _cache
    now = time.time()
    cached_at, cached_pulse = _cache

    if not force and cached_pulse and now - cached_at < _FETCH_INTERVAL_SEC:
        return cached_pulse

    try:
        pulse = _fetch_live_pulse()
        _cache = (now, pulse)
        return pulse
    except Exception as error:
        logger.warning("Market pulse fetch failed: %s", error)
        if cached_pulse:
            return cached_pulse

        return {key: {**_empty_tick(), "error": str(error)} for key in INDEX_SYMBOLS}
