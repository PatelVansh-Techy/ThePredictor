"""
Normalize and evaluate screening filters (market cap range, promoter, FII, DII).
"""

from __future__ import annotations

import re
from typing import Any


DEFAULT_TOLERANCE_PCT = 50.0
PENNY_MAX_CAP_CR = 500.0
SMALL_CAP_MAX_CR = 2000.0


def _parse_around_cap_cr(message: str) -> float | None:
    match = re.search(
        r"(?:around|about|approx(?:imately)?|near|~)\s*(\d+(?:,\d+)?)\s*(?:cr|crore|crores)\b",
        message,
        re.I,
    )
    if match:
        return float(match.group(1).replace(",", ""))
    match = re.search(r"\b(\d+(?:,\d+)?)\s*(?:cr|crore|crores)\b", message, re.I)
    if match and re.search(r"\b(penny|small\s*cap|smallcap|micro)\b", message, re.I):
        return float(match.group(1).replace(",", ""))
    return None


def _wants_penny_or_smallcap(message: str) -> bool:
    return bool(re.search(r"\b(penny|penny stock|small\s*cap|smallcap|micro\s*cap|microcap)\b", message, re.I))


def apply_market_cap_range(filters: dict[str, Any], message: str = "") -> dict[str, Any]:
    """
    Convert UI 'target' or legacy 'min-only' into min_market_cap_cr + max_market_cap_cr.
    When user sets target 100 Cr, range becomes 50–150 Cr (±50% by default).
    """
    result = {**filters}
    target = result.get("market_cap_target_cr")
    tolerance_pct = result.get("market_cap_tolerance_pct", DEFAULT_TOLERANCE_PCT)
    min_cap = result.get("min_market_cap_cr")
    max_cap = result.get("max_market_cap_cr")

    message_target = _parse_around_cap_cr(message) if message else None
    if message_target is not None:
        target = message_target

    if target is None and min_cap is not None and max_cap is None and min_cap <= SMALL_CAP_MAX_CR:
        # Legacy sidebar: single value 100 means "around 100 Cr", not ">= 100 Cr only"
        target = float(min_cap)

    if target is not None:
        target = float(target)
        if tolerance_pct is None:
            tolerance_pct = DEFAULT_TOLERANCE_PCT
        else:
            tolerance_pct = float(tolerance_pct)

        result["market_cap_target_cr"] = target
        result["market_cap_tolerance_pct"] = tolerance_pct

        if tolerance_pct <= 0:
            # 0% tolerance = floor only (e.g. large-cap >= 7000 Cr), not a ± band
            result["min_market_cap_cr"] = target
            if result.get("max_market_cap_cr") is None:
                result["max_market_cap_cr"] = None
        else:
            delta = target * (tolerance_pct / 100.0)
            result["min_market_cap_cr"] = max(0.0, round(target - delta, 2))
            result["max_market_cap_cr"] = round(target + delta, 2)

    if _wants_penny_or_smallcap(message) and result.get("max_market_cap_cr") is None:
        cap = result.get("min_market_cap_cr")
        if cap is None or cap > PENNY_MAX_CAP_CR:
            result["max_market_cap_cr"] = PENNY_MAX_CAP_CR

    return result


def normalize_filters(filters: dict[str, Any], message: str = "") -> dict[str, Any]:
    return apply_market_cap_range(filters, message)


def market_cap_distance(metrics: dict[str, Any], filters: dict[str, Any]) -> float:
    """Lower is better — 0 when inside range."""
    actual = metrics.get("market_cap_cr")
    target = filters.get("market_cap_target_cr")
    if actual is None:
        return 1e12
    if target is not None:
        return abs(actual - float(target))
    return float(actual)


def format_cap_range_label(filters: dict[str, Any]) -> str | None:
    min_cap = filters.get("min_market_cap_cr")
    max_cap = filters.get("max_market_cap_cr")
    target = filters.get("market_cap_target_cr")
    if target is not None and min_cap is not None and max_cap is not None and min_cap != max_cap:
        return f"₹{min_cap:,.0f}–{max_cap:,.0f} Cr (target ~{target:,.0f} Cr)"
    if target is not None and min_cap is not None and max_cap is None:
        return f"≥ ₹{min_cap:,.0f} Cr (target {target:,.0f} Cr)"
    if min_cap is not None and max_cap is not None:
        return f"₹{min_cap:,.0f}–{max_cap:,.0f} Cr"
    if min_cap is not None:
        return f"≥ ₹{min_cap:,.0f} Cr"
    if max_cap is not None:
        return f"≤ ₹{max_cap:,.0f} Cr"
    return None
