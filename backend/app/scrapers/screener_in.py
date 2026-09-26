"""
Screener.in company page scraper.

Fetches https://www.screener.in/company/<SLUG>/ and extracts structured
financial data: key ratios, quarterly results, annual P&L, pros/cons,
about section, shareholding, and peer info.

The slug is the NSE symbol in UPPERCASE (e.g., CUPID, TCS, INFY).
"""

from __future__ import annotations

import logging
import re
import time
from typing import Any
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup, Tag

from app.config import settings

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

# ── Cache ────────────────────────────────────────────────────────────────────
_screener_cache: dict[str, tuple[float, dict]] = {}
CACHE_TTL = 900  # 15 minutes — be respectful to screener.in


def _clean(text: str) -> str:
    """Collapse whitespace, strip."""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_market_cap_cr(value: str | None) -> float | None:
    """Parse Screener market-cap strings such as '₹ 15,234 Cr' into crore value."""
    if not value:
        return None
    text = _clean(str(value)).replace("₹", "")
    crore_match = re.search(r"([\d,.]+)\s*Cr", text, re.I)
    if crore_match:
        return float(crore_match.group(1).replace(",", ""))
    lakh_match = re.search(r"([\d,.]+)\s*L", text, re.I)
    if lakh_match:
        return float(lakh_match.group(1).replace(",", "")) / 100
    return None


def parse_percent(value: str | None) -> float | None:
    """Parse percentage strings such as '72.4%' or '72.4'."""
    if not value:
        return None
    text = _clean(str(value))
    if text in {"-", "—", "NA", "N/A"}:
        return None
    match = re.search(r"([\d.]+)\s*%?", text)
    if not match:
        return None
    return float(match.group(1))


def extract_screening_metrics(data: dict[str, Any]) -> dict[str, Any]:
    """
    Pull structured screening fields from a scraped Screener.in company page.
    Used to gate which stocks are scraped/displayed before the AI agent runs.
    """
    ratios = data.get("key_ratios", {}) or {}
    metrics: dict[str, Any] = {
        "market_cap_cr": None,
        "promoter_holding": None,
        "fii_holding": None,
        "dii_holding": None,
        "cmp": None,
        "pe_ratio": None,
        "screener_url": data.get("source_url"),
    }

    for key, value in ratios.items():
        lowered = key.lower()
        if "market cap" in lowered:
            metrics["market_cap_cr"] = parse_market_cap_cr(value)
        elif "promoter" in lowered and "holding" in lowered:
            metrics["promoter_holding"] = parse_percent(value)
        elif lowered in {"stock p/e", "p/e"} or lowered == "pe":
            metrics["pe_ratio"] = parse_percent(value)

    shareholding = data.get("shareholding", {}) or {}
    for row in shareholding.get("rows", []):
        label = _clean(row.get("label", "")).lower()
        values = row.get("values") or []
        latest = None
        for value in reversed(values):
            parsed = parse_percent(value)
            if parsed is not None:
                latest = parsed
                break

        if latest is None:
            continue

        if "promoter" in label:
            metrics["promoter_holding"] = latest
        elif "fii" in label or "foreign" in label:
            metrics["fii_holding"] = latest
        elif "dii" in label or "domestic" in label:
            metrics["dii_holding"] = latest

    price_info = data.get("price_info", {}) or {}
    price_raw = price_info.get("current_price")
    if price_raw:
        price_match = re.search(r"([\d,]+(?:\.\d+)?)", str(price_raw).replace(",", ""))
        if price_match:
            metrics["cmp"] = float(price_match.group(1))

    return metrics


