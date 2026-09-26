"""Normalize LLM/stream text for safe UI rendering (ASCII-friendly)."""

from __future__ import annotations

import re
import unicodedata

_TABLE_RE = re.compile(
    r"\n?\|[^\n]+\|\n\|[-:\s|]+\|(?:\n\|[^\n]+\|)+",
    re.MULTILINE,
)


def sanitize_agent_text(text: str) -> str:
    if not text:
        return ""
    cleaned = unicodedata.normalize("NFKC", text)
    cleaned = cleaned.replace("\u00a0", " ").replace("\u202f", " ")
    cleaned = cleaned.replace("₹", "Rs.")
    cleaned = cleaned.replace("⭐", "*").replace("â­", "*").replace("â", "*")
    cleaned = _TABLE_RE.sub("\n", cleaned)
    cleaned = re.sub(r"\*\*OPERATOR ANALYSIS[^\n]*\*\*\s*", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()
