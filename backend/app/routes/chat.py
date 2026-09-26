from flask import Blueprint, Response, request, stream_with_context

from app.services.agent_context_service import build_agent_context
from app.services.agent_conversation_service import (
    build_conversational_intro,
    build_operator_picks_market_data,
    compact_market_snapshot,
    is_follow_up_message,
)
from app.services.intent_service import build_intent
from app.services.openrouter_service import enrich_cards_with_agent_thesis, stream_ai_response
from app.services.response_builder import build_stock_cards_payload
from app.services.scraper_service import scrape_market_data
from app.services.session_service import append_history, create_session_id, get_history, get_memory, set_memory
from app.utils.sse import sse_event
from app.utils.validator import validate_chat_body

chat_bp = Blueprint("chat", __name__)


@chat_bp.post("")
@chat_bp.post("/")
def chat():
    ok, payload = validate_chat_body(request.get_json(silent=True))
    if not ok:
        return payload, 400

    session_id = payload["session_id"] or create_session_id()
    user_message = payload["message"]
    intent = build_intent(
        user_message,
        {
            "sector": payload.get("sector"),
            "timeframes": payload.get("timeframes"),
            "filters": payload.get("filters"),
        },
    )
    history = get_history(session_id)
    memory = get_memory(session_id)

    def generate():
        full_response = ""
        scan_intent = intent
        yield sse_event({"event": "session", "sessionId": session_id})
        yield sse_event({"event": "scraping", "active": True})

        try:
            follow_up = is_follow_up_message(user_message) and memory.get("lastMarketSnapshot")
            if follow_up:
                scan_intent = memory.get("lastMarketSnapshot", {}).get("intent") or scan_intent
                market_data = build_operator_picks_market_data(memory["lastMarketSnapshot"], user_message)
                market_data["verified_facts"] = [
                    {
                        "symbol": s.get("symbol"),
                        "market_cap_cr": s.get("market_cap_cr"),
                        "promoter_pct": s.get("promoter_holding"),
                    }
                    for s in market_data.get("stocks", [])
                ]
                yield sse_event({"event": "agent-context", "trace": {"mode": "follow-up"}})
            else:
                agent_ctx = build_agent_context(session_id, user_message, scan_intent)
                scan_intent = agent_ctx["intent"]
                yield sse_event(
                    {
                        "event": "agent-context",
                        "trace": agent_ctx["trace"],
                        "verifiedSymbols": agent_ctx["trace"].get("verifiedSymbols", []),
                    }
                )
                market_data = scrape_market_data(scan_intent)
                market_data["rag_context"] = agent_ctx.get("rag_context", "")
                market_data["memory_context"] = agent_ctx.get("memory_context", "")
                market_data["agent_trace"] = agent_ctx.get("trace", {})
                market_data["pool_count"] = len(market_data.get("stocks", []))

            card_payload = build_stock_cards_payload(market_data)
            chat_intro = build_conversational_intro(card_payload, market_data, user_message)

            set_memory(
                session_id,
                {
                    "sector": scan_intent.get("sector"),
                    "lastTheme": scan_intent.get("theme"),
                    "timeframes": scan_intent.get("timeframes", intent.get("timeframes")),
                    "filters": scan_intent.get("filters", intent.get("filters")),
                    "lastPrompt": user_message,
                    "lastSymbols": [
                        s["symbol"] for s in (memory.get("lastMarketSnapshot") or {}).get("stocks", [])
                    ],
                    "lastMarketSnapshot": memory.get("lastMarketSnapshot")
                    if follow_up
                    else compact_market_snapshot(market_data),
                },
            )

            yield sse_event({"event": "scraping", "active": False})
            yield sse_event({"event": "stock-cards", **card_payload, "chatIntro": chat_intro})
            yield sse_event(
                {
                    "event": "market-data",
                    "stocks": card_payload["matchedCount"],
                    "poolCount": card_payload.get("poolCount", 0),
                    "rejected": card_payload["rejectedCount"],
                }
            )

            append_history(session_id, "user", user_message)
            agent_thesis = ""
            for text in stream_ai_response(
                user_message, market_data, history, card_payload=card_payload
            ):
                full_response += text
                agent_thesis += text
                yield sse_event({"text": text})

            insights = enrich_cards_with_agent_thesis(card_payload, agent_thesis)
            if insights:
                yield sse_event({"event": "stock-insights", "insights": insights})

            append_history(session_id, "assistant", full_response)
            yield sse_event({"done": True})
        except Exception as error:
            yield sse_event({"event": "scraping", "active": False})
            yield sse_event({"error": str(error)})
            yield sse_event({"done": True})

    return Response(stream_with_context(generate()), mimetype="text/event-stream")
