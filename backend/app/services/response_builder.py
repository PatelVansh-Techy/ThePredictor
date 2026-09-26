"""
Build deterministic, non-hallucinated markdown from verified Screener scrape data.
"""

from __future__ import annotations

from typing import Any

from app.services.agent_conversation_service import rank_stocks_for_operator
from app.services.screening_filters import format_cap_range_label

MAX_OPERATOR_PICKS = 2


def _fmt_inr(value: float | None) -> str:
    if value is None:
        return "N/A"
    return f"₹{value:,.2f}"


def _fmt_pct(value: float | None) -> str:
    if value is None:
        return "N/A"
    return f"{value:.2f}%"


def _fmt_cap_cr(value: float | None) -> str:
    if value is None:
        return "N/A"
    return f"₹{value:,.0f} Cr"


def _build_breakout_metrics(stock: dict) -> dict:
    level = _best_breakout_level(stock)
    if not level or level.get("distance_away") is None:
        return {
            "breakoutTargetPct": None,
            "breakoutPotentialPct": None,
            "nearBreakout": False,
        }

    distance = max(0.0, float(level["distance_away"]))
    near = bool(level.get("near_breakout"))
    extension = 10.0 if near else 6.0

    return {
        "breakoutTargetPct": round(distance, 2),
        "breakoutPotentialPct": round(distance + extension, 2),
        "nearBreakout": near,
    }


def _build_agent_reasons(stock: dict, intent: dict | None = None) -> list[str]:
    """Deterministic operator reasons from verified Screener + Yahoo data only."""
    reasons: list[str] = []
    filters = (intent or {}).get("filters", {})
    cap = stock.get("market_cap_cr")
    promoter = stock.get("promoter_holding")
    level = _best_breakout_level(stock)

    if cap is not None:
        cap_rule = format_cap_range_label(filters)
        if cap_rule:
            reasons.append(f"Market cap ₹{cap:,.0f} Cr fits your rule ({cap_rule}).")
        else:
            reasons.append(f"Market cap ₹{cap:,.0f} Cr (Screener.in verified).")

    if promoter is not None and filters.get("min_promoter_holding") is not None:
        reasons.append(
            f"Promoter holding {promoter:.2f}% — above your {filters['min_promoter_holding']:.0f}% floor."
        )
    elif promoter is not None:
        reasons.append(f"Promoter holding {promoter:.2f}% (Screener.in).")

    fii = stock.get("fii_holding")
    dii = stock.get("dii_holding")
    if fii is not None and dii is not None:
        reasons.append(f"FII {fii:.2f}% / DII {dii:.2f}% — institutional ownership tracked on Screener.in.")

    if level:
        if level.get("near_breakout"):
            reasons.append(
                f"Near {level.get('timeframe')} {level.get('breakout_type', 'breakout')} — "
                f"only {level.get('distance_away_text', 'N/A')} from resistance "
                f"at {level.get('breakout_level_text', 'N/A')}."
            )
        else:
            reasons.append(
                f"Approaching {level.get('timeframe')} resistance ({level.get('distance_away_text', 'N/A')}) "
                f"at {level.get('breakout_level_text', 'N/A')}."
            )
    else:
        reasons.append("Fundamentals passed screening; add a shorter timeframe if you need tighter breakout proximity.")

    sector = stock.get("sector")
    if sector and intent and intent.get("sector"):
        reasons.append(f"Sector match: {sector} (your {intent.get('sector')} scan).")

    return reasons


def _best_breakout_level(stock: dict) -> dict | None:
    levels = [level for level in stock.get("matching_levels", []) if level.get("near_breakout")]
    if not levels:
        levels = stock.get("matching_levels", []) or []
    if not levels:
        return None
    return sorted(
        levels,
        key=lambda level: level.get("distance_away") if level.get("distance_away") is not None else 99,
    )[0]


