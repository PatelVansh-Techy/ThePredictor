"""Corporate group membership for follow-up chat filters."""

from __future__ import annotations

import re

CORPORATE_GROUPS: dict[str, set[str]] = {
    "hdfc": {"HDFCBANK", "HDFCLIFE", "HDFCAMC"},
    "reliance": {"RELIANCE", "JIOFIN"},
    "tata": {
        "TCS",
        "TATAMOTORS",
        "TATASTEEL",
        "TATAPOWER",
        "TATACONSUM",
        "TATACOMM",
        "TITAN",
        "TRENT",
    },
    "adani": {
        "ADANIENT",
        "ADANIPORTS",
        "ADANIGREEN",
        "ADANIPOWER",
        "ADANITRANS",
    },
    "birla": {"GRASIM", "ULTRACEMCO", "HINDALCO"},
}

_GROUP_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (key, re.compile(rf"\b{re.escape(key)}(\s+group)?\b", re.I))
    for key in CORPORATE_GROUPS
]


def detect_corporate_group(message: str) -> str | None:
    for key, pattern in _GROUP_PATTERNS:
        if pattern.search(message):
            return key
    return None
