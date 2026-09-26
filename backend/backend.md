# BACKEND - Flask/OpenRouter

## Overview

The active backend is Python + Flask. It:
- accepts natural-language stock screener queries,
- scrapes Yahoo Finance quote/chart data with `requests`,
- injects structured market data into the Master AI Stock Screener Prompt,
- streams OpenRouter chat completions to the frontend with Server-Sent Events,
- keeps in-memory session history keyed by `sessionId`.

## Stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.11+ |
| Framework | Flask |
| AI Provider | OpenRouter OpenAI-compatible Chat Completions |
| Default Model | `openai/gpt-oss-20b:free` |
| Fallback Model | `openrouter/free` |
| Data Source | Yahoo Finance query endpoints |
| Streaming | SSE |
| Env | `python-dotenv` |

## Active Structure

```text
backend/
├── app.py
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── routes/
│   │   ├── chat.py
│   │   └── health.py
│   ├── services/
│   │   ├── intent_service.py
│   │   ├── openrouter_service.py
│   │   ├── scraper_service.py
│   │   └── session_service.py
│   ├── scrapers/
│   │   └── yahoo_finance.py
│   ├── prompts/
│   │   └── system_prompt.py
│   ├── data/
│   │   └── stock_universe.py
│   └── utils/
│       ├── sse.py
│       └── validator.py
├── venv/
├── requirements.txt
├── .env.example
└── README.md
```

## Mac Setup

```bash
cd backend
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Backend default: `http://localhost:5001`

## Environment

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=openai/gpt-oss-20b:free
OPENROUTER_FALLBACK_MODEL=openrouter/free
OPENROUTER_HTTP_REFERER=http://localhost:5173
OPENROUTER_APP_NAME=AI Stockbaba
FLASK_PORT=5001
CLIENT_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
SESSION_TTL_MINUTES=60
MAX_HISTORY_TURNS=20
SCRAPER_TIMEOUT_SECONDS=20
SCRAPER_CACHE_TTL_SECONDS=300
SCRAPER_MAX_CANDIDATES=18
```

## API

### `GET /api/health`

```json
{
  "status": "ok",
  "provider": "openrouter",
  "model": "openai/gpt-oss-20b:free",
  "scraper": "yahoo-finance/requests"
}
```

### `POST /api/chat`

Request:

```json
{
  "sessionId": "uuid-string",
  "message": "Give me pharma sector stocks near 3-month breakout"
}
```

Response stream:

```text
data: {"event":"scraping","active":true}
data: {"event":"scraping","active":false}
data: {"text":"**PHARMA & HEALTHCARE**\n\n"}
data: {"done":true}
```

## Core Prompt

The full Master AI Stock Screener Prompt - India Edition lives in:

```text
backend/app/prompts/system_prompt.py
```

Keep this as the single source of truth for model behavior.