def stock_to_card(stock: dict, *, status: str = "matched", intent: dict | None = None) -> dict:
    """Shape scraped stock for frontend StockCard — exact Screener numbers."""
    level = _best_breakout_level(stock)
    breakout = _build_breakout_metrics(stock)
    agent_reasons = _build_agent_reasons(stock, intent) if status == "matched" else []
    metrics = stock.get("screening", {}).get("metrics", {})
    market_cap_cr = stock.get("market_cap_cr") if stock.get("market_cap_cr") is not None else metrics.get("market_cap_cr")
    promoter = stock.get("promoter_holding") if stock.get("promoter_holding") is not None else metrics.get("promoter_holding")
    fii = stock.get("fii_holding") if stock.get("fii_holding") is not None else metrics.get("fii_holding")
    dii = stock.get("dii_holding") if stock.get("dii_holding") is not None else metrics.get("dii_holding")
    cmp_value = stock.get("cmp")
    distance_away = level.get("distance_away") if level else None
    progress = max(0, min(100, 100 - distance_away)) if distance_away is not None else None

    rejection_reasons = stock.get("screening", {}).get("rejection_reasons", [])
    if status == "rejected" and rejection_reasons:
        summary = "; ".join(rejection_reasons)
    elif agent_reasons:
        summary = agent_reasons[0]
    elif level:
        summary = (
            f"{level.get('breakout_type', 'Breakout')} — "
            f"{level.get('distance_away_text') or 'distance N/A'} from "
            f"{level.get('breakout_level_text') or 'resistance'} ({level.get('timeframe', 'N/A')})."
        )
    else:
        summary = "Passed Screener.in screening. Breakout proximity data not available for selected window."

    return {
        "id": stock.get("symbol", "unknown").lower(),
        "symbol": stock.get("symbol"),
        "name": stock.get("name") or stock.get("symbol"),
        "sector": stock.get("sector"),
        "status": status,
        "cmp": _fmt_inr(cmp_value) if cmp_value is not None else "N/A",
        "cmpValue": cmp_value,
        "marketCap": _fmt_cap_cr(market_cap_cr),
        "marketCapCr": market_cap_cr,
        "promoter": _fmt_pct(promoter),
        "promoterPct": promoter,
        "fii": _fmt_pct(fii),
        "fiiPct": fii,
        "dii": _fmt_pct(dii),
        "diiPct": dii,
        "breakout": level.get("breakout_level_text") if level else "N/A",
        "distance": level.get("distance_away_text") if level else "N/A",
        "distanceAway": distance_away,
        "timeframe": level.get("timeframe") if level else "—",
        "breakoutType": level.get("breakout_type") if level else None,
        "progress": progress if progress is not None else 0,
        "rating": 4 if status == "matched" else None,
        "conviction": "high" if status == "matched" and distance_away is not None and distance_away <= 5 else "watch",
        "summary": summary,
        "screenerUrl": stock.get("screener_url"),
        "rejectionReasons": rejection_reasons,
        "breakoutTargetPct": breakout["breakoutTargetPct"],
        "breakoutPotentialPct": breakout["breakoutPotentialPct"],
        "nearBreakout": breakout["nearBreakout"],
        "agentReasons": agent_reasons,
        "agentReason": " ".join(agent_reasons),
    }


def rejected_to_table_row(stock: dict) -> dict:
    metrics = stock.get("screening", {}).get("metrics", {})
    cap = stock.get("market_cap_cr") if stock.get("market_cap_cr") is not None else metrics.get("market_cap_cr")
    promoter = (
        stock.get("promoter_holding")
        if stock.get("promoter_holding") is not None
        else metrics.get("promoter_holding")
    )
    reasons = stock.get("screening", {}).get("rejection_reasons", [])
    symbol = stock.get("symbol", "")

    return {
        "symbol": symbol,
        "name": stock.get("name") or symbol,
        "marketCap": _fmt_cap_cr(cap),
        "marketCapCr": cap,
        "promoter": _fmt_pct(promoter),
        "promoterPct": promoter,
        "reason": "; ".join(reasons) if reasons else (stock.get("error") or "Did not pass filters"),
        "screenerUrl": stock.get("screener_url") or f"https://www.screener.in/company/{symbol}/",
    }


def build_rejected_table(market_data: dict) -> list[dict]:
    rows = [rejected_to_table_row(stock) for stock in market_data.get("rejected", [])]
    for stock in market_data.get("failures", []):
        rows.append(rejected_to_table_row(stock))
    return rows


