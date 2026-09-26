from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from app.config import settings

_client = None
_db = None
_last_error = None
_indexes_ready = False


def _now() -> datetime:
    return datetime.now(timezone.utc)


def is_configured() -> bool:
    return bool(settings.mongodb_uri)


def _load_pymongo():
    try:
        from pymongo import ASCENDING, DESCENDING, MongoClient
    except Exception as error:  # pragma: no cover - protects local dev before pip install
        raise RuntimeError(f"pymongo is not installed: {error}") from error
    return ASCENDING, DESCENDING, MongoClient


def get_database():
    global _client, _db, _last_error, _indexes_ready

    if not is_configured():
        return None

    if _db is not None:
        return _db

    try:
        _, _, MongoClient = _load_pymongo()
        _client = MongoClient(
            settings.mongodb_uri,
            serverSelectionTimeoutMS=settings.mongodb_server_selection_timeout_ms,
        )
        _client.admin.command("ping")
        _db = _client[settings.mongodb_db_name]
        if not _indexes_ready:
            ensure_indexes()
            _indexes_ready = True
        _last_error = None
        return _db
    except Exception as error:
        _client = None
        _db = None
        _last_error = str(error)
        return None


def ensure_indexes() -> None:
    db = _db
    if db is None:
        return

    ASCENDING, DESCENDING, _ = _load_pymongo()
    db.sessions.create_index([("updated_at", DESCENDING)])
    db.sessions.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
    db.scans.create_index([("session_id", ASCENDING), ("created_at", DESCENDING)])
    db.scans.create_index([("created_at", DESCENDING)])
    db.scans.create_index([("sector", ASCENDING), ("created_at", DESCENDING)])


def mongo_status() -> dict[str, Any]:
    db = get_database()
    if not is_configured():
        return {
            "configured": False,
            "connected": False,
            "mode": "memory",
            "database": None,
            "error": None,
        }

    return {
        "configured": True,
        "connected": db is not None,
        "mode": "mongodb" if db is not None else "memory-fallback",
        "database": settings.mongodb_db_name,
        "error": _last_error,
    }


def find_session(session_id: str) -> dict | None:
    db = get_database()
    if db is None:
        return None
    return db.sessions.find_one({"_id": session_id}, {"_id": False})


def upsert_session(session: dict) -> None:
    db = get_database()
    if db is None:
        return

    session_id = session["id"]
    updated_at = _now()
    created_at = session.get("created_at_dt") or updated_at
    expires_at = updated_at + timedelta(minutes=settings.session_ttl_minutes)

    document = {
        "id": session_id,
        "history": session.get("history", []),
        "memory": session.get("memory", {}),
        "created_at": created_at,
        "updated_at": updated_at,
        "expires_at": expires_at,
    }
    db.sessions.update_one({"_id": session_id}, {"$set": document, "$setOnInsert": {"_id": session_id}}, upsert=True)


def save_scan(
    *,
    session_id: str,
    user_message: str,
    intent: dict,
    market_data: dict | None = None,
    assistant_response: str | None = None,
    error: str | None = None,
) -> str | None:
    db = get_database()
    if db is None:
        return None

    document = {
        "session_id": session_id,
        "user_message": user_message,
        "assistant_response": assistant_response,
        "intent": intent,
        "sector": intent.get("sector"),
        "timeframes": intent.get("timeframes", []),
        "filters": intent.get("filters", {}),
        "market_data_summary": {
            "source": (market_data or {}).get("source"),
            "candidate_count": (market_data or {}).get("candidate_count", 0),
            "stocks": len((market_data or {}).get("stocks", [])),
            "failures": len((market_data or {}).get("failures", [])),
        },
        "error": error,
        "created_at": _now(),
    }
    result = db.scans.insert_one(document)
    return str(result.inserted_id)


def recent_scans(session_id: str | None = None, limit: int = 20) -> list[dict]:
    db = get_database()
    if db is None:
        return []

    query = {"session_id": session_id} if session_id else {}
    rows = db.scans.find(query).sort("created_at", -1).limit(limit)
    scans = []
    for row in rows:
        row["id"] = str(row.pop("_id"))
        scans.append(row)
    return scans