def evaluate_screening(metrics: dict[str, Any], filters: dict[str, Any]) -> dict[str, Any]:
    """Return per-filter pass/fail flags and whether the stock passes all enabled rules."""

    def _check_min(actual: float | None, minimum: float | None) -> bool | None:
        if minimum is None:
            return None
        if actual is None:
            return False
        return actual >= minimum

    def _check_max(actual: float | None, maximum: float | None) -> bool | None:
        if maximum is None:
            return None
        if actual is None:
            return False
        return actual <= maximum

    market_cap = metrics.get("market_cap_cr")
    min_cap = filters.get("min_market_cap_cr")
    max_cap = filters.get("max_market_cap_cr")

    passes_min_cap = _check_min(market_cap, min_cap)
    passes_max_cap = _check_max(market_cap, max_cap)

    if passes_min_cap is None and passes_max_cap is None:
        passes_market_cap = None
    elif passes_min_cap is False or passes_max_cap is False:
        passes_market_cap = False
    else:
        passes_market_cap = True

    checks = {
        "passes_market_cap": passes_market_cap,
        "passes_market_cap_min": passes_min_cap,
        "passes_market_cap_max": passes_max_cap,
        "passes_promoter": _check_min(metrics.get("promoter_holding"), filters.get("min_promoter_holding")),
        "passes_fii": _check_min(metrics.get("fii_holding"), filters.get("min_fii_holding")),
        "passes_dii": _check_min(metrics.get("dii_holding"), filters.get("min_dii_holding")),
    }

    active = [value for value in checks.values() if value is not None]
    passes_all = all(active) if active else True

    rejection_reasons = []
    if passes_market_cap is False:
        if market_cap is None:
            rejection_reasons.append("market_cap_missing")
        elif max_cap is not None and market_cap > max_cap:
            rejection_reasons.append(f"market_cap_above_max ({market_cap:,.0f} > {max_cap:,.0f} Cr)")
        elif min_cap is not None and market_cap < min_cap:
            rejection_reasons.append(f"market_cap_below_min ({market_cap:,.0f} < {min_cap:,.0f} Cr)")
    if checks.get("passes_promoter") is False:
        rejection_reasons.append("promoter_below_min")
    if checks.get("passes_fii") is False:
        rejection_reasons.append("fii_below_min")
    if checks.get("passes_dii") is False:
        rejection_reasons.append("dii_below_min")

    return {
        **checks,
        "passes_all": passes_all,
        "rejection_reasons": rejection_reasons,
        "strict_filters": filters,
        "metrics": metrics,
    }


# ── HTTP ─────────────────────────────────────────────────────────────────────

def _fetch_html(url: str) -> str:
    resp = requests.get(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml",
        },
        timeout=settings.scraper_timeout_seconds,
    )
    resp.raise_for_status()
    return resp.text


# ── Section extractors ───────────────────────────────────────────────────────

def _extract_key_ratios(soup: BeautifulSoup) -> dict[str, str]:
    """Extract key ratios from the #top-ratios list."""
    ratios: dict[str, str] = {}
    for li in soup.select("#top-ratios li"):
        name_el = li.select_one(".name")
        value_el = li.select_one(".value")
        if name_el and value_el:
            name = _clean(name_el.get_text())
            value = _clean(value_el.get_text())
            if name and value:
                ratios[name] = value
    return ratios


def _extract_price_info(soup: BeautifulSoup) -> dict[str, Any]:
    """Extract current price and change from the top card."""
    info: dict[str, Any] = {}

    # Company name
    h1 = soup.select_one("#top h1")
    if h1:
        info["company_name"] = _clean(h1.get_text())

    # Current price
    price_div = soup.select_one("#top .font-size-18")
    if price_div:
        spans = price_div.select("span")
        if spans:
            info["current_price"] = _clean(spans[0].get_text())
        # Change percent
        change_span = price_div.select_one(".up, .down")
        if change_span:
            info["change_percent"] = _clean(change_span.get_text())

    # BSE / NSE codes
    links = soup.select(".company-links a[href*='bseindia'], .company-links a[href*='nseindia']")
    for link in links:
        text = _clean(link.get_text())
        if "BSE" in text:
            info["bse_code"] = text.replace("BSE:", "").strip()
        elif "NSE" in text:
            info["nse_code"] = text.replace("NSE:", "").strip()

    return info


def _extract_about(soup: BeautifulSoup) -> str:
    """Extract the About section text."""
    about_div = soup.select_one(".about")
    if about_div:
        return _clean(about_div.get_text())
    return ""


