#!/usr/bin/env python3
"""Verify backend modules and optional live health endpoint."""

from __future__ import annotations

import json
import sys
import urllib.request

from app import create_app
from app.services.response_builder import build_stock_cards_payload
from app.services.screening_filters import normalize_filters


def main() -> int:
    app = create_app()
    client = app.test_client()

    health = client.get("/api/health")
    print("health:", health.status_code, health.get_json())

    filters = normalize_filters({"market_cap_target_cr": 7000, "market_cap_tolerance_pct": 0}, "")
    assert filters["min_market_cap_cr"] == 7000
    assert filters.get("max_market_cap_cr") is None

    cards = build_stock_cards_payload({"stocks": [], "rejected": []})
    assert "matched" in cards and "rejectedTable" in cards

    try:
        with urllib.request.urlopen("http://127.0.0.1:5001/api/health", timeout=2) as resp:
            live = json.loads(resp.read().decode())
            print("live health ok:", live.get("status"))
    except Exception as error:
        print("live server:", error)

    print("STACK_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
