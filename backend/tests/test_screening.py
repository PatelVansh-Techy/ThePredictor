"""Screening logic tests — run: PYTHONPATH=backend backend/app/venv/bin/python -m pytest backend/tests/test_screening.py -q"""

from app.scrapers.screener_in import evaluate_screening
from app.services.intent_service import apply_api_filters, build_intent
from app.services.screening_filters import normalize_filters


def test_hal_rejected_for_100cr_target_band():
    filters = normalize_filters(
        apply_api_filters(
            {},
            {"marketCap": {"enabled": True, "target": 100, "tolerancePct": 50}, "promoter": {"enabled": True, "min": 70}},
        ),
        "penny stock around 100cr",
    )
    assert filters["min_market_cap_cr"] == 50.0
    assert filters["max_market_cap_cr"] == 150.0

    hal_metrics = {"market_cap_cr": 292207.0, "promoter_holding": 71.64}
    screening = evaluate_screening(hal_metrics, filters)
    assert screening["passes_all"] is False
    assert "market_cap_above_max" in screening["rejection_reasons"][0]


def test_stock_inside_band_passes():
    filters = normalize_filters({"min_market_cap_cr": 50, "max_market_cap_cr": 150, "min_promoter_holding": 70})
    metrics = {"market_cap_cr": 120.0, "promoter_holding": 72.0}
    screening = evaluate_screening(metrics, filters)
    assert screening["passes_all"] is True


def test_zero_tolerance_is_floor_not_band():
    filters = normalize_filters(
        {"market_cap_target_cr": 7000, "market_cap_tolerance_pct": 0},
        "",
    )
    assert filters["min_market_cap_cr"] == 7000.0
    assert filters.get("max_market_cap_cr") is None

    screening = evaluate_screening({"market_cap_cr": 298122, "promoter_holding": 55}, filters)
    assert screening["passes_market_cap"] is True
    assert screening["passes_all"] is False


def test_build_intent_penny_phrase_sets_max_when_needed():
    intent = build_intent(
        "give me a penny stock with momentum",
        {"sector": "Defence", "filters": {"marketCap": {"enabled": True, "target": 100, "tolerancePct": 50}}},
    )
    assert intent["filters"]["max_market_cap_cr"] == 150.0
    assert intent["wants_penny"] is True
