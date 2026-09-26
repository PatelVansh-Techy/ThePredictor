"""
Lightweight RAG over the stock universe (TF-IDF, no external vector DB).
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from app.data.stock_themes import THEME_DEFINITIONS
from app.data.stock_universe import STOCK_UNIVERSE, TIER_PRIORITY

_TOKEN_RE = re.compile(r"[a-z0-9&]+")

_INDEX: list[dict] | None = None
_IDF: dict[str, float] | None = None
_DOC_VECTORS: list[dict[str, float]] | None = None


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _stock_document(stock: dict) -> str:
    theme_bits: list[str] = []
    for theme_id, theme in THEME_DEFINITIONS.items():
        if stock["symbol"] in theme.get("symbols", []):
            theme_bits.extend(theme.get("keywords", []))
            theme_bits.append(theme_id)
        elif stock.get("sector") in theme.get("sectors", []):
            theme_bits.append(theme_id)

    return " ".join(
        [
            stock.get("symbol", ""),
            stock.get("name", ""),
            stock.get("sector", ""),
            stock.get("tier", ""),
            " ".join(stock.get("indices", [])),
            " ".join(theme_bits),
        ]
    ).lower()


def _build_index() -> None:
    global _INDEX, _IDF, _DOC_VECTORS
    if _INDEX is not None:
        return

    _INDEX = [{**stock, "doc_text": _stock_document(stock)} for stock in STOCK_UNIVERSE]
    doc_freq: Counter[str] = Counter()
    vectors: list[dict[str, float]] = []

    for row in _INDEX:
        tokens = _tokenize(row["doc_text"])
        counts = Counter(tokens)
        for term in counts:
            doc_freq[term] += 1
        vectors.append(dict(counts))

    doc_count = len(_INDEX)
    _IDF = {term: math.log((doc_count + 1) / (freq + 1)) + 1.0 for term, freq in doc_freq.items()}
    _DOC_VECTORS = []
    for counts in vectors:
        vec: dict[str, float] = {}
        for term, count in counts.items():
            vec[term] = (count / max(len(counts), 1)) * _IDF.get(term, 1.0)
        _DOC_VECTORS.append(vec)


def _vectorize_query(query: str) -> dict[str, float]:
    _build_index()
    tokens = _tokenize(query)
    counts = Counter(tokens)
    vec: dict[str, float] = {}
    for term, count in counts.items():
        vec[term] = (count / max(len(counts), 1)) * (_IDF or {}).get(term, 1.0)
    return vec


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(value * b.get(key, 0.0) for key, value in a.items())
    norm_a = math.sqrt(sum(value * value for value in a.values()))
    norm_b = math.sqrt(sum(value * value for value in b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _tier_boost(stock: dict) -> float:
    try:
        rank = TIER_PRIORITY.index(stock.get("tier", ""))
    except ValueError:
        rank = len(TIER_PRIORITY)
    return max(0.0, (len(TIER_PRIORITY) - rank) * 0.02)


def search_universe(query: str, *, top_k: int = 24, theme_id: str | None = None) -> list[dict[str, Any]]:
    """Return ranked universe rows with symbol, score, and match reasons."""
    _build_index()
    query_vec = _vectorize_query(query)
    theme = THEME_DEFINITIONS.get(theme_id or "", {})
    theme_symbols = set(theme.get("symbols", []))
    theme_sectors = set(theme.get("sectors", []))

    ranked: list[dict[str, Any]] = []
    for stock, doc_vec in zip(_INDEX or [], _DOC_VECTORS or []):
        score = _cosine(query_vec, doc_vec) + _tier_boost(stock)
        reasons: list[str] = []

        if theme_symbols and stock["symbol"] in theme_symbols:
            score += 0.35
            reasons.append(f"theme:{theme_id}")
        elif theme_sectors and stock.get("sector") in theme_sectors:
            score += 0.12
            reasons.append(f"sector:{stock.get('sector')}")

        if score <= 0.05 and not reasons:
            continue

        ranked.append(
            {
                "symbol": stock["symbol"],
                "name": stock.get("name"),
                "sector": stock.get("sector"),
                "tier": stock.get("tier"),
                "score": round(score, 4),
                "reasons": reasons or ["semantic"],
            }
        )

    ranked.sort(key=lambda row: row["score"], reverse=True)
    return ranked[:top_k]


def format_rag_context(hits: list[dict[str, Any]], *, title: str = "RAG_UNIVERSE_HITS") -> str:
    if not hits:
        return f"**{title}:** none"
    lines = [f"**{title} (verified universe — use ONLY these symbols for recommendations):**", ""]
    lines.append("| Symbol | Sector | Tier | Score | Match |")
    lines.append("|--------|--------|------|-------|-------|")
    for row in hits:
        reasons = ", ".join(row.get("reasons", []))
        lines.append(
            f"| {row['symbol']} | {row.get('sector', '')} | {row.get('tier', '')} | {row.get('score', 0)} | {reasons} |"
        )
    return "\n".join(lines)