def _extract_key_points(soup: BeautifulSoup) -> str:
    """Extract key points / commentary."""
    commentary = soup.select_one(".commentary")
    if commentary:
        return _clean(commentary.get_text())
    return ""


def _extract_pros_cons(soup: BeautifulSoup) -> dict[str, list[str]]:
    """Extract pros and cons lists."""
    result: dict[str, list[str]] = {"pros": [], "cons": []}

    pros_div = soup.select_one(".pros")
    if pros_div:
        result["pros"] = [_clean(li.get_text()) for li in pros_div.select("li") if _clean(li.get_text())]

    cons_div = soup.select_one(".cons")
    if cons_div:
        result["cons"] = [_clean(li.get_text()) for li in cons_div.select("li") if _clean(li.get_text())]

    return result


def _extract_table_data(section: Tag, max_cols: int = 14) -> dict[str, Any]:
    """
    Generic table extractor for financial sections.
    Returns {headers: [...], rows: [{label, values: [...]}]}.
    """
    table = section.select_one("table.data-table")
    if not table:
        return {}

    # Extract headers
    headers: list[str] = []
    thead = table.select_one("thead tr")
    if thead:
        for th in thead.select("th"):
            headers.append(_clean(th.get_text()))

    # Extract data rows
    rows: list[dict[str, Any]] = []
    for tr in table.select("tbody tr"):
        cells = tr.select("td")
        if not cells:
            continue
        label = _clean(cells[0].get_text())
        values = [_clean(td.get_text()) for td in cells[1:max_cols]]
        if label:
            rows.append({"label": label, "values": values})

    return {"headers": headers[:max_cols], "rows": rows}


def _extract_quarterly_results(soup: BeautifulSoup) -> dict[str, Any]:
    """Extract quarterly results table."""
    section = soup.select_one("#quarters")
    if not section:
        return {}

    # Check if standalone or consolidated
    sub_info = section.select_one(".sub")
    table_type = _clean(sub_info.get_text()) if sub_info else ""

    data = _extract_table_data(section)
    if data:
        data["type"] = table_type
    return data


def _extract_annual_pl(soup: BeautifulSoup) -> dict[str, Any]:
    """Extract annual profit & loss table."""
    section = soup.select_one("#profit-loss")
    if not section:
        return {}
    return _extract_table_data(section)


def _extract_balance_sheet(soup: BeautifulSoup) -> dict[str, Any]:
    """Extract balance sheet table."""
    section = soup.select_one("#balance-sheet")
    if not section:
        return {}
    return _extract_table_data(section)


def _extract_cash_flow(soup: BeautifulSoup) -> dict[str, Any]:
    """Extract cash flow table."""
    section = soup.select_one("#cash-flow")
    if not section:
        return {}
    return _extract_table_data(section)


def _extract_ratios_table(soup: BeautifulSoup) -> dict[str, Any]:
    """Extract ratios table."""
    section = soup.select_one("#ratios")
    if not section:
        return {}
    return _extract_table_data(section)


def _extract_shareholding(soup: BeautifulSoup) -> dict[str, Any]:
    """Extract shareholding pattern from the investors/shareholding section."""
    section = soup.select_one("#shareholding")
    if not section:
        return {}
    return _extract_table_data(section)


def _extract_peer_info(soup: BeautifulSoup) -> dict[str, Any]:
    """Extract peer comparison metadata — sector, industry, benchmarks."""
    info: dict[str, Any] = {}

    peers_section = soup.select_one("#peers")
    if not peers_section:
        return info

    # Sector / industry chain
    sector_links = peers_section.select(".sub a[href*='/market/']")
    info["sector_chain"] = [_clean(a.get_text()) for a in sector_links]

    # Benchmark indices
    benchmark_links = peers_section.select("#benchmarks a")
    info["benchmarks"] = [_clean(a.get_text()) for a in benchmark_links]

    return info


