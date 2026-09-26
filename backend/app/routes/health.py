from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Blueprint

from app.config import settings
from app.scrapers.market_indices import fetch_market_pulse

health_bp = Blueprint("health", __name__)


def _market_state() -> dict:
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    is_weekday = now.weekday() < 5
    current_minutes = now.hour * 60 + now.minute
    is_open = is_weekday and (9 * 60 + 15) <= current_minutes <= (15 * 60 + 30)
    return {"status": "MARKET OPEN" if is_open else "MARKET CLOSED", "timezone": "Asia/Kolkata"}


@health_bp.get("")
@health_bp.get("/")
def health():
    return {
        "status": "ok",
        "provider": "openrouter",
        "model": settings.openrouter_model,
        "fallbackModel": settings.openrouter_fallback_model,
        "apiKeyConfigured": bool(settings.openrouter_api_key),
        "scraper": "screener-in+yahoo-finance",
        "storage": "in-memory-sessions",
        "database": "not-connected",
        "integrations": {
            "frontend": "sse-/api/chat",
            "screener": "live",
            "yahoo": "breakout-enrichment",
            "openrouter": bool(settings.openrouter_api_key),
        },
        "market": _market_state(),
        "marketPulse": fetch_market_pulse(force=False),
    }
