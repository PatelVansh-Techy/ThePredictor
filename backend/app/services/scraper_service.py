"""
Scraper service — simple two-step Screener.in pipeline.

1. Screen every candidate on https://www.screener.in/company/<SYMBOL>/ (metrics only).
2. For stocks that PASS filters only → Yahoo breakout enrichment + UI stock cards.
3. Failed stocks → table rows only. Scan stats → backend terminal (scan_logger).
"""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.config import settings
from app.data.stock_universe import STOCK_UNIVERSE, TIER_PRIORITY
from app.scrapers.screener_in import (
    evaluate_screening,
    extract_screening_metrics,
    scrape_company_page,
)
from app.scrapers.yahoo_finance import scrape_stock
from app.services.scan_logger import log_scan_report
from app.services.screening_filters import market_cap_distance, normalize_filters
from app.services.response_builder import build_verified_facts

logger = logging.getLogger(__name__)

_cache: dict[str, tuple[float, dict]] = {}


def _screener_url(symbol: str) -> str:
    return f"https://www.screener.in/company/{symbol.upper()}/"


def _tier_rank(stock: dict) -> int:
    try:
        return TIER_PRIORITY.index(stock["tier"])
    except ValueError:
        return len(TIER_PRIORITY)


def _stocks_for_symbols(symbols: list[str]) -> list[dict]:
    order = {symbol: index for index, symbol in enumerate(symbols)}
    pool: list[dict] = []
    for stock in STOCK_UNIVERSE:
        if stock["symbol"] in order:
            pool.append(stock)
    pool.sort(key=lambda stock: order.get(stock["symbol"], 999))
    return pool


def select_candidates(intent: dict) -> list[dict]:
    rag_symbols = intent.get("rag_symbols") or []
    if rag_symbols:
        return _stocks_for_symbols(rag_symbols)[: settings.scraper_max_candidates]

    requested = intent.get("requested_stocks", [])
    if requested:
        candidates = []
        for symbol in requested:
            symbol_upper = symbol.upper()
            found = False
            for stock in STOCK_UNIVERSE:
                if stock["symbol"].upper() == symbol_upper:
                    candidates.append(stock)
                    found = True
                    break
            if not found:
                candidates.append(
                    {
                        "symbol": symbol_upper,
                        "name": symbol_upper,
                        "sector": intent.get("sector") or "Custom Analysis",
                        "tier": "BSE 500",
                    }
                )
        return candidates

    pool = [stock for stock in STOCK_UNIVERSE if not intent["sector"] or stock["sector"] == intent["sector"]]
    if intent.get("wants_penny") or intent.get("filters", {}).get("max_market_cap_cr"):
        pool.sort(key=lambda stock: (-_tier_rank(stock), stock["symbol"]))
    else:
        pool.sort(key=lambda stock: (_tier_rank(stock), stock["symbol"]))

    if intent["sector"]:
        return pool[: settings.scraper_max_candidates]

    grouped: dict[str, list[dict]] = {}
    for stock in pool:
        grouped.setdefault(stock["sector"], [])
        if len(grouped[stock["sector"]]) < 2:
            grouped[stock["sector"]].append(stock)

    return [stock for sector in grouped.values() for stock in sector][: settings.scraper_max_candidates]


def _proximity_limit(timeframe: str) -> float:
    return {"1M": 5, "3M": 7, "6M": 10, "1Y": 8}.get(timeframe, 8)


def _scrape_yahoo_cached(stock: dict) -> dict:
    cached = _cache.get(stock["symbol"])
    if cached and time.time() - cached[0] < settings.scraper_cache_ttl_seconds:
        return cached[1]
    value = scrape_stock(stock)
    _cache[stock["symbol"]] = (time.time(), value)
    return value


def _enrich_breakout(stock: dict, intent: dict) -> dict:
    requested = set(intent["timeframes"])
    matching_levels = []
    for level in stock.get("timeframe_levels", []):
        if level["timeframe"] not in requested:
            continue
        distance = level.get("distance_away")
        matching_levels.append(
            {
                **level,
                "near_breakout": distance is not None and -2 <= distance <= _proximity_limit(level["timeframe"]),
            }
        )
    return {**stock, "matching_levels": matching_levels}


def _get_screener_slug(stock: dict) -> str:
    return stock.get("screener_slug", stock.get("symbol", "")).upper()


def _merge_screener_stock(stock: dict, screener_data: dict) -> dict:
    metrics = screener_data.get("screening_metrics") or extract_screening_metrics(screener_data)
    price_info = screener_data.get("price_info", {}) or {}
    company_name = price_info.get("company_name") or stock.get("name")
    symbol = stock.get("symbol", "").upper()

    return {
        **stock,
        "source": "screener-in",
        "screener_url": screener_data.get("source_url") or _screener_url(symbol),
        "screener_slug": screener_data.get("slug") or symbol,
        "name": company_name,
        "cmp": metrics.get("cmp") or stock.get("cmp"),
        "market_cap_cr": metrics.get("market_cap_cr"),
        "promoter_holding": metrics.get("promoter_holding"),
        "fii_holding": metrics.get("fii_holding"),
        "dii_holding": metrics.get("dii_holding"),
        "pe_ratio": metrics.get("pe_ratio"),
        "key_ratios": screener_data.get("key_ratios", {}),
        "pros_cons": screener_data.get("pros_cons", {}),
        "shareholding": screener_data.get("shareholding", {}),
    }


