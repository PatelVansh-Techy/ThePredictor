import { Bookmark, ExternalLink, Trash2 } from 'lucide-react';
import { useWatchlistStore } from '../../stores/watchlistStore.js';
import { formatCurrency, formatProgress } from '../../utils/formatters.js';

function chartUrl(symbol) {
  const normalized = String(symbol || '').split(/\s+/)[0].replace(/[^A-Z0-9.-]/gi, '');
  return `https://in.tradingview.com/symbols/NSE-${encodeURIComponent(normalized)}/`;
}

export default function Watchlist() {
  const items = useWatchlistStore((state) => state.items);
  const removeFromWatchlist = useWatchlistStore((state) => state.removeFromWatchlist);

  return (
    <section className="panel-section">
      <div className="section-label">
        <Bookmark size={14} className="text-amber-400" />
        <span>PORTFOLIO WATCHLIST {items.length > 0 ? `(${items.length})` : ''}</span>
      </div>
      <div className="watchlist-stack">
        {items.length === 0 ? (
          <div className="empty-line">
            <span>No stocks added to watchlist yet</span>
          </div>
        ) : (
          items.map((stock) => (
            <article className="watchlist-item" key={stock.symbol}>
              <div>
                <a
                  href={chartUrl(stock.symbol)}
                  target="_blank"
                  rel="noreferrer"
                  className="hover:text-amber-300 transition-colors inline-flex items-center gap-1"
                  title="View live chart on TradingView"
                >
                  <strong>{stock.symbol}</strong>
                  <ExternalLink size={10} className="text-zinc-500" />
                </a>
                <span className="text-cream-text font-semibold">{formatCurrency(stock.cmp)}</span>
              </div>
              <div className="mini-meter" title={`Proximity: ${formatProgress(stock.progress)}%`}>
                <div style={{ width: `${formatProgress(stock.progress)}%` }} />
              </div>
              <div className="flex justify-between items-center text-[10px] text-zinc-400">
                <span>{stock.distance || 'Price level set'}</span>
                <span>{stock.timeframe || 'Breakout'}</span>
              </div>
              <button
                type="button"
                onClick={() => removeFromWatchlist(stock.symbol)}
                title={`Remove ${stock.symbol} from Watchlist`}
              >
                <Trash2 size={13} />
              </button>
            </article>
          ))
        )}
      </div>
    </section>
  );
}