def _format_for_llm(data: dict[str, Any], max_chars: int = 12000) -> str:
    """
    Convert structured data to a concise text summary suitable for LLM context.
    We keep it compact but information-rich.
    """
    parts: list[str] = []

    # Header
    price_info = data.get("price_info", {})
    company = price_info.get("company_name", data.get("slug", "Unknown"))
    parts.append(f"=== SCREENER.IN DATA: {company} ===")
    parts.append(f"Source: {data.get('source_url', '')}")
    parts.append(f"Scraped: {data.get('scraped_at', '')}")
    parts.append("")

    # Price
    if price_info:
        parts.append(f"Current Price: {price_info.get('current_price', 'N/A')} (Change: {price_info.get('change_percent', 'N/A')})")
        if price_info.get("nse_code"):
            parts.append(f"NSE: {price_info['nse_code']}")
        if price_info.get("bse_code"):
            parts.append(f"BSE: {price_info['bse_code']}")
        parts.append("")

    # Key Ratios
    ratios = data.get("key_ratios", {})
    if ratios:
        parts.append("KEY RATIOS:")
        for k, v in ratios.items():
            parts.append(f"  {k}: {v}")
        parts.append("")

    # About
    about = data.get("about", "")
    if about:
        parts.append(f"ABOUT: {about[:500]}")
        parts.append("")

    # Key Points
    key_points = data.get("key_points", "")
    if key_points:
        parts.append(f"KEY POINTS: {key_points[:500]}")
        parts.append("")

    # Pros / Cons
    pros_cons = data.get("pros_cons", {})
    if pros_cons.get("pros"):
        parts.append("PROS:")
        for p in pros_cons["pros"]:
            parts.append(f"  + {p}")
    if pros_cons.get("cons"):
        parts.append("CONS:")
        for c in pros_cons["cons"]:
            parts.append(f"  - {c}")
    if pros_cons.get("pros") or pros_cons.get("cons"):
        parts.append("")

    # Quarterly Results (compact)
    quarterly = data.get("quarterly_results", {})
    if quarterly.get("rows"):
        parts.append("QUARTERLY RESULTS:")
        headers = quarterly.get("headers", [])
        if headers:
            parts.append("  " + " | ".join(headers[:10]))
        for row in quarterly["rows"][:8]:  # Key rows only
            label = row["label"]
            vals = " | ".join(row["values"][:10])
            parts.append(f"  {label}: {vals}")
        parts.append("")

    # Annual P&L (compact)
    annual = data.get("annual_pl", {})
    if annual.get("rows"):
        parts.append("ANNUAL P&L:")
        headers = annual.get("headers", [])
        if headers:
            parts.append("  " + " | ".join(headers[:10]))
        for row in annual["rows"][:10]:
            label = row["label"]
            vals = " | ".join(row["values"][:10])
            parts.append(f"  {label}: {vals}")
        parts.append("")

    # Balance Sheet (compact)
    bs = data.get("balance_sheet", {})
    if bs.get("rows"):
        parts.append("BALANCE SHEET (recent):")
        headers = bs.get("headers", [])
        if headers:
            parts.append("  " + " | ".join(headers[:8]))
        for row in bs["rows"][:8]:
            label = row["label"]
            vals = " | ".join(row["values"][:8])
            parts.append(f"  {label}: {vals}")
        parts.append("")

    # Cash Flow (compact)
    cf = data.get("cash_flow", {})
    if cf.get("rows"):
        parts.append("CASH FLOW (recent):")
        for row in cf["rows"][:6]:
            label = row["label"]
            vals = " | ".join(row["values"][:8])
            parts.append(f"  {label}: {vals}")
        parts.append("")

    # Ratios table
    ratios_table = data.get("ratios_table", {})
    if ratios_table.get("rows"):
        parts.append("FINANCIAL RATIOS (historical):")
        for row in ratios_table["rows"][:10]:
            label = row["label"]
            vals = " | ".join(row["values"][:8])
            parts.append(f"  {label}: {vals}")
        parts.append("")

    # Shareholding
    shareholding = data.get("shareholding", {})
    if shareholding.get("rows"):
        parts.append("SHAREHOLDING PATTERN:")
        for row in shareholding["rows"][:6]:
            label = row["label"]
            vals = " | ".join(row["values"][:8])
            parts.append(f"  {label}: {vals}")
        parts.append("")

    # Peer info
    peers = data.get("peer_info", {})
    if peers.get("sector_chain"):
        parts.append(f"SECTOR: {' > '.join(peers['sector_chain'])}")
    if peers.get("benchmarks"):
        parts.append(f"INDICES: {', '.join(peers['benchmarks'])}")

    text = "\n".join(parts)
    # Truncate if too long
    if len(text) > max_chars:
        text = text[:max_chars - 50] + "\n\n[... truncated for token limit ...]"
    return text