def _screening_row(stock: dict, screener_data: dict | None, error: str | None) -> dict:
    """Minimal row for rejected/failed — no full card payload."""
    symbol = stock.get("symbol", "").upper()
    if error or not screener_data:
        return {
            **stock,
            "symbol": symbol,
            "screener_url": _screener_url(symbol),
            "error": error or "scrape_failed",
            "screening": {"passes_all": False, "rejection_reasons": ["scrape_failed"], "metrics": {}},
        }

    metrics = screener_data.get("screening_metrics") or extract_screening_metrics(screener_data)
    return {
        **stock,
        "symbol": symbol,
        "name": screener_data.get("price_info", {}).get("company_name") or stock.get("name"),
        "screener_url": screener_data.get("source_url") or _screener_url(symbol),
        "market_cap_cr": metrics.get("market_cap_cr"),
        "promoter_holding": metrics.get("promoter_holding"),
        "fii_holding": metrics.get("fii_holding"),
        "dii_holding": metrics.get("dii_holding"),
        "cmp": metrics.get("cmp"),
        "screening": {
            "passes_all": False,
            "metrics": metrics,
            "rejection_reasons": [],
        },
    }


def _scrape_for_screening(stock: dict) -> tuple[dict, dict | None, str | None]:
    slug = _get_screener_slug(stock)
    url = _screener_url(slug)
    try:
        logger.info("Screening %s → %s", slug, url)
        data = scrape_company_page(slug)
        return stock, data, None
    except Exception as error:
        logger.warning("Screen failed %s: %s", slug, error)
        return stock, None, str(error)


def scrape_market_data(intent: dict) -> dict:
    intent = {**intent, "filters": normalize_filters(intent.get("filters", {}), intent.get("raw", ""))}
    candidates = select_candidates(intent)
    filters = intent["filters"]

    rejected: list[dict] = []
    failures: list[dict] = []
    passed_with_pages: list[tuple[dict, dict]] = []
    screener_pages: dict[str, dict] = {}

    # Step 1 — screen all candidates on Screener.in
    screen_results: list[tuple[dict, dict | None, str | None]] = []
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(_scrape_for_screening, stock): stock for stock in candidates}
        for future in as_completed(futures):
            screen_results.append(future.result())

    screen_results.sort(key=lambda item: (_tier_rank(item[0]), item[0]["symbol"]))

    for stock, screener_data, error in screen_results:
        symbol = stock["symbol"].upper()

        if error or not screener_data:
            failures.append(_screening_row(stock, None, error or "Screener scrape failed"))
            continue

        metrics = screener_data.get("screening_metrics") or extract_screening_metrics(screener_data)
        screening = evaluate_screening(metrics, filters)

        if not screening["passes_all"]:
            row = _screening_row(stock, screener_data, None)
            row["screening"] = screening
            rejected.append(row)
            continue

        merged = _merge_screener_stock(stock, screener_data)
        merged["screening"] = screening
        passed_with_pages.append((merged, screener_data))

    # Step 2 — Yahoo enrichment ONLY for passed stocks (Screener page already fetched)
    stocks: list[dict] = []
    for stock, page_data in passed_with_pages:
        symbol = stock["symbol"]
        url = stock.get("screener_url") or _screener_url(symbol)
        logger.info("PASSED — card data %s → %s", symbol, url)
        print(f"[SCREENER] PASSED {symbol} → {url}", flush=True)

        screener_pages[symbol] = page_data

        try:
            yahoo = _scrape_yahoo_cached(stock)
            stocks.append(
                _enrich_breakout(
                    {
                        **stock,
                        "yahoo_symbol": yahoo.get("yahoo_symbol"),
                        "change_percent": yahoo.get("change_percent"),
                        "volume": yahoo.get("volume"),
                        "avg_volume": yahoo.get("avg_volume"),
                        "week_52_high": yahoo.get("week_52_high"),
                        "week_52_low": yahoo.get("week_52_low"),
                        "timeframe_levels": yahoo.get("timeframe_levels", []),
                        "source": "screener-in+yahoo-finance",
                    },
                    intent,
                )
            )
        except Exception as error:
            logger.warning("Yahoo enrichment failed for %s: %s", symbol, error)
            stocks.append(_enrich_breakout(stock, intent))

    stocks.sort(
        key=lambda stock: (
            market_cap_distance({"market_cap_cr": stock.get("market_cap_cr")}, filters),
            _tier_rank(stock),
            stock["symbol"],
        )
    )

    screener_context_parts = [
        screener_pages[s["symbol"]].get("llm_context", "")
        for s in stocks
        if s["symbol"] in screener_pages and screener_pages[s["symbol"]].get("llm_context")
    ]
    screener_combined_context = (
        "\n\n---\n\n".join(screener_context_parts) if screener_context_parts else ""
    )

    market_data = {
        "intent": intent,
        "source": "screener-in+yahoo-finance",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "universe_count": len(STOCK_UNIVERSE),
        "candidate_count": len(candidates),
        "pool_count": len(stocks),
        "screened_count": len(stocks),
        "rejected_count": len(rejected),
        "stocks": stocks,
        "rejected": rejected,
        "failures": failures,
        "verified_facts": build_verified_facts(stocks),
        "screener_pages": screener_pages,
        "screener_context": screener_combined_context,
        "screener_stocks_scraped": len(candidates),
        "screener_stocks_failed": len(failures),
    }

    log_scan_report(market_data)
    return market_data
