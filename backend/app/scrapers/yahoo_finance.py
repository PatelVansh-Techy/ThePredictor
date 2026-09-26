from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

import requests

from app.config import settings

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


def _raw(value):
    if isinstance(value, dict):
        return value.get("raw")
    return value


def _number(value):
    value = _raw(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.replace(",", ""))
        except ValueError:
            return None
    return None


def _rupee(value) -> str | None:
    number = _number(value)
    if number is None:
        return None
    return f"₹{number:,.2f}"


def _market_cap_cr(value) -> int | None:
    number = _number(value)
    if number is None:
        return None
    return round(number / 10_000_000)


def _percent(value) -> str | None:
    number = _number(value)
    if number is None:
        return None
    return f"{number:.2f}%"


def _get_json(url: str) -> dict:
    response = requests.get(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json", "Accept-Language": "en-US,en;q=0.9"},
        timeout=settings.scraper_timeout_seconds,
    )
    response.raise_for_status()
    return response.json()


def _parse_quote(payload: dict) -> dict:
    result = payload.get("quoteSummary", {}).get("result", [{}])[0]
    price = result.get("price", {})
    summary = result.get("summaryDetail", {})
    stats = result.get("defaultKeyStatistics", {})
    financial = result.get("financialData", {})
    holders = result.get("majorHoldersBreakdown", {})

    cmp_value = _number(price.get("regularMarketPrice"))
    market_cap = _number(price.get("marketCap"))
    promoter = _number(holders.get("insidersPercentHeld"))

    return {
        "cmp": cmp_value,
        "cmp_text": _rupee(cmp_value),
        "change_percent": _number(price.get("regularMarketChangePercent")),
        "change_percent_text": _percent(price.get("regularMarketChangePercent")),
        "volume": _number(price.get("regularMarketVolume")),
        "avg_volume": _number(summary.get("averageVolume")),
        "market_cap": market_cap,
        "market_cap_cr": _market_cap_cr(market_cap),
        "week_52_high": _number(summary.get("fiftyTwoWeekHigh")),
        "week_52_high_text": _rupee(summary.get("fiftyTwoWeekHigh")),
        "week_52_low": _number(summary.get("fiftyTwoWeekLow")),
        "week_52_low_text": _rupee(summary.get("fiftyTwoWeekLow")),
        "pe": _number(summary.get("trailingPE") or stats.get("trailingPE")),
        "eps": _number(stats.get("trailingEps")),
        "revenue_growth": _number(financial.get("revenueGrowth")),
        "earnings_growth": _number(financial.get("earningsGrowth")),
        "debt_to_equity": _number(financial.get("debtToEquity")),
        "promoter_holding": None if promoter is None else (promoter * 100 if promoter <= 1 else promoter),
    }


def _parse_history(payload: dict) -> list[dict]:
    result = payload.get("chart", {}).get("result", [{}])[0]
    timestamps = result.get("timestamp") or []
    quote = (result.get("indicators", {}).get("quote") or [{}])[0]
    closes = quote.get("close") or []
    volumes = quote.get("volume") or []
    points = []
    for index, stamp in enumerate(timestamps):
        close = closes[index] if index < len(closes) else None
        volume = volumes[index] if index < len(volumes) else None
        if close is not None:
            points.append({"timestamp": stamp, "close": close, "volume": volume})
    return points


def _highest_close(points: list[dict], days: int) -> float | None:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    cutoff_ts = cutoff.timestamp()
    values = [point["close"] for point in points if point["timestamp"] >= cutoff_ts and point.get("close") is not None]
    return max(values) if values else None


def _breakout_type(timeframe: str, week_52_high: float | None, level: float | None) -> str:
    if timeframe == "1Y":
        return "52W High"
    if week_52_high and level and abs(week_52_high - level) / week_52_high < 0.02:
        return "52W High"
    return "Horizontal" if timeframe in {"3M", "6M"} else "Trendline"


def _timeframe_levels(cmp_value: float | None, week_52_high: float | None, history: list[dict]) -> list[dict]:
    windows = [("1M", 31), ("3M", 93), ("6M", 186), ("1Y", 365)]
    levels = []
    for timeframe, days in windows:
        level = week_52_high if timeframe == "1Y" and week_52_high else _highest_close(history, days)
        distance = ((level - cmp_value) / cmp_value) * 100 if cmp_value and level else None
        levels.append(
            {
                "timeframe": timeframe,
                "breakout_level": level,
                "breakout_level_text": _rupee(level),
                "distance_away": distance,
                "distance_away_text": f"{max(distance, 0):.2f}%" if distance is not None else None,
                "breakout_type": _breakout_type(timeframe, week_52_high, level),
            }
        )
    return levels


def scrape_stock(stock: dict) -> dict:
    symbol = f"{stock['symbol']}.NS"
    modules = ",".join(["price", "summaryDetail", "defaultKeyStatistics", "financialData", "majorHoldersBreakdown"])
    quote_url = f"https://query1.finance.yahoo.com/v10/finance/quoteSummary/{symbol}?modules={modules}"
    chart_url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1y&interval=1d"

    quote = _parse_quote(_get_json(quote_url))
    history = _parse_history(_get_json(chart_url))

    return {
        **stock,
        "yahoo_symbol": symbol,
        "source": "yahoo-finance",
        "scraped_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        **quote,
        "timeframe_levels": _timeframe_levels(quote["cmp"], quote["week_52_high"], history),
    }
