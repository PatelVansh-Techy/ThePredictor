from app.services.agent_context_service import build_agent_context, parse_theme
from app.services.rag_service import search_universe


def test_parse_theme_ev():
    assert parse_theme("suggest market leader stocks of ev sector") == "ev"


def test_ev_rag_excludes_hal():
    hits = search_universe("ev sector market leaders", theme_id="ev", top_k=15)
    symbols = [row["symbol"] for row in hits]
    assert "HAL" not in symbols
    assert "ADANIENT" not in symbols
    assert "TATAMOTORS" in symbols or "M&M" in symbols


def test_agent_context_ev_verification():
    ctx = build_agent_context(
        "sess-test",
        "suggest me stocks which are leaders in ev sector",
        {"sector": None, "timeframes": ["3M"], "filters": {}, "requested_stocks": []},
    )
    symbols = ctx["intent"]["rag_symbols"]
    assert "HAL" not in symbols
    assert "ADANIENT" not in symbols
    assert len(symbols) >= 3


def test_power_whale_theme():
    ctx = build_agent_context(
        "sess-power",
        "give me stocks which are whales in power sector",
        {"sector": "Energy", "timeframes": ["3M"], "filters": {}, "requested_stocks": []},
    )
    assert ctx["intent"]["theme"] == "power"
    symbols = ctx["intent"]["rag_symbols"]
    assert "NTPC" in symbols or "POWERGRID" in symbols
    assert "HAL" not in symbols
