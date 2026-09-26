import { TIMEFRAMES, useFilterStore } from '../../stores/filterStore.js';

export default function TimeframeFilter() {
  const selectedTimeframes = useFilterStore((state) => state.selectedTimeframes);
  const toggleTimeframe = useFilterStore((state) => state.toggleTimeframe);

  return (
    <section className="sidebar-section">
      <div className="section-label">BREAKOUT TIMEFRAME</div>
      <div className="segmented-control">
        {TIMEFRAMES.map((timeframe) => (
          <button
            className={selectedTimeframes.includes(timeframe) ? 'segment is-active' : 'segment'}
            key={timeframe}
            type="button"
            onClick={() => toggleTimeframe(timeframe)}
          >
            {timeframe}
          </button>
        ))}
      </div>
    </section>
  );
}
