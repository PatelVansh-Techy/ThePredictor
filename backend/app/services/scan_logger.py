"""
Terminal scan report — all screening stats print here, not in the frontend.
"""

from __future__ import annotations

import logging
from typing import Any

from app.services.screening_filters import format_cap_range_label

logger = logging.getLogger("stockbaba.scan")


def log_scan_report(market_data: dict) -> None:
    intent = market_data.get("intent", {})
    filters = intent.get("filters", {})
    sector = intent.get("sector") or "All sectors"
    candidates = market_data.get("candidate_count", 0)
    matched = market_data.get("stocks", [])
    rejected = market_data.get("rejected", [])
    failures = market_data.get("failures", [])

    cap_label = format_cap_range_label(filters) or "No market-cap rule"

    lines = [
        "",
        "=" * 72,
        "SCREENER.IN SCAN REPORT (backend terminal only)",
        "=" * 72,
        f"Sector          : {sector}",
        f"Market cap rule : {cap_label}",
        (
            f"Promoter rule   : >= {filters['min_promoter_holding']:.0f}%"
            if filters.get("min_promoter_holding") is not None
            else "Promoter rule   : —"
        ),
        f"Candidates      : {candidates}",
        f"Passed filters  : {len(matched)}",
        f"Failed filters  : {len(rejected)}",
        f"Scrape errors   : {len(failures)}",
        "-" * 72,
    ]

    if matched:
        lines.append("PASSED — full scrape + cards in UI:")
        for stock in matched:
            url = stock.get("screener_url") or f"https://www.screener.in/company/{stock.get('symbol')}/"
            cap = stock.get("market_cap_cr")
            prom = stock.get("promoter_holding")
            lines.append(
                f"  • {stock.get('symbol'):12} | MktCap {cap:,.0f} Cr | Promoter {prom:.1f}% | {url}"
                if cap is not None and prom is not None
                else f"  • {stock.get('symbol'):12} | {url}"
            )
    else:
        lines.append("PASSED — none")

    if rejected:
        lines.append("-" * 72)
        lines.append("FAILED FILTERS (table in UI):")
        for stock in rejected:
            metrics = stock.get("screening", {}).get("metrics", {})
            reasons = ", ".join(stock.get("screening", {}).get("rejection_reasons", [])) or "filters"
            cap = metrics.get("market_cap_cr")
            prom = metrics.get("promoter_holding")
            lines.append(
                f"  • {stock.get('symbol'):12} | Cap {cap:,.0f} Cr | Prom {prom:.1f}% | {reasons}"
                if cap is not None and prom is not None
                else f"  • {stock.get('symbol'):12} | {reasons}"
            )

    if failures:
        lines.append("-" * 72)
        lines.append("SCRAPE FAILURES:")
        for stock in failures:
            lines.append(f"  • {stock.get('symbol')}: {stock.get('error')}")

    lines.append("=" * 72)
    lines.append("")

    report = "\n".join(str(line) for line in lines)
    logger.info(report)
    print(report, flush=True)
