"""
Agent context pipeline: session memory → RAG → double verification → scrape intent.
"""

from __future__ import annotations

import re
from typing import Any

from app.data.stock_themes import THEME_DEFINITIONS, THEME_QUERY_PATTERNS
from app.data.stock_universe import INDEX_MEMBERS, STOCK_UNIVERSE
from app.services.rag_service import format_rag_context, search_universe
from app.services.session_service import get_history, get_memory

_SYMBOL_BY_NAME = {stock["symbol"].upper(): stock for stock in STOCK_UNIVERSE}
_LEADER_RE = re.compile(r"\b(market\s+leaders?|sector\s+leaders?|leaders?|blue\s*chips?)\b", re.I)
_WHALE_RE = re.compile(r"\b(whales?|heavyweights?|large\s*caps?|giants?)\b", re.I)


def parse_theme(message: str) -> str | None:
    lowered = message.lower()
    for theme_id, pattern in THEME_QUERY_PATTERNS:
        if re.search(pattern, lowered):
            return theme_id
    return None


def _symbols_from_text(text: str) -> list[str]:
    found: list[str] = []
    for token in re.findall(r"\b[A-Z][A-Z0-9&-]{1,14}\b", text):
        symbol = token.upper()
        if symbol in _SYMBOL_BY_NAME and symbol not in found:
            found.append(symbol)
    return found


def _symbols_from_memory(memory: dict) -> list[str]:
    symbols: list[str] = []
    for key in ("lastSymbols", "ragSymbols", "verifiedSymbols"):
        value = memory.get(key)
        if isinstance(value, list):
            for symbol in value:
                upper = str(symbol).upper()
                if upper in _SYMBOL_BY_NAME and upper not in symbols:
                    symbols.append(upper)
    return symbols


def _symbols_from_history(history: list[dict]) -> list[str]:
    symbols: list[str] = []
    for turn in history[-6:]:
        content = turn.get("content", "")
        if not isinstance(content, str):
            continue
        for symbol in _symbols_from_text(content):
            if symbol not in symbols:
                symbols.append(symbol)
    return symbols


def _theme_allowlist(theme_id: str | None) -> set[str]:
    if not theme_id:
        return set()
    theme = THEME_DEFINITIONS.get(theme_id, {})
    allowed = set(theme.get("symbols", []))
    for sector in theme.get("sectors", []):
        for stock in STOCK_UNIVERSE:
            if stock["sector"] == sector:
                allowed.add(stock["symbol"])
    return allowed


def _passes_theme_gate(symbol: str, theme_id: str | None) -> bool:
    if not theme_id:
        return True
    allowlist = _theme_allowlist(theme_id)
    return symbol in allowlist


def _passes_sector_gate(symbol: str, sector: str | None) -> bool:
    if not sector:
        return True
    stock = _SYMBOL_BY_NAME.get(symbol)
    return bool(stock and stock.get("sector") == sector)


def _verify_pass_one(symbols: list[str], theme_id: str | None, sector: str | None) -> list[str]:
    verified: list[str] = []
    for symbol in symbols:
        if symbol not in _SYMBOL_BY_NAME:
            continue
        if not _passes_theme_gate(symbol, theme_id):
            continue
        if not _passes_sector_gate(symbol, sector):
            continue
        verified.append(symbol)
    return verified


def _verify_pass_two(symbols: list[str], rag_hits: list[dict], theme_id: str | None) -> list[str]:
    rag_symbols = {row["symbol"] for row in rag_hits}
    theme_symbols = _theme_allowlist(theme_id) if theme_id else set()

    verified: list[str] = []
    for symbol in symbols:
        if symbol in rag_symbols or symbol in theme_symbols or not theme_id:
            verified.append(symbol)
    return verified


