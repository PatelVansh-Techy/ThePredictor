from __future__ import annotations

import time
import uuid

from app.config import settings

_sessions: dict[str, dict] = {}


def create_session_id() -> str:
    return str(uuid.uuid4())


def _prune_expired() -> None:
    ttl_seconds = settings.session_ttl_minutes * 60
    now = time.time()
    expired = [session_id for session_id, session in _sessions.items() if now - session["updated_at"] > ttl_seconds]
    for session_id in expired:
        del _sessions[session_id]


def get_session(session_id: str | None) -> dict:
    _prune_expired()
    resolved_id = session_id or create_session_id()
    if resolved_id not in _sessions:
        _sessions[resolved_id] = {
            "id": resolved_id,
            "history": [],
            "memory": {},
            "created_at": time.time(),
            "updated_at": time.time(),
        }
    return _sessions[resolved_id]


def get_history(session_id: str | None) -> list[dict]:
    return list(get_session(session_id)["history"])


def append_history(session_id: str, role: str, content: str) -> list[dict]:
    session = get_session(session_id)
    session["history"].append({"role": role, "content": content})
    max_messages = settings.max_history_turns * 2
    if len(session["history"]) > max_messages:
        session["history"] = session["history"][-max_messages:]
    session["updated_at"] = time.time()
    return session["history"]


def get_memory(session_id: str | None) -> dict:
    session = get_session(session_id)
    return dict(session.get("memory", {}))


def set_memory(session_id: str, patch: dict) -> dict:
    session = get_session(session_id)
    session["memory"].update(patch)
    session["updated_at"] = time.time()
    return session["memory"]
