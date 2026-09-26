# OPERATOR — Frontend Application

React 18 + Vite client for the **OPERATOR** AI Indian Equity Screener. Built with a Private Wealth Terminal aesthetic featuring bespoke Gold & Cream design tokens, glassmorphism, Dark/Light theme toggling, and real-time Server-Sent Events (SSE) streaming.

---

## 🎨 Design System & Aesthetics

- **Luxury Palette**: Pure Gold (`#D4AF37`), Antique Gold (`#AA820A`), Cream (`#FFFDD0`), Obsidian Dark (`#0A0A0C`), and Pure Paper Light (`#FDFDFB`).
- **Theme Support**: Seamless Dark/Light mode switching toggled via the header and persisted to `localStorage`.
- **Components**:
  - `Header.jsx` — Real-time market pulse ticker (Nifty 50, Sensex) polling every 15s.
  - `ChatArea.jsx` — Real-time token streaming with animated typing indicators and suggestion chips.
  - `StockCard.jsx` & `OperatorPick.jsx` — High-conviction cards with breakout metrics, valuation, and Screener links.
  - `RejectedStocksTable.jsx` — Collapsible audit table showing reasons for candidate disqualification.
  - `BreakoutRadar.jsx` — Live proximity tracker showing distance to 52-week highs.
  - `Watchlist.jsx` — Local portfolio tracking with one-click symbol management.

---

## 🚀 Running Locally

```bash
# Install dependencies
npm install

# Start Vite dev server (runs at http://localhost:5173)
npm run dev

# Build for production
npm run build
```

---

## ⚙️ Environment Configuration (`.env`)

```env
# Backend API Base URL
VITE_API_URL=http://localhost:5001
```

---

## 📦 Reactive State Stores (`src/stores/`)

- **`chatStore.js`**: Manages conversational message history, active streaming state, session tokens, and raw events.
- **`filterStore.js`**: Controls selected sector, breakout timeframes (1M, 3M, 6M, 1Y), and fundamental screening thresholds.
- **`themeStore.js`**: Manages Dark/Light mode state and DOM `data-theme` attribute.
- **`watchlistStore.js`**: Persists pinned stock tickers across sessions.
