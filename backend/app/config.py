import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _list(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = _int("FLASK_PORT", 5001)
    debug: bool = _bool("FLASK_DEBUG", True)
    client_origins: list[str] = None

    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    openrouter_model: str = os.getenv("OPENROUTER_MODEL", "z-ai/glm-5.2:free")
    openrouter_fallback_model: str = os.getenv("OPENROUTER_FALLBACK_MODEL", "openrouter/free")
    openrouter_referer: str = os.getenv("OPENROUTER_HTTP_REFERER", "http://localhost:5173")
    openrouter_app_name: str = os.getenv("OPENROUTER_APP_NAME", "AI Stockbaba")
    openrouter_timeout_seconds: int = _int("OPENROUTER_TIMEOUT_SECONDS", 90)
    max_tokens: int = _int("OPENROUTER_MAX_TOKENS", 4096)
    temperature: float = float(os.getenv("OPENROUTER_TEMPERATURE", "0.35"))

    session_ttl_minutes: int = _int("SESSION_TTL_MINUTES", 60)
    max_history_turns: int = _int("MAX_HISTORY_TURNS", 20)
    mongodb_uri: str = os.getenv("MONGODB_URI", "")
    mongodb_db_name: str = os.getenv("MONGODB_DB_NAME", "ai_stockbaba")
    mongodb_server_selection_timeout_ms: int = _int("MONGODB_SERVER_SELECTION_TIMEOUT_MS", 2000)
    scraper_timeout_seconds: int = _int("SCRAPER_TIMEOUT_SECONDS", 20)
    scraper_cache_ttl_seconds: int = _int("SCRAPER_CACHE_TTL_SECONDS", 300)
    scraper_max_candidates: int = _int("SCRAPER_MAX_CANDIDATES", 18)


settings = Settings(client_origins=_list("CLIENT_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"))
