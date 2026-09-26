import { Sparkles, Zap } from 'lucide-react';
import StockCard from './StockCard.jsx';

export default function OperatorPick({ stock, compact = false }) {
  if (!stock) {
    if (!compact) return null;
    return (
      <section className="panel-section operator-pick-empty">
        <div className="section-label">TOP PICK BY OPERATOR</div>
        <div className="empty-line">
          <Sparkles size={13} className="text-amber-400" />
          <span>Awaiting next high-conviction breakout signal</span>
        </div>
      </section>
    );
  }

  return (
    <section className={compact ? 'panel-section operator-pick-panel' : 'operator-pick-block'}>
      <div className="operator-pick-label">
        <Zap size={14} className="text-amber-400" />
        <span>OPERATOR&apos;S HIGHEST CONVICTION SELECTION</span>
      </div>
      {compact ? (
        <div className="compact-pick">
          <strong>{stock.symbol}</strong>
          <span>{stock.timeframe || 'Near 52-Week High'}</span>
          <p>{stock.summary || stock.agentThesis}</p>
        </div>
      ) : (
        <StockCard stock={{ ...stock, conviction: 'high' }} />
      )}
    </section>
  );
}