def build_stock_cards_payload(market_data: dict) -> dict:
    intent = market_data.get("intent", {})
    pool_stocks = market_data.get("stocks", [])
    pool_count = market_data.get("pool_count") or len(pool_stocks)
    top_stocks = rank_stocks_for_operator(pool_stocks, limit=MAX_OPERATOR_PICKS)

    matched = [stock_to_card(stock, status="matched", intent=intent) for stock in top_stocks]
    for index, card in enumerate(matched):
        card["isOperatorPick"] = True
        card["conviction"] = "high" if index == 0 else "mid"
        card["operatorRank"] = index + 1

    rejected_table = build_rejected_table(market_data) if not market_data.get("follow_up") else []
    operator_pick = matched[0] if matched else None

    return {
        "matched": matched,
        "rejectedTable": rejected_table,
        "operatorPick": operator_pick,
        "matchedCount": len(matched),
        "poolCount": pool_count,
        "rejectedCount": len(rejected_table),
        "candidateCount": market_data.get("candidate_count", 0),
    }


def build_frontend_summary(market_data: dict) -> str:
    """Deprecated — use build_conversational_intro; kept for dev fallback."""
    from app.services.agent_conversation_service import build_conversational_intro

    payload = build_stock_cards_payload(market_data)
    return build_conversational_intro(payload, market_data, market_data.get("intent", {}).get("raw", ""))


def build_verified_facts(stocks: list[dict]) -> list[dict]:
    facts = []
    for stock in stocks:
        facts.append(
            {
                "symbol": stock.get("symbol"),
                "name": stock.get("name"),
                "sector": stock.get("sector"),
                "cmp_inr": stock.get("cmp"),
                "market_cap_cr": stock.get("market_cap_cr"),
                "promoter_pct": stock.get("promoter_holding"),
                "fii_pct": stock.get("fii_holding"),
                "dii_pct": stock.get("dii_holding"),
                "pe_ratio": stock.get("pe_ratio"),
                "screener_url": stock.get("screener_url"),
                "source": "screener.in",
            }
        )
    return facts


def build_no_match_response(market_data: dict) -> str:
    return build_frontend_summary(market_data)


def build_verified_table(market_data: dict) -> str:
    stocks = market_data.get("stocks", [])
    if not stocks:
        return ""

    sections: dict[str, list[dict]] = {}
    for stock in stocks:
        sections.setdefault(stock.get("sector", "Unknown"), []).append(stock)

    lines = [
        "**VERIFIED STOCKS (Screener.in — use these exact numbers in your table)**",
        "",
    ]

    for sector, sector_stocks in sections.items():
        lines.extend(
            [
                f"**[{sector}]**",
                "",
                "| # | Stock (NSE) | CMP | Promoter % | FII % | DII % | Mkt Cap (Cr) | Source |",
                "|---|-------------|-----|------------|-------|-------|--------------|--------|",
            ]
        )
        for index, stock in enumerate(sector_stocks, start=1):
            url = stock.get("screener_url") or f"https://www.screener.in/company/{stock.get('symbol')}/"
            lines.append(
                f"| {index} | {stock.get('symbol')} | {_fmt_inr(stock.get('cmp'))} | "
                f"{_fmt_pct(stock.get('promoter_holding'))} | {_fmt_pct(stock.get('fii_holding'))} | "
                f"{_fmt_pct(stock.get('dii_holding'))} | {_fmt_cap_cr(stock.get('market_cap_cr'))} | "
                f"[Screener]({url}) |"
            )
        lines.append("")

    lines.extend(
        [
            "Copy CMP, Promoter %, FII %, DII %, and Mkt Cap **exactly** from this table. "
            "Add breakout columns only if present in LIVE MARKET DATA JSON. "
            "If missing, write **N/A** — never guess.",
            "",
        ]
    )
    return "\n".join(lines)


def build_analysis_preamble(market_data: dict) -> str:
    table = build_verified_table(market_data)
    facts = build_verified_facts(market_data.get("stocks", []))
    import json

    return "\n".join(
        [
            table,
            "**VERIFIED_FACTS_JSON (machine-readable — do not contradict):**",
            "```json",
            json.dumps(facts, ensure_ascii=False, indent=2),
            "```",
            "",
        ]
    )