def _apply_leader_whale_bias(symbols: list[str], message: str, theme_id: str | None) -> list[str]:
    if not symbols:
        return symbols

    tier_rank = {"Nifty 50": 0, "Nifty Next 50": 1, "Midcap 150": 2, "Smallcap 250": 3, "BSE 500": 4}
    nifty50 = set(INDEX_MEMBERS.get("Nifty 50", []))

    def sort_key(symbol: str) -> tuple:
        stock = _SYMBOL_BY_NAME[symbol]
        tier = tier_rank.get(stock.get("tier", "BSE 500"), 9)
        leader_boost = 0 if symbol in nifty50 else 1
        if _LEADER_RE.search(message):
            leader_boost -= 2 if symbol in nifty50 else 0
        if _WHALE_RE.search(message):
            cap_proxy = 0 if stock.get("tier") in {"Nifty 50", "Nifty Next 50"} else 1
            leader_boost = min(leader_boost, cap_proxy)
        theme_boost = 0 if theme_id and symbol in _theme_allowlist(theme_id) else 1
        return (leader_boost, theme_boost, tier, symbol)

    return sorted(symbols, key=sort_key)


def build_agent_context(session_id: str, message: str, intent: dict) -> dict[str, Any]:
    """Memory → RAG → verify ×2 → enriched intent for scraper + LLM."""
    memory = get_memory(session_id)
    history = get_history(session_id)

    theme_id = parse_theme(message) or memory.get("lastTheme")
    sector = intent.get("sector")
    if theme_id and not sector:
        theme_sectors = THEME_DEFINITIONS.get(theme_id, {}).get("sectors", [])
        if len(theme_sectors) == 1:
            sector = theme_sectors[0]
        elif theme_id == "ev":
            sector = None

    memory_symbols = _symbols_from_memory(memory) + _symbols_from_history(history)
    rag_hits = search_universe(message, top_k=28, theme_id=theme_id)

    if theme_id:
        theme_symbols = list(THEME_DEFINITIONS.get(theme_id, {}).get("symbols", []))
        for symbol in theme_symbols:
            if symbol not in [row["symbol"] for row in rag_hits]:
                stock = _SYMBOL_BY_NAME.get(symbol)
                if stock:
                    rag_hits.append(
                        {
                            "symbol": symbol,
                            "name": stock.get("name"),
                            "sector": stock.get("sector"),
                            "tier": stock.get("tier"),
                            "score": 0.99,
                            "reasons": [f"theme:{theme_id}"],
                        }
                    )
        rag_hits.sort(key=lambda row: row["score"], reverse=True)

    merged_symbols: list[str] = []
    for symbol in memory_symbols + [row["symbol"] for row in rag_hits]:
        if symbol not in merged_symbols:
            merged_symbols.append(symbol)

    pass_one = _verify_pass_one(merged_symbols, theme_id, sector)
    pass_two = _verify_pass_two(pass_one, rag_hits, theme_id)
    final_symbols = _apply_leader_whale_bias(pass_two, message, theme_id)

    if theme_id and not final_symbols:
        final_symbols = _apply_leader_whale_bias(
            list(THEME_DEFINITIONS[theme_id].get("symbols", []))[:18],
            message,
            theme_id,
        )

    rag_context = format_rag_context(rag_hits[:20])
    memory_context = (
        f"**SESSION_MEMORY:** sector={memory.get('sector')}, theme={memory.get('lastTheme')}, "
        f"symbols={memory.get('lastSymbols', [])}"
    )

    enriched_intent = {
        **intent,
        "sector": sector,
        "theme": theme_id,
        "rag_symbols": final_symbols[:24],
        "rag_hits": rag_hits[:20],
        "memory_symbols": memory_symbols,
    }

    trace = {
        "theme": theme_id,
        "sector": sector,
        "memoryCount": len(memory_symbols),
        "ragCount": len(rag_hits),
        "verifiedCount": len(final_symbols),
        "verifiedSymbols": final_symbols[:24],
    }

    return {
        "intent": enriched_intent,
        "rag_context": rag_context,
        "memory_context": memory_context,
        "trace": trace,
        "verification": {
            "passOne": pass_one,
            "passTwo": pass_two,
            "final": final_symbols[:24],
        },
    }
