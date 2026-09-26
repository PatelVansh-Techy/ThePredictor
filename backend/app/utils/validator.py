import re

MAX_MESSAGE_LENGTH = 4000


def sanitize_message(value) -> str:
    if not isinstance(value, str):
        return ""
    return value.replace("\x00", "").strip()[:MAX_MESSAGE_LENGTH]


def sanitize_session_id(value) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"[^a-zA-Z0-9_-]", "", value)[:80]


def _sanitize_filters(value) -> dict | None:
    if not isinstance(value, dict):
        return None

    cleaned: dict = {}
    for key in ("marketCap", "promoter", "fii", "dii"):
        rule = value.get(key)
        if not isinstance(rule, dict):
            continue
        minimum = rule.get("min")
        entry = {
            "enabled": bool(rule.get("enabled", True)),
            "min": float(minimum) if minimum is not None else None,
        }
        if key == "marketCap":
            target = rule.get("target")
            tolerance = rule.get("tolerancePct")
            maximum = rule.get("max")
            if target is not None:
                entry["target"] = float(target)
            if tolerance is not None:
                entry["tolerancePct"] = float(tolerance)
            if maximum is not None:
                entry["max"] = float(maximum)
        cleaned[key] = entry
    return cleaned or None


def _sanitize_timeframes(value) -> list[str] | None:
    if not isinstance(value, list):
        return None
    allowed = [item for item in value if item in {"1M", "3M", "6M", "1Y"}]
    return allowed or None


def validate_chat_body(body: dict | None) -> tuple[bool, dict]:
    body = body or {}
    message = sanitize_message(body.get("message"))
    session_id = sanitize_session_id(body.get("sessionId"))
    if not message:
        return False, {"error": "Message is required."}

    sector = body.get("sector")
    sector_label = sector.strip()[:80] if isinstance(sector, str) and sector.strip() else None

    return True, {
        "message": message,
        "session_id": session_id,
        "sector": sector_label,
        "timeframes": _sanitize_timeframes(body.get("timeframes")),
        "filters": _sanitize_filters(body.get("filters")),
    }
