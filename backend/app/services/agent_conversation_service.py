"""
Conversational agent helpers: follow-ups, corporate-group filters, pick ranking.
"""

from __future__ import annotations

import re
from typing import Any

from app.data.corporate_groups import CORPORATE_GROUPS, detect_corporate_group

_FOLLOW_UP_RE = re.compile(
    r"\b("
    r"among\s+(this|these|the\s+list|above)|"
    r"in\s+(this|these)\s+(list|set|scan)|"
    r"from\s+(this|these|above)|"
    r"is\s+there\s+any|are\s+there\s+any|"
    r"which\s+of\s+(these|them)|"
    r"do\s+any\s+of|"
    r"among\s+them"
    r")\b",
    re.I,
)
_NEW_SCAN_RE = re.compile(
    r"\b(scan|find|give\s+me|show\s+me|suggest|recommend|breakout|near\s+breakout|stocks?\s+which|stocks?\s+that)\b",
    re.I,
)


def is_follow_up_message(message: str) -> bool:
    if _NEW_SCAN_RE.search(message) and not _FOLLOW_UP_RE.search(message):
        return False
    return bool(_FOLLOW_UP_RE.search(message))


def rank_stocks_for_operator(stocks: list[dict], *, limit: int = 2) -> list[dict]:
    def sort_key(stock: dict) -> tuple:
        levels = stock.get("matching_levels") or []
        near = [level for level in levels if level.get("near_breakout")]
        if near:
            distance = min(level.get("distance_away") or 99 for level in near)
            return (0, distance, stock.get("symbol", ""))
        return (1, 99, stock.get("symbol", ""))

    ordered = sorted(stocks, key=sort_key)
    return ordered[:limit]


def filter_stocks_by_group(stocks: list[dict], group_key: str | None) -> list[dict]:
    if not group_key:
        return stocks
    allowed = CORPORATE_GROUPS.get(group_key, set())
    return [stock for stock in stocks if stock.get("symbol") in allowed]


def build_operator_picks_market_data(
    snapshot: dict,
    message: str,
    *,
    max_picks: int = 2,
) -> dict[str, Any]:
    """Answer follow-up from last scan without re-scraping."""
    pool = list(snapshot.get("stocks", []))
    group = detect_corporate_group(message)
    filtered = filter_stocks_by_group(pool, group)
    picks = rank_stocks_for_operator(filtered, limit=max_picks)

    return {
        **snapshot,
        "stocks": picks,
        "pool_count": len(pool),
        "filtered_count": len(filtered),
        "follow_up": True,
        "follow_up_group": group,
        "intent": {**(snapshot.get("intent") or {}), "raw": message},
    }


def build_conversational_intro(card_payload: dict, market_data: dict, user_message: str) -> str:
    pool = market_data.get("pool_count") or card_payload.get("poolCount") or card_payload.get("matchedCount", 0)
    picks = len(card_payload.get("matched") or [])
    follow_up = market_data.get("follow_up")
    group = market_data.get("follow_up_group")

    if follow_up and group:
        filtered = market_data.get("filtered_count", 0)
        if picks == 0:
            return (
                f"I checked your last scan ({pool} names). **None** of them are HDFC-group listed names "
                f"(HDFC Bank, HDFC Life, HDFC AMC). The energy names in that list are separate companies."
            )
        symbols = ", ".join(card["symbol"] for card in card_payload["matched"])
        return (
            f"From your previous scan, **{filtered}** name(s) tie to the **{group.upper()}** group. "
            f"I'm highlighting **{symbols}** as operator pick(s) — details on the cards."
        )

    if picks == 0:
        return "Nothing passed your Screener filters this run. Loosen promoter or market-cap rules in the sidebar, or try another sector."

    symbols = ", ".join(card["symbol"] for card in card_payload["matched"])
    extra = ""
    if pool > picks:
        extra = f" ({pool} passed filters in total — showing top {picks} operator pick(s) only.)"
    return (
        f"I screened the universe and found **{pool}** passing names{extra} "
        f"**Operator pick(s):** {symbols}. Cards have Screener-verified fundamentals; "
        f"breakout % appears when Yahoo returns levels. Ask follow-ups like "
        f"\"any HDFC group names among these?\" — I'll reason on this scan, not dump a new list."
    )


def compact_market_snapshot(market_data: dict) -> dict:
    """Store last scan in session memory for follow-up chat."""
    stocks = []
    for stock in market_data.get("stocks", []):
        stocks.append(
            {
                "symbol": stock.get("symbol"),
                "name": stock.get("name"),
                "sector": stock.get("sector"),
                "cmp": stock.get("cmp"),
                "market_cap_cr": stock.get("market_cap_cr"),
                "promoter_holding": stock.get("promoter_holding"),
                "fii_holding": stock.get("fii_holding"),
                "dii_holding": stock.get("dii_holding"),
                "screener_url": stock.get("screener_url"),
                "matching_levels": stock.get("matching_levels", []),
                "tier": stock.get("tier"),
            }
        )
    return {
        "intent": market_data.get("intent"),
        "sector": market_data.get("intent", {}).get("sector"),
        "stocks": stocks,
        "pool_count": len(stocks),
        "generated_at": market_data.get("generated_at"),
    }
