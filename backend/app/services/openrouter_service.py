from __future__ import annotations

import json
import re
import time
from typing import Iterable

import requests

from app.config import settings
from app.prompts.system_prompt import get_system_prompt
from app.services.agent_conversation_service import build_conversational_intro
from app.services.response_builder import build_stock_cards_payload
from app.utils.text_sanitize import sanitize_agent_text

OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": settings.openrouter_referer,
        "X-OpenRouter-Title": settings.openrouter_app_name,
        "X-Title": settings.openrouter_app_name,
    }


def _normalize_history(history: list[dict]) -> list[dict]:
    allowed = []
    for item in history:
        role = item.get("role")
        content = item.get("content")
        if role in {"user", "assistant"} and isinstance(content, str):
            allowed.append({"role": role, "content": content})
    return allowed


def build_enriched_user_message(user_message: str, market_data: dict) -> str:
    # Strip large screener_pages from JSON to avoid token overflow —
    # the pre-formatted screener_context text is much more compact
    json_data = {k: v for k, v in market_data.items() if k not in ("screener_pages", "screener_context")}
    operator_picks = market_data.get("stocks", [])[:2]

    parts = [
        user_message,
        "",
        "[OPERATOR_PICKS — discuss ONLY these in depth (max 2 cards in UI)]",
        json.dumps(operator_picks, ensure_ascii=True, indent=2),
        "",
        "[SCAN_CONTEXT — counts and filters]",
        json.dumps(
            {
                "pool_count": market_data.get("pool_count"),
                "follow_up": market_data.get("follow_up"),
                "follow_up_group": market_data.get("follow_up_group"),
                "verified_facts": market_data.get("verified_facts"),
            },
            ensure_ascii=True,
            indent=2,
        ),
    ]

    screener_context = market_data.get("screener_context", "")
    if screener_context and market_data.get("stocks"):
        parts.extend([
            "",
            "[SCREENER.IN FINANCIAL DATA — Detailed fundamentals for each stock]",
            "The data below is scraped LIVE from https://www.screener.in/company/<SYMBOL>/ for each stock that passed screening.",
            "Use this as your PRIMARY source of truth for financial ratios, quarterly results,",
            "P&L data, pros/cons, and shareholding. Do NOT hallucinate any numbers — quote",
            "exact figures from this data. If a field is missing, say 'Data not available'.",
            screener_context,
        ])

    rag_context = market_data.get("rag_context", "")
    memory_context = market_data.get("memory_context", "")
    agent_trace = market_data.get("agent_trace", {})
    if memory_context:
        parts.extend(["", memory_context])
    if rag_context:
        parts.extend(["", rag_context])
    if agent_trace:
        parts.extend(
            [
                "",
                "**AGENT_VERIFICATION_TRACE (memory → RAG → verify ×2):**",
                f"Theme={agent_trace.get('theme')}, verified_count={agent_trace.get('verifiedCount')}, "
                f"symbols={agent_trace.get('verifiedSymbols', [])}",
            ]
        )

    parts.extend([
        "",
        "INSTRUCTIONS:",
        "1. Reply as a chatbot — short paragraphs, no markdown tables.",
        "2. Use VERIFIED_FACTS_JSON / OPERATOR_PICKS only — max 2 names unless user asked to list the full pool.",
        "3. If breakout fields are empty, say data is unavailable — do not print N/A tables.",
        "4. Match the user's actual question (including follow-ups about corporate groups).",
    ])

    return "\n".join(parts)


def _payload(model: str, user_message: str, market_data: dict, history: list[dict]) -> dict:
    return {
        "model": model,
        "stream": True,
        "temperature": settings.temperature,
        "max_tokens": settings.max_tokens,
        "messages": [
            {"role": "system", "content": get_system_prompt()},
            *_normalize_history(history),
            {"role": "user", "content": build_enriched_user_message(user_message, market_data)},
        ],
    }


