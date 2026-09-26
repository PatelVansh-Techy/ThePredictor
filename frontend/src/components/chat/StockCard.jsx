import { motion } from 'framer-motion';
import { Check, ExternalLink, Plus, Sparkles, Star, Target, TrendingUp } from 'lucide-react';
import { useWatchlistStore } from '../../stores/watchlistStore.js';
import { formatCurrency, formatProgress } from '../../utils/formatters.js';

function labelFor(stock) {
  if (stock.status === 'rejected') return 'DID NOT QUALIFY';
  if (stock.conviction === 'high') return 'TOP CONVICTION PICK';
  if (stock.conviction === 'mid') return 'ACTIVE MONITORING';
  return 'ON RADAR';
}

function screenerUrl(symbol, explicit) {
  if (explicit) return explicit;
  const normalized = String(symbol || '').trim().toUpperCase().replace(/[^A-Z0-9&]/g, '');
  return `https://www.screener.in/company/${encodeURIComponent(normalized)}/`;
}

function chartUrl(symbol) {
  const normalized = String(symbol || '').split(/\s+/)[0].replace(/[^A-Z0-9.-]/gi, '');
  return `https://in.tradingview.com/symbols/NSE-${encodeURIComponent(normalized)}/`;
}

export default function StockCard({ stock, index = 0 }) {
  const addToWatchlist = useWatchlistStore((state) => state.addToWatchlist);
  const watchlist = useWatchlistStore((state) => state.items);
  const inWatchlist = watchlist.some((item) => item.symbol === stock.symbol);
  const progress = formatProgress(stock.progress);
  const isRejected = stock.status === 'rejected';
  const isHighConviction = stock.conviction === 'high';
  const targetPct = stock.breakoutTargetPct;
  const potentialPct = stock.breakoutPotentialPct;
  const showBreakoutMetrics =
    !isRejected && (targetPct != null || potentialPct != null || stock.agentReasons?.length > 0);

  return (
    <motion.article
      className={`stock-card conviction-${stock.conviction} ${isRejected ? 'is-rejected' : ''}`}
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay: Math.min(index * 0.07, 0.4), ease: [0.16, 1, 0.3, 1] }}
    >
      <div className="stock-card-top">
        <span className="conviction-badge">
          {isHighConviction && <Sparkles size={11} className="mr-1 text-amber-300" />}
          {labelFor(stock)}
        </span>
        <span className="timeframe-tag">{isRejected ? 'SCREENER.IN' : stock.timeframe}</span>
      </div>

      <div className="stock-title-row">
        <div>
          <h3>{stock.symbol}</h3>
          <p>{stock.name}</p>
        </div>
        <strong>{formatCurrency(stock.cmp)}</strong>
      </div>

      {showBreakoutMetrics && (
        <div className="breakout-potential-row">
          <div className="potential-chip">
            <Target size={14} className="text-amber-400" />
            <span>Distance to 52-Week Breakout</span>
            <strong>{targetPct != null ? `${targetPct.toFixed(1)}%` : '—'}</strong>
          </div>
          <div className="potential-chip is-highlight">
            <TrendingUp size={14} className="text-amber-300" />
            <span>Projected Upside Potential</span>
            <strong>{potentialPct != null ? `+${potentialPct.toFixed(1)}%` : '—'}</strong>
          </div>
        </div>
      )}

      {!isRejected && (
        <>
          <div className="breakout-meter" title={`Proximity to 52W High: ${progress.toFixed(1)}%`}>
            <div className="meter-fill" style={{ width: `${progress}%` }} />
          </div>
          <div className="breakout-meta">
            <span className="text-amber-300 font-semibold">{progress.toFixed(1)}% to 52W high</span>
            <span>Breakout Trigger Price: {formatCurrency(stock.breakout)}</span>
            <span>{stock.distance}</span>
          </div>
        </>
      )}

      <div className="breakout-meta fundamentals-row">
        {stock.promoter && <span>Promoter: <strong>{stock.promoter}</strong></span>}
        {stock.fii && <span>FII: <strong>{stock.fii}</strong></span>}
        {stock.dii && <span>DII: <strong>{stock.dii}</strong></span>}
        {stock.marketCap && <span>Cap: <strong>{stock.marketCap}</strong></span>}
      </div>

      {stock.agentReasons?.length > 0 && (
        <div className="agent-reasons">
          <div className="agent-reasons-title">
            ✦ Why This Stock Was Selected
          </div>
          <ul>
            {stock.agentReasons.map((reason, i) => (
              <li key={i}>{reason}</li>
            ))}
          </ul>
        </div>
      )}

      {stock.agentThesis && (
        <p className="stock-summary agent-thesis">{stock.agentThesis}</p>
      )}

      {!stock.agentReasons?.length && stock.summary && (
        <p className="stock-summary">{stock.summary}</p>
      )}

      <div className="stock-actions">
        <div className="rating">
          <Star size={12} fill="currentColor" />
          <span>{stock.rating ? `${stock.rating}/5 Setup Quality` : 'Institutional Grade'}</span>
        </div>
        <button
          type="button"
          onClick={() => addToWatchlist(stock)}
          disabled={inWatchlist}
          title={inWatchlist ? 'Already tracking this stock' : 'Add to your live Watchlist'}
        >
          {inWatchlist ? (
            <>
              <Check size={13} className="text-emerald-400" />
              TRACKED
            </>
          ) : (
            <>
              <Plus size={13} />
              TRACK
            </>
          )}
        </button>
        <button
          type="button"
          onClick={() => window.open(screenerUrl(stock.symbol, stock.screenerUrl), '_blank', 'noopener,noreferrer')}
          title="View detailed financials on Screener.in"
        >
          <ExternalLink size={12} />
          FUNDAMENTALS
        </button>
        <button
          type="button"
          onClick={() => window.open(chartUrl(stock.symbol), '_blank', 'noopener,noreferrer')}
          title="Open live technical chart on TradingView"
        >
          <ExternalLink size={12} />
          CHART
        </button>
      </div>
    </motion.article>
  );
}