# ── Public API ───────────────────────────────────────────────────────────────

def scrape_company_page(slug: str) -> dict[str, Any]:
    """
    Scrape a company page from Screener.in.

    Args:
        slug: The company slug — typically the NSE symbol in UPPERCASE (e.g., "CUPID", "TCS").
              Do NOT lowercase this — Screener.in URLs are case-sensitive.

    Returns:
        A dict with structured financial data plus an 'llm_context' key containing
        a formatted text summary ready to inject into LLM context.
    """
    # Check cache first
    cache_key = slug.upper()
    cached = _screener_cache.get(cache_key)
    if cached and time.time() - cached[0] < CACHE_TTL:
        logger.info("Screener cache hit for %s", cache_key)
        return cached[1]

    # Use UPPERCASE slug — Screener.in is case-sensitive
    url = f"https://www.screener.in/company/{quote(slug.upper(), safe='')}/"
    logger.info("Scraping Screener.in: %s", url)

    html = _fetch_html(url)
    soup = BeautifulSoup(html, "lxml")

    # Remove noise
    for tag in soup.select("script, style, noscript, iframe"):
        tag.decompose()

    data: dict[str, Any] = {
        "slug": slug.upper(),
        "source_url": url,
        "scraped_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "price_info": _extract_price_info(soup),
        "key_ratios": _extract_key_ratios(soup),
        "about": _extract_about(soup),
        "key_points": _extract_key_points(soup),
        "pros_cons": _extract_pros_cons(soup),
        "quarterly_results": _extract_quarterly_results(soup),
        "annual_pl": _extract_annual_pl(soup),
        "balance_sheet": _extract_balance_sheet(soup),
        "cash_flow": _extract_cash_flow(soup),
        "ratios_table": _extract_ratios_table(soup),
        "shareholding": _extract_shareholding(soup),
        "peer_info": _extract_peer_info(soup),
    }

    data["screening_metrics"] = extract_screening_metrics(data)

    # Pre-format for LLM context injection
    data["llm_context"] = _format_for_llm(data)

    # Cache it
    _screener_cache[cache_key] = (time.time(), data)

    return data


def scrape_multiple(slugs: list[str]) -> dict[str, dict[str, Any]]:
    """
    Scrape multiple company pages. Returns a dict keyed by slug.
    Adds a small delay between requests to be respectful.
    """
    results: dict[str, dict[str, Any]] = {}
    for i, slug in enumerate(slugs):
        try:
            results[slug.upper()] = scrape_company_page(slug)
            # Small delay between requests (skip for cached/first)
            if i > 0 and slug.upper() not in _screener_cache:
                time.sleep(0.5)
        except requests.HTTPError as e:
            logger.warning("Screener.in HTTP error for %s: %s", slug, e)
            results[slug.upper()] = {
                "slug": slug.upper(),
                "error": f"HTTP {e.response.status_code}" if e.response else str(e),
                "llm_context": f"[Screener.in data unavailable for {slug.upper()}: HTTP error]",
            }
        except Exception as e:
            logger.warning("Screener.in scrape failed for %s: %s", slug, e)
            results[slug.upper()] = {
                "slug": slug.upper(),
                "error": str(e),
                "llm_context": f"[Screener.in data unavailable for {slug.upper()}: {e}]",
            }
    return results
