# AI Stockbaba — Backend Engine

Flask backend powering the **OPERATOR** Indian Equity Breakout Screener. It provides real-time web scraping, two-stage quantitative screening, Server-Sent Events (SSE) chat streaming, and zero-hallucination LLM synthesis via OpenRouter.

---

## 🏛 Architecture & Tech Stack

| Component | Technology | Purpose |
|---|---|---|
| **Runtime** | Python 3.11+ | Execution environment |
| **Framework** | Flask 3.x | Modular application factory with Blueprints (`chat`, `market`, `health`) |
| **AI Gateway** | OpenRouter Chat API | LLM completions (`https://openrouter.ai/api/v1/chat/completions`) |
| **Primary Model** | `z-ai/glm-5.2:free` | Zhipu AI GLM 5.2 (1M context MoE reasoning model) |
| **Failover Model**| `openrouter/free` | Zero-downtime fallback when primary hits rate limits |
| **Fundamentals**  | Screener.in | Live HTML scraping via `requests` + `BeautifulSoup4` |
| **Technicals**    | Yahoo Finance | Quote & chart query v8 endpoints for 52W high/low & swing levels |
| **Streaming**     | SSE (`text/event-stream`)| Token-by-token and event-driven JSON payloads |
| **State Storage** | In-Memory / MongoDB | Session history, theme cache, and scan memory |

---

## 🔄 Two-Stage Data Scraping Pipeline

```
Candidate Universe (2,000+ NSE Stocks)
               │
               ▼
┌─────────────────────────────────────────────────┐
│ Stage 1: Screener.in Live Fundamental Screening │
│ Concurrently scrapes https://www.screener.in    │
│ Parses: CMP, Market Cap Cr, Promoter %, P/E,    │
│ ROCE, ROE, D/E, FII/DII institutional holdings  │
└─────────────────────────────────────────────────┘
               │
       Evaluates Filters
      ┌────────┴────────┐
      ▼                 ▼
[Failed Gate]     [Passed Gate]
      │                 │
      ▼                 ▼
Rejected Stocks   ┌────────────────────────────────────────────────┐
Audit Table       │ Stage 2: Yahoo Finance Breakout Enrichment     │
(with reason)     │ Scrapes: 52W High, Volume, Multi-TF Swings     │
                  │ Computes: Distance to 52W High Breakout %      │
                  └────────────────────────────────────────────────┘
                                │
                                ▼
                  Ranks Top Candidates ("Operator Picks")
                                │
                                ▼
                  Injects into VERIFIED_FACTS_JSON
                                │
                                ▼
                  Streams GLM 5.2 Reasoning over SSE
```

---

## 🚀 Setup & Running Locally

```bash
# 1. Navigate to backend directory
cd backend

# 2. Create virtual environment
python3 -m venv venv

# 3. Activate virtual environment (MUST use source)
source venv/bin/activate

# 4. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 5. Configure environment
cp .env.example app/.env
# Edit app/.env with your OPENROUTER_API_KEY

# 6. Start the Flask server
python app.py
```

Server default URL: **`http://localhost:5001`**

---

## ⚙️ Environment Configuration (`app/.env`)

```env
# OpenRouter API Key
OPENROUTER_API_KEY=sk-or-v1-your-key-here

# AI Models (Primary + Automatic Failover)
OPENROUTER_MODEL=z-ai/glm-5.2:free
OPENROUTER_FALLBACK_MODEL=openrouter/free

OPENROUTER_HTTP_REFERER=http://localhost:5173
OPENROUTER_APP_NAME=AI Stockbaba
OPENROUTER_MAX_TOKENS=4096
OPENROUTER_TEMPERATURE=0.35

# Networking
HOST=127.0.0.1
FLASK_PORT=5001
FLASK_DEBUG=true
CLIENT_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# Session TTL
SESSION_TTL_MINUTES=60
MAX_HISTORY_TURNS=20

# Optional MongoDB
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=ai_stockbaba

# Scraper Settings
SCRAPER_TIMEOUT_SECONDS=20
SCRAPER_CACHE_TTL_SECONDS=300
SCRAPER_MAX_CANDIDATES=18
```

---

## 📡 API Endpoints

### `GET /api/health`
Checks provider status, active models, market clock, and scraper readiness.

### `GET /api/market/pulse`
Returns live Indian index telemetry (Nifty 50, Sensex, Bank Nifty, India VIX) and market open/closed status. Supports `?refresh=1`.

### `POST /api/chat`
Main SSE streaming endpoint for AI scans. Accepts:
```json
{
  "sessionId": "string",
  "message": "string",
  "sector": "string (optional)",
  "timeframes": ["1M", "3M", "6M", "1Y"],
  "filters": {
    "min_market_cap_cr": 1000,
    "min_promoter_holding": 50
  }
}
```

#### SSE Stream Events Emitted:
1. `session` — Session ID acknowledgment
2. `scraping` (`active: true`) — Triggers UI loading spinner
3. `agent-context` — RAG verification and detected symbols
4. `scraping` (`active: false`) — Signals completion of scraping
5. `stock-cards` — Structured Operator Picks and rejected table data
6. `market-data` — Counts of matched, pool, and rejected stocks
7. `token` (`{"text": "..."}`) — Live LLM analytical reasoning chunks
8. `stock-insights` — Extracted breakout upside % and per-stock thesis
9. `done` — Completion signal
10. `error` — Pipeline exception message (if any)

---

## 🛠 Troubleshooting

- **`Address already in use (Port 5001)`**: Run `lsof -ti:5001 | xargs kill -9` to free the port.
- **`OpenRouter 429 Rate Limit`**: Automatically handled by falling back to `openrouter/free`.
- **`Permission denied on venv/bin/activate`**: Always execute with `source venv/bin/activate`.