def _stream_openrouter(model: str, user_message: str, market_data: dict, history: list[dict]) -> Iterable[str]:
    response = requests.post(
        OPENROUTER_CHAT_URL,
        headers=_headers(),
        json=_payload(model, user_message, market_data, history),
        stream=True,
        timeout=settings.openrouter_timeout_seconds,
    )

    if response.status_code >= 400:
        raise RuntimeError(f"OpenRouter {response.status_code}: {response.text[:500]}")

    for raw_line in response.iter_lines(decode_unicode=True):
        if not raw_line:
            continue
        line = raw_line.strip()
        if not line.startswith("data:"):
            continue

        data = line.removeprefix("data:").strip()
        if data == "[DONE]":
            break

        try:
            chunk = json.loads(data)
        except json.JSONDecodeError:
            continue

        delta = chunk.get("choices", [{}])[0].get("delta", {})
        text = delta.get("content")
        if text:
            yield sanitize_agent_text(text)


def _stock_rows(market_data: dict) -> list[tuple[dict, dict]]:
    rows = []
    for stock in market_data.get("stocks", []):
        for level in stock.get("matching_levels", []):
            if level.get("near_breakout"):
                rows.append((stock, level))
    rows.sort(key=lambda item: item[1].get("distance_away") if item[1].get("distance_away") is not None else 99)
    return rows[:8]


def _development_response(market_data: dict) -> str:
    stocks = market_data.get("stocks", [])[:2]
    if not stocks:
        return (
            "OpenRouter is not configured and no screened picks are available. "
            "Set OPENROUTER_API_KEY for full chat, or relax sidebar filters."
        )

    lines = ["Here's my read on the operator picks (local mode, no LLM):", ""]
    for stock in stocks:
        cap = stock.get("market_cap_cr")
        promoter = stock.get("promoter_holding")
        lines.append(
            f"- **{stock['symbol']}** — Mkt cap {cap:,.0f} Cr, promoter {promoter:.1f}% "
            f"(Screener.in). Breakout detail needs Yahoo feed."
            if cap and promoter
            else f"- **{stock['symbol']}** — fundamentals on card."
        )
    return "\n".join(lines)


def _extract_upside_pct(text: str) -> float | None:
    patterns = [
        r"(?:upside|potential|target|gain)[^\d]{0,24}(\d+(?:\.\d+)?)\s*%",
        r"(\d+(?:\.\d+)?)\s*%\s*(?:upside|potential|target|gain)",
        r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\s*%\s*(?:upside|potential)",
    ]
    for pattern in patterns[:2]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return round(float(match.group(1)), 2)
    range_match = re.search(patterns[2], text, re.IGNORECASE)
    if range_match:
        low = float(range_match.group(1))
        high = float(range_match.group(2))
        return round((low + high) / 2, 2)
    return None


def enrich_cards_with_agent_thesis(card_payload: dict, llm_text: str) -> dict[str, dict] | None:
    """Attach LLM thesis + optional upside estimate per matched symbol."""
    matched = card_payload.get("matched") or []
    if not matched or not llm_text.strip():
        return None

    paragraphs = [part.strip() for part in llm_text.split("\n\n") if len(part.strip()) > 60]
    if not paragraphs:
        return None

    insights: dict[str, dict] = {}
    for index, card in enumerate(matched):
        symbol = card.get("symbol")
        if not symbol:
            continue
        paragraph = paragraphs[min(index, len(paragraphs) - 1)]
        if symbol.lower() in paragraph.lower() or index == 0:
            upside = _extract_upside_pct(paragraph)
            insights[symbol] = {
                "thesis": paragraph[:600],
                "breakoutPotentialPct": upside,
            }

    return insights or None


def stream_ai_response(
    user_message: str,
    market_data: dict,
    history: list[dict],
    *,
    card_payload: dict | None = None,
) -> Iterable[str]:
    payload = card_payload or build_stock_cards_payload(market_data)
    intro = build_conversational_intro(payload, market_data, user_message)
    yield intro + "\n\n"

    if not market_data.get("stocks") and not payload.get("matched"):
        return

    if not settings.openrouter_api_key:
        response = _development_response(market_data)
        for index in range(0, len(response), 220):
            yield sanitize_agent_text(response[index : index + 220])
            time.sleep(0.02)
        return

    model = settings.openrouter_model
    fallback = settings.openrouter_fallback_model
    try:
        yield from _stream_openrouter(model, user_message, market_data, history)
    except Exception:
        if fallback and fallback != model:
            yield from _stream_openrouter(fallback, user_message, market_data, history)
            return
        raise
