import time

from flask import Blueprint, request

from app.scrapers.market_indices import fetch_market_pulse
from app.routes.health import _market_state

market_bp = Blueprint("market", __name__)


@market_bp.get("/pulse")
@market_bp.get("/pulse/")
def market_pulse():
    force = request.args.get("refresh") == "1"
    pulse = fetch_market_pulse(force=force)
    return {
        "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "market": _market_state(),
        "indices": {
            "nifty50": pulse.get("nifty50", {}),
            "sensex": pulse.get("sensex", {}),
            "bankNifty": pulse.get("bankNifty", {}),
            "indiaVix": pulse.get("indiaVix", {}),
        },
    }
