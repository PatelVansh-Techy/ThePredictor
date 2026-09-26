# OPERATOR — AI Indian Stock Screener & Breakout Intelligence Platform

> **Institutional-grade Indian equity screening terminal combining real-time web scraping, multi-timeframe technical breakout analysis, and anti-hallucination LLM reasoning.**

---

## 📑 Table of Contents

1. [Executive Overview](#-executive-overview)
2. [What This Project Is & What It Does](#-what-this-project-is--what-it-does)
3. [Core Capabilities & Features](#-core-capabilities--features)
4. [Full Technology Stack](#-full-technology-stack)
5. [End-to-End System Architecture](#-end-to-end-system-architecture)
6. [Lifecycle: What Is Triggered, When, and Data Origins](#-lifecycle-what-is-triggered-when-and-data-origins)
7. [In-Depth Data Pipelines](#-in-depth-data-pipelines)
8. [Complete Project & Directory Structure](#-complete-project--directory-structure)
9. [API & Streaming Event Specification](#-api--streaming-event-specification)
10. [Environment Variables & Configuration](#-environment-variables--configuration)
11. [Installation & Local Setup](#-installation--local-setup)
12. [Troubleshooting & Gotchas](#-troubleshooting--gotchas)

---

## 🏛 Executive Overview

Traditional equity screeners suffer from a fundamental divide:
- **Legacy Screener Portals** provide tabular data and static filters, but lack conversational intelligence, qualitative thesis generation, and automated synthesis.
- **Generic Large Language Models (LLMs)** offer fluid reasoning, but hallucinate stock prices, invent fake P/L numbers, and cannot access real-time intraday order-book or technical levels.

**OPERATOR (AI Stockbaba)** bridges this divide. It is a full-stack, institutional-grade equity research terminal tailored for the **National Stock Exchange of India (NSE)** and **Bombay Stock Exchange (BSE)**. It couples:
1. **Deterministic Web Scraping Pipelines** that pull live fundamental data directly from **Screener.in** and technical swing data from **Yahoo Finance**.
2. **Deterministic Filter Engines** that evaluate hard quantitative gates (Market Cap, Promoter Holding, Debt/Equity, ROCE, 52-Week High Proximity).
3. **Anti-Hallucination Agent Framework** that injects verified mathematical facts into **GLM 5.2 (Zhipu AI)** via **OpenRouter**, enforcing a zero-hallucination constraint.
4. **Private Wealth Luxury Interface** built with React 18, Vite, custom Gold & Cream design tokens, glassmorphism, Dark/Light modes, and Server-Sent Events (SSE) streaming.

---

## 🎯 What This Project Is & What It Does

OPERATOR is an interactive AI private wealth terminal. Users can ask conversational questions in plain English (e.g., *"Find large-cap EV stocks near 52-week highs with promoter holding over 60%"* or *"Analyze Tata Group breakout candidates"*), or use granular UI filter sliders.

### The System:
1. **Parses User Intent & RAG Topics**: Detects corporate conglomerates (Tata, Reliance, Adani, Birla, HDFC), thematic baskets (EV, Defence, Power Whales, Pharma, Banking), specific ticker symbols, and numerical thresholds.
2. **Screens Candidate Pool**: Selects candidates from an internal universe of 2,000+ Indian equities.
3. **Executes Live Two-Stage Data Scraping**:
   - **Stage 1 (Fundamentals)**: Concurrently scrapes `https://www.screener.in/company/<SYMBOL>/` for live financial ratios, quarterly sales, promoter stake, FII/DII trends, and balance sheet metrics.
   - **Stage 2 (Technicals)**: For stocks passing fundamental criteria, scrapes live Yahoo Finance market quotes, 52-week highs/lows, and swing resistance levels across 1M, 3M, 6M, and 1Y horizons.
4. **Ranks & Generates Operator Picks**: Isolates top-conviction picks (max 2 for deep-dive cards) and logs disqualified candidates with transparent rejection reasons into a structured table.
5. **Streams Institutional Synthesis**: Delivers token-by-token reasoning via SSE, calculating breakout upside percentages and institutional investment theses.

---

## ⚡ Core Capabilities & Features

| Capability | Description |
|---|---|
| **Multi-Timeframe Breakout Radar** | Detects price consolidation near resistance levels across 1-Month, 3-Month, 6-Month, and 1-Year horizons, tracking percentage distance to breakout. |
| **Live Screener.in Scraping** | Pulls live metrics without relying on stale third-party CSVs: CMP, Market Cap (Cr), P/E, ROCE, ROE, Debt to Equity, Promoter Holding %, FII/DII institutional trends. |
| **Real-Time Market Pulse** | Live header telemetry tracking Nifty 50 (`^NSEI`), Sensex (`^BSESN`), Bank Nifty, and India VIX, automatically polling every 15 seconds with market status detection (IST). |
| **Anti-Hallucination Guardrails** | LLM is fed a structured `VERIFIED_FACTS_JSON` payload. The model is forbidden from inventing financial figures; any missing metric is explicitly marked *"Data not available"*. |
| **Corporate Group & Thematic RAG** | Native recognition of Indian business groups (Tata, Adani, Birla, Reliance, HDFC) and high-momentum themes (Defence, Green Energy, Power, EV, Railways). |
| **Interactive Rejection Audit** | Complete transparency: candidate stocks that fail screening are displayed in a collapsible audit table showing the exact criterion that triggered rejection. |
| **Portfolio Watchlist** | Local client-side watchlist persistence with one-click tracking, breakout radar proximity indicators, and direct links to live exchange sheets. |
| **Luxury Private Wealth Terminal UX** | Bespoke Gold (`#D4AF37`) & Cream (`#FFFDD0` / `#0D0D0E`) aesthetic, glassmorphism, responsive drawer panels, micro-animations, and full Dark/Light theme toggle. |

---

## 🛠 Full Technology Stack

### Frontend Architecture
- **Framework**: React 18 (Functional Components, Hooks)
- **Bundler & Tooling**: Vite 5
- **Styling Engine**: Vanilla CSS with Design System Tokens (CSS custom properties, glassmorphism layers, dark/light theme attributes)
- **Streaming Client**: `@microsoft/fetch-event-source` (handles POST requests returning `text/event-stream` with auto-reconnect and cancellation)
- **State Management**: Modular reactive stores:
  - `chatStore.js` — Messages, streaming status, session tokens, error states
  - `filterStore.js` — Active sector, breakout timeframes, fundamental screening parameters
  - `themeStore.js` — Dark/Light theme mode persisted to `localStorage`
  - `watchlistStore.js` — Saved portfolio ticker symbols with `localStorage` sync
- **Icons**: `lucide-react`

### Backend Architecture
- **Language & Runtime**: Python 3.11+
- **Web Framework**: Flask 3.x (Application Factory pattern, modular Blueprints)
- **WSGI / Server**: Werkzeug Development Server / Gunicorn (Production)
- **CORS**: `Flask-CORS` (configured for frontend origins)
- **Concurrency**: `concurrent.futures.ThreadPoolExecutor` for parallel web scraping
- **Environment**: `python-dotenv`

### AI & LLM Engine
- **Gateway**: OpenRouter API (`https://openrouter.ai/api/v1/chat/completions`)
- **Primary Model**: `z-ai/glm-5.2:free` (Zhipu AI GLM 5.2 — 1M context window Mixture-of-Experts reasoning model)
- **Failover Model**: `openrouter/free` (Automatic zero-downtime fallback when the primary model encounters upstream 429 rate limits)
- **Streaming Protocol**: Server-Sent Events (`text/event-stream`) with event-driven JSON payloads

### Web Scrapers & Telemetry
- **Screener.in Scraper**: `requests` + `BeautifulSoup4` with custom User-Agent rotations, extracting live key ratios, quarterly financial tables, and shareholding patterns.
- **Yahoo Finance Scraper**: Direct JSON chart & quote query v8 endpoints (`query1.finance.yahoo.com`) for real-time prices, 52W high/low, and volume data.
- **Market Pulse Engine**: Background poller tracking Indian indices with TTL-based memory caching.

### Persistence & Storage
- **Session & Memory**: In-memory session store with TTL eviction (`session_service.py`).
- **Database (Optional)**: MongoDB integration via `pymongo` for persistent multi-turn session storage and audit logs.

---

## 📐 End-to-End System Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend (React 18 + Vite)"]
        UI["Private Wealth Terminal UI"]
        Header["Header (Live Market Pulse Poller)"]
        Chat["Chat Area (SSE Stream Consumer)"]
        Stores["State Stores (Filter, Chat, Theme, Watchlist)"]
    end

    subgraph API_Gateway["Flask Backend (:5001)"]
        BP_Market["/api/market/pulse"]
        BP_Chat["/api/chat (SSE Stream)"]
        BP_Health["/api/health"]
    end

    subgraph Scrapers["Data Extraction & Scraping Engine"]
        YF_Indices["Yahoo Finance Indices Scraper (^NSEI, ^BSESN)"]
        Screener_Scraper["Screener.in Scraper (Live HTML Parsing)"]
        YF_Stocks["Yahoo Finance Breakout Scraper (Quotes, 52W Highs)"]
    end

    subgraph Intelligence["Agent & Filtering Core"]
        Intent["Intent & Thematic RAG Parser"]
        Screening["Deterministic Screener.in Filter Evaluator"]
        Breakout["Multi-Timeframe Breakout Calculator"]
        Facts["Verified Facts Matrix Builder"]
    end

    subgraph AI_Provider["OpenRouter AI Gateway"]
        GLM["Primary: z-ai/glm-5.2:free"]
        Fallback["Failover: openrouter/free"]
    end

    Header -->|GET every 15s| BP_Market
    BP_Market --> YF_Indices
    UI -->|POST User Query + Filters| BP_Chat

    BP_Chat --> Intent
    Intent --> Screener_Scraper
    Screener_Scraper --> Screening

    Screening -->|Failed Candidates| RejectedTable["Rejected Stocks Table"]
    Screening -->|Passed Candidates| YF_Stocks

    YF_Stocks --> Breakout
    Breakout --> Facts
    Facts --> GLM
    GLM -.->|429 Rate Limit| Fallback

    GLM -->|SSE Token Stream| Chat
    Fallback -->|SSE Token Stream| Chat
    RejectedTable --> UI
    Facts -->|Stock Cards & Radar Payload| UI
```

---

## 🔄 Lifecycle: What Is Triggered, When, and Data Origins

Here is the exact chronological sequence of every operation in the platform:

```
+---------------------------------------------------------------------------------------------------------+
|                                    1. APPLICATION INITIALIZATION                                        |
+---------------------------------------------------------------------------------------------------------+
  [User Opens Browser] -> Loads http://localhost:5173/
      |
      +---> themeStore initializes: Checks localStorage('theme') or OS preference -> sets data-theme
      |
      +---> Header.jsx mounts: Fires GET /api/market/pulse
                |
                +---> Backend app/routes/market.py calls app.scrapers.market_indices
                |         |
                |         +---> Queries Yahoo Finance chart API for ^NSEI (Nifty) and ^BSESN (Sensex)
                |         +---> Evaluates Asia/Kolkata clock (9:15 AM - 3:30 PM weekdays = MARKET LIVE)
                |         +---> Returns { updatedAt, market: { status }, indices: { nifty50, sensex } }
                |
                +---> Header renders glowing status pill & live index tickers. Polling repeats every 15s.

+---------------------------------------------------------------------------------------------------------+
|                                       2. USER QUERY & FILTER TRIGGER                                    |
+---------------------------------------------------------------------------------------------------------+
  [User Types Query OR Adjusts Filters]
      |
      +---> User adjusts Sidebar filters: Min Market Cap (e.g. 5,000 Cr), Min Promoter (e.g. 50%), Sector.
      +---> User enters prompt: "Scan for EV breakout stocks near 52-week high"
      +---> InputBar.jsx submits:
                |
                +---> filterStore composes payload: { sessionId, message, sector, timeframes, filters }
                +---> api.js invokes fetchEventSource('http://localhost:5001/api/chat', { method: 'POST' })

+---------------------------------------------------------------------------------------------------------+
|                                      3. BACKEND INGESTION & INTENT RAG                                  |
+---------------------------------------------------------------------------------------------------------+
  [Flask Route app/routes/chat.py Receives Request]
      |
      +---> Emits SSE event: {"event": "session", "sessionId": "..."}
      +---> Emits SSE event: {"event": "scraping", "active": true} -> (UI displays gold scraping spinner)
      |
      +---> app.services.intent_service.build_intent parses:
                |
                +---> Checks corporate_groups.py: Matches "Tata", "Adani", "Reliance", etc.
                +---> Checks stock_themes.py: Matches thematic keywords ("EV", "Defence", "Power", etc.)
                +---> Checks stock_universe.py: Identifies if specific symbols were typed directly.
                +---> Merges UI sliders with query text overrides -> Generates scan_intent.
      |
      +---> app.services.agent_context_service.build_agent_context:
                |
                +---> Recalls session memory (previous queries, past sectors, past stocks).
                +---> Runs RAG retrieval on corporate groups & verified symbols.
                +---> Emits SSE event: {"event": "agent-context", "trace": {...}, "verifiedSymbols": [...]}

+---------------------------------------------------------------------------------------------------------+
|                               4. TWO-STAGE DATA PIPELINE (LIVE SCRAPING)                                |
+---------------------------------------------------------------------------------------------------------+
  [app.services.scraper_service.scrape_market_data]
      |
      +---> Stage 1: Screener.in Live Fundamental Screening
      |         |
      |         +---> Candidate pool selected from 2,000+ stock universe based on sector & RAG symbols.
      |         +---> ThreadPoolExecutor(max_workers=3) spawns parallel HTTP requests:
      |         |         GET https://www.screener.in/company/<SYMBOL>/
      |         +---> BeautifulSoup extracts: CMP, Market Cap, Promoter %, FII %, DII %, P/E, ROCE, D/E.
      |         +---> evaluate_screening() checks candidates against numerical filter thresholds:
      |                   * IF FAILED: Stored in rejected[] with exact reason (e.g. "promoter_holding_too_low")
      |                   * IF PASSED: Retained in passed_with_pages[] with full financial context.
      |
      +---> Stage 2: Yahoo Finance Technical Breakout Enrichment (Passed Candidates Only)
                |
                +---> Queries query1.finance.yahoo.com for live quote and historical chart data.
                +---> Calculates: 52-Week High/Low, Day Volume vs 20-Day Avg Volume, Change %.
                +---> Evaluates swing breakout proximity across requested timeframes (1M, 3M, 6M, 1Y).
                +---> Computes distance_away percentage: ((52W_High - CMP) / 52W_High) * 100.

+---------------------------------------------------------------------------------------------------------+
|                                5. PAYLOAD COMPILATION & UI SYNCHRONIZATION                              |
+---------------------------------------------------------------------------------------------------------+
  [app.services.response_builder.build_stock_cards_payload]
      |
      +---> Ranks candidates by breakout proximity & market cap tier.
      +---> Isolates top candidates as OPERATOR PICKS (max 2 for deep-dive cards).
      +---> Emits SSE event: {"event": "scraping", "active": false}
      +---> Emits SSE event: {"event": "stock-cards", "matched": [...], "rejected": [...]}
      +---> Emits SSE event: {"event": "market-data", "stocks": 2, "poolCount": 18, "rejected": 16}
      |
      +---> UI instantly renders:
                * OperatorPick.jsx & StockCard.jsx (Gold glowing cards with live financial metrics)
                * RejectedStocksTable.jsx (Auditable list of stocks that did not meet criteria)
                * BreakoutRadar.jsx (Visual proximity dials to 52-week breakout levels)

+---------------------------------------------------------------------------------------------------------+
|                                6. AI REASONING & SSE TOKEN STREAMING                                    |
+---------------------------------------------------------------------------------------------------------+
  [app.services.openrouter_service.stream_ai_response]
      |
      +---> Constructs Master System Prompt with VERIFIED_FACTS_JSON & Screener.in financial extract.
      +---> Dispatches streaming request to OpenRouter:
                * Primary Model: z-ai/glm-5.2:free
                * Failover: If HTTP 429 / 5xx encountered -> Seamlessly falls back to openrouter/free
      |
      +---> Streams token chunks to client: data: {"text": "T"} -> {"text": "ATA"} -> ...
      +---> Frontend ChatArea.jsx appends tokens to active message bubble with typing animation.
      |
      +---> Stream completes:
                +---> enrich_cards_with_agent_thesis() extracts upside % and per-stock thesis.
                +---> Emits SSE event: {"event": "stock-insights", "insights": {...}}
                +---> Emits SSE event: {"done": true}
                +---> Session history saved to memory & MongoDB (if active).
```

---

## 🌊 In-Depth Data Pipelines

### Pipeline 1: Live Market Pulse & Benchmark Indices
- **Trigger**: Mounted in `Header.jsx`, polls every 15 seconds via `GET /api/market/pulse`.
- **Source**: Yahoo Finance v8 chart API:
  - Nifty 50: `https://query1.finance.yahoo.com/v8/finance/chart/%5ENSEI?interval=1d&range=1d`
  - Sensex: `https://query1.finance.yahoo.com/v8/finance/chart/%5EBSESN?interval=1d&range=1d`
- **Logic**:
  - Computes day change points and percentage: `((regularMarketPrice - previousClose) / previousClose) * 100`.
  - Determines if the Indian market is open using `zoneinfo.ZoneInfo("Asia/Kolkata")` (Monday–Friday, 9:15 AM to 3:30 PM IST).
  - Caches results for 15 seconds. If Yahoo returns `429 Too Many Requests`, falls back smoothly to cached or synthetic reference prices without crashing.

### Pipeline 2: Screener.in Live Fundamental Web Scraping
- **Trigger**: User initiates a scan via query or filter submission.
- **Source**: `https://www.screener.in/company/<SYMBOL>/`
- **Extraction Engine** (`app/scrapers/screener_in.py`):
  - Parses top ratios box: Current Price, Market Capitalization, P/E Ratio, Book Value, Dividend Yield, ROCE, ROE, Face Value.
  - Parses Shareholding Pattern table: Latest quarter Promoter stake %, FII stake %, DII stake %, Public stake %.
  - Parses Profit & Loss table: Trailing 12-month (TTM) Sales, Net Profit, and Operating Profit Margin (OPM %).
  - Parses Pros & Cons lists generated by Screener.
- **Screening Evaluation**:
  - `evaluate_screening()` tests each scraped metric against numerical filters (Min Market Cap, Min Promoter %, Max Debt-to-Equity, Min ROCE).
  - Stocks failing any condition are appended to `rejected` with an explicit reason tag (`market_cap_too_low`, `promoter_holding_too_low`, etc.).

### Pipeline 3: Yahoo Finance Technical Breakout Enrichment
- **Trigger**: Triggered strictly for stocks that **passed** Pipeline 2.
- **Source**: `https://query1.finance.yahoo.com/v8/finance/chart/<SYMBOL>.NS`
- **Metrics Extracted**:
  - 52-Week High and 52-Week Low.
  - Real-time Volume and 20-Day Average Volume.
  - Multi-Timeframe Highs (1M, 3M, 6M, 1Y).
- **Breakout Computation**:
  - Distance to Breakout: `((52W_High - CMP) / 52W_High) * 100`
  - Threshold Gate: Marked as `near_breakout: true` if distance is between `-2.0%` (just broke out) and `+8.0%` (approaching resistance).

### Pipeline 4: Agent Verification & Zero-Hallucination Prompt Injection
- **Source**: Synthesized output of Pipelines 2 & 3.
- **Mechanism**:
  - Prepares `VERIFIED_FACTS_JSON`:
    ```json
    [
      {
        "symbol": "TATAMOTORS",
        "market_cap_cr": 342150.0,
        "promoter_pct": 46.4,
        "cmp": 985.4,
        "week_52_high": 1065.6,
        "distance_to_52w_high_pct": 7.5
      }
    ]
    ```
  - Formats raw financial summaries into `screener_context`.
  - System prompt enforces:
    1. Reply as an institutional analyst.
    2. Quote verified figures only.
    3. Maximum 2 Operator Picks discussed in depth.
    4. If any ratio is absent, state *"Data not available"* rather than guessing.

---

## 📂 Complete Project & Directory Structure

```text
Ai-stockbaba/
├── README.md                           # Master Project Documentation (This File)
├── TODO.md                             # Backlog, enhancements, and roadmap
│
├── backend/                            # Flask Python Backend Server
│   ├── app.py                          # Application Entrypoint (Runs Flask on port 5001)
│   ├── requirements.txt                # Python Dependencies (Flask, requests, bs4, etc.)
│   ├── .env.example                    # Sample backend environment configuration
│   ├── README.md                       # Backend specific documentation
│   │
│   └── app/                            # Core Backend Application Package
│       ├── __init__.py                 # Flask App Factory (Blueprints, CORS, Config)
│       ├── config.py                   # Pydantic/Environment Settings Loader
│       │
│       ├── routes/                     # HTTP and SSE Endpoints
│       │   ├── chat.py                 # POST /api/chat — SSE streaming orchestrator
│       │   ├── market.py               # GET /api/market/pulse — Real-time index telemetry
│       │   └── health.py               # GET /api/health — System diagnostics & integrations
│       │
│       ├── services/                   # Business Logic & Orchestration
│       │   ├── scraper_service.py      # Two-stage scraping coordinator (Screener + Yahoo)
│       │   ├── intent_service.py       # Query intent, sector, and filter parser
│       │   ├── screening_filters.py    # Hard quantitative filter evaluators
│       │   ├── openrouter_service.py   # LLM streaming client with automatic failover
│       │   ├── response_builder.py     # Constructs verified facts, cards, and rejection tables
│       │   ├── agent_context_service.py# Session memory & RAG retrieval context
│       │   ├── agent_conversation_service.py # Follow-up query detection & conversational intros
│       │   ├── rag_service.py          # Thematic symbol lookups & keyword matching
│       │   ├── session_service.py      # In-memory session store with TTL cleanup
│       │   ├── mongo_service.py        # Optional MongoDB session persistence
│       │   └── scan_logger.py          # Formatted CLI scan summary reporting
│       │
│       ├── scrapers/                   # Web Scraping Implementations
│       │   ├── screener_in.py          # Screener.in live HTML scraping & parsing
│       │   ├── yahoo_finance.py        # Yahoo Finance quote & chart endpoint scraper
│       │   └── market_indices.py       # Nifty 50 / Sensex pulse scraper
│       │
│       ├── prompts/                    # AI System Prompts
│       │   └── system_prompt.py        # Master Institutional Stock Screener System Prompt
│       │
│       ├── data/                       # Static Stock Datasets & Mappings
│       │   ├── stock_universe.py       # 2,000+ NSE stock universe with sectors & tiers
│       │   ├── stock_themes.py         # EV, Defence, Power, Green Energy thematic mappings
│       │   └── corporate_groups.py     # Tata, Adani, Reliance, Birla corporate mappings
│       │
│       └── utils/                      # Helper Utilities
│           ├── sse.py                  # SSE event formatting helper
│           ├── validator.py            # Chat request schema validation
│           └── text_sanitize.py        # LLM text clean-up & markdown sanitization
│
└── frontend/                           # React 18 + Vite Frontend Application
    ├── index.html                      # HTML5 Shell with SEO meta tags & fonts
    ├── vite.config.js                  # Vite configuration & dev server setup
    ├── package.json                    # Frontend dependencies & scripts
    │
    └── src/                            # React Application Source
        ├── App.jsx                     # Root UI Layout (Header, Sidebar, Chat, Panels)
        ├── main.jsx                    # React Virtual DOM Entrypoint
        │
        ├── components/                 # UI Component Library
        │   ├── layout/
        │   │   ├── Header.jsx          # Top Navigation, Pulse Barometer, Theme Toggle
        │   │   └── Sidebar.jsx         # Collapsible Left Filter Drawer
        │   │
        │   ├── chat/
        │   │   ├── ChatArea.jsx        # Conversational Message Stream & Scroll Area
        │   │   ├── InputBar.jsx        # User Prompt Input with action triggers
        │   │   ├── MessageBubble.jsx   # Formatted AI & User message bubbles
        │   │   ├── StockCard.jsx       # Gold/Cream Card for qualified stock picks
        │   │   ├── OperatorPick.jsx    # Hero card highlight for top conviction pick
        │   │   ├── RejectedStocksTable.jsx # Collapsible audit table of disqualified stocks
        │   │   └── LoadingIndicator.jsx# Animated gold status pill for active scraping
        │   │
        │   ├── sidebar/
        │   │   ├── SectorPills.jsx     # NSE Sector filter buttons
        │   │   ├── TimeframeFilter.jsx # Breakout window toggles (1M, 3M, 6M, 1Y)
        │   │   ├── ScreeningFilters.jsx# Fundamental sliders (Mkt Cap, Promoter %)
        │   │   └── SessionHistory.jsx  # Past scan logs & query history
        │   │
        │   └── panel/
        │       ├── BreakoutRadar.jsx   # Visual proximity dials to 52-week highs
        │       ├── Watchlist.jsx       # Pinned portfolio tracker
        │       └── SessionMemory.jsx   # Active scan parameters & verification badges
        │
        ├── stores/                     # Reactive State Stores
        │   ├── chatStore.js            # Messages, streaming flags, session IDs
        │   ├── filterStore.js          # Active filters, sector picks, prompt templates
        │   ├── themeStore.js           # Dark/Light mode switcher with localStorage
        │   └── watchlistStore.js       # Pinned ticker symbols
        │
        ├── services/                   # Network & API Integration
        │   ├── api.js                  # Axios client & SSE fetchEventSource streaming
        │   └── session.js              # Session ID generation & localStorage caching
        │
        ├── styles/                     # Styling & Themes
        │   ├── index.css               # Global reset, typography, CSS variables
        │   ├── themes.css              # Gold & Cream luxury tokens (Dark & Light)
        │   └── components.css          # Glassmorphism, animations, cards, buttons
        │
        └── utils/                      # Helper Functions
            ├── formatters.js           # Currency (₹ Cr), percentage, date formatters
            └── parseStockData.js       # Extraction of stock symbols from raw LLM text
```

---

## 📡 API & Streaming Event Specification

### 1. `GET /api/health`
Diagnostics endpoint checking LLM connectivity, scrapers, and market clock.
```json
{
  "status": "ok",
  "provider": "openrouter",
  "model": "z-ai/glm-5.2:free",
  "fallbackModel": "openrouter/free",
  "apiKeyConfigured": true,
  "scraper": "screener-in+yahoo-finance",
  "storage": "in-memory-sessions",
  "market": {
    "status": "MARKET CLOSED",
    "timezone": "Asia/Kolkata"
  }
}
```

### 2. `GET /api/market/pulse`
Real-time index updates used by the top header bar. Supports `?refresh=1` to bypass cache.
```json
{
  "updatedAt": "2026-09-04T16:15:00Z",
  "market": { "status": "MARKET LIVE" },
  "indices": {
    "nifty50": { "price": 24850.3, "change": 112.4, "changePercent": 0.45 },
    "sensex": { "price": 81340.1, "change": 380.2, "changePercent": 0.47 },
    "bankNifty": { "price": 51200.0, "change": -45.0, "changePercent": -0.09 },
    "indiaVix": { "price": 13.2, "change": -0.4, "changePercent": -2.94 }
  }
}
```

### 3. `POST /api/chat` (Server-Sent Events)
Initiates an AI scan session. Request body:
```json
{
  "sessionId": "optional-uuid",
  "message": "Find breakout stocks in Auto sector with high promoter holding",
  "sector": "Auto & Auto Ancillaries",
  "timeframes": ["1M", "3M", "1Y"],
  "filters": {
    "min_market_cap_cr": 5000,
    "min_promoter_holding": 50
  }
}
```

#### Stream Event Lifecycle:
| Event Name | Format | Description |
|---|---|---|
| `session` | `{"event": "session", "sessionId": "..."}` | Emits or confirms the active session ID |
| `scraping` | `{"event": "scraping", "active": true}` | Triggers the animated gold scraping pill in the UI |
| `agent-context` | `{"event": "agent-context", "trace": {...}}` | Emits verified symbols & corporate group RAG metadata |
| `scraping` | `{"event": "scraping", "active": false}` | Concludes scraping animation |
| `stock-cards` | `{"event": "stock-cards", "matched": [...], ...}` | Delivers structured stock cards and Operator Picks |
| `market-data` | `{"event": "market-data", "stocks": 2, ...}` | Delivers pool, qualified, and rejected counts |
| `token` | `{"text": "..."}` | Streams token-by-token LLM analytical text |
| `stock-insights`| `{"event": "stock-insights", "insights": {...}}` | Delivers per-stock thesis and breakout upside estimates |
| `done` | `{"done": true}` | Signals successful conclusion of the stream |
| `error` | `{"error": "description"}` | Emitted if an unhandled pipeline error occurs |

---

## ⚙️ Environment Variables & Configuration

### Backend: `backend/app/.env`
```env
# OpenRouter API Key for LLM Inference
OPENROUTER_API_KEY=sk-or-v1-your-key-here

# AI Model Configuration
# Primary: Zhipu AI GLM 5.2 (1M context MoE model)
OPENROUTER_MODEL=z-ai/glm-5.2:free

# Failover: Auto-fallback model when primary hits rate limits
OPENROUTER_FALLBACK_MODEL=openrouter/free

OPENROUTER_HTTP_REFERER=http://localhost:5173
OPENROUTER_APP_NAME=AI Stockbaba
OPENROUTER_MAX_TOKENS=4096
OPENROUTER_TEMPERATURE=0.35

# Server Network Configuration
HOST=127.0.0.1
FLASK_PORT=5001
FLASK_DEBUG=true
CLIENT_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# Session & Memory
SESSION_TTL_MINUTES=60
MAX_HISTORY_TURNS=20

# Optional MongoDB Connection (falls back to memory if absent)
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=ai_stockbaba
MONGODB_SERVER_SELECTION_TIMEOUT_MS=2000

# Web Scraping Limits & Cache
SCRAPER_TIMEOUT_SECONDS=20
SCRAPER_CACHE_TTL_SECONDS=300
SCRAPER_MAX_CANDIDATES=18
```

### Frontend: `frontend/.env`
```env
# Backend API Base URL
VITE_API_URL=http://localhost:5001
```

---

## 🚀 Installation & Local Setup

### Prerequisites
- **Python**: 3.11 or higher
- **Node.js**: 18.x or higher & npm
- **Git**

---

### Step 1: Clone Repository
```bash
git clone <repository-url>
cd Ai-stockbaba
```

---

### Step 2: Set Up Backend Server

```bash
# 1. Navigate to backend directory
cd backend

# 2. Create Python virtual environment
python3 -m venv venv

# 3. Activate virtual environment (CRITICAL: must use source)
source venv/bin/activate

# 4. Upgrade pip and install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 5. Create .env file
cp .env.example app/.env
# Open app/.env and paste your OPENROUTER_API_KEY

# 6. Start backend Flask server
python app.py
```
> The backend will start on **`http://localhost:5001`**.  
> Test health: `curl http://localhost:5001/api/health`

---

### Step 3: Set Up Frontend Application

In a **new terminal tab/window**:

```bash
# 1. Navigate to frontend directory
cd frontend

# 2. Install Node dependencies
npm install

# 3. Start Vite development server
npm run dev
```
> The frontend will launch at **`http://localhost:5173`**.  
> Open your browser and navigate to `http://localhost:5173`.

---

## 🔍 Troubleshooting & Gotchas

### 1. Port 5001 Already in Use (`Address already in use`)
If starting the backend outputs `Port 5001 is in use by another program`:
```bash
# Find and terminate the process holding port 5001
lsof -ti:5001 | xargs kill -9
# Now restart
python app.py
```

### 2. Upstream AI Rate Limiting (`429 Client Error`)
OpenRouter's free tier for `z-ai/glm-5.2:free` can experience temporary upstream rate limits.
- **Built-in Solution**: The backend automatically catches 429 errors and falls back to `OPENROUTER_FALLBACK_MODEL=openrouter/free`.
- Ensure your `backend/app/.env` has `OPENROUTER_FALLBACK_MODEL=openrouter/free`.

### 3. Yahoo Finance 429 (`Too Many Requests`)
Yahoo Finance occasionally throttles high-frequency index requests.
- **Built-in Solution**: `market_indices.py` uses a 15-second cache and provides graceful synthetic fallbacks so the frontend market bar never shows broken UI.

### 4. Permission Denied on `venv/bin/activate`
Do not execute `venv/bin/activate` directly. Run with `source`:
```bash
source venv/bin/activate
```

---

## ⚖️ License & Disclaimer

**Disclaimer**: OPERATOR (AI Stockbaba) is an educational and analytical research tool. It does not provide SEBI-registered investment advice. Stock markets are subject to market risks; always conduct independent due diligence before making financial investments.
