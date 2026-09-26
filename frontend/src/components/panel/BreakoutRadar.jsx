import { RadioTower, Sparkles } from 'lucide-react';
import { useChatStore } from '../../stores/chatStore.js';
import { formatProgress } from '../../utils/formatters.js';

export default function BreakoutRadar() {
  const activeStocks = useChatStore((state) => state.activeStocks);
  const sorted = [...activeStocks]
    .sort((a, b) => (a.distanceAway ?? 99) - (b.distanceAway ?? 99))
    .slice(0, 6);

  return (
    <section className="panel-section">
      <div className="section-label">
        <RadioTower size={14} className="text-amber-400" />
        <span>BREAKOUT PROXIMITY TRACKER</span>
      </div>
      <div className="radar-stack">
        {sorted.length === 0 ? (
          <div className="empty-line">
            <RadioTower size={14} className="text-amber-400/50" />
            <span>Awaiting breakout scan results</span>
          </div>
        ) : (
          sorted.map((stock) => {
            const prog = formatProgress(stock.progress);
            return (
              <article className="radar-item" key={stock.id}>
                <div>
                  <div className="flex items-center gap-1.5">
                    <strong>{stock.symbol}</strong>
                    {prog >= 95 && (
                      <Sparkles size={11} className="text-amber-300" title="Within 5% of 52-week high — breakout imminent" />
                    )}
                  </div>
                  <span className="text-amber-300 font-semibold">{prog.toFixed(1)}%</span>
                </div>
                <div className="mini-meter" title={`${stock.distance} away from 52W high`}>
                  <div style={{ width: `${prog}%` }} />
                </div>
                <div className="flex justify-between items-center text-[10px] text-zinc-400">
                  <span>{stock.distance || 'Near 52-Week High'}</span>
                  <span>{stock.timeframe || 'Breakout'}</span>
                </div>
              </article>
            );
          })
        )}
      </div>
    </section>
  );
}
