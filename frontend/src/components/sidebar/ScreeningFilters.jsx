import { useFilterStore } from '../../stores/filterStore.js';

function MarketCapRow({ rule, enabled, onToggle, onChange }) {
  const low = Math.round(rule.target * (1 - (rule.tolerancePct || 0) / 100));
  const high = Math.round(rule.target * (1 + (rule.tolerancePct || 0) / 100));

  return (
    <label className={`screening-row screening-row-wide ${enabled ? 'is-active' : ''}`}>
      <input type="checkbox" checked={enabled} onChange={onToggle} />
      <span className="screening-label">Target Market Cap (₹ Cr)</span>
      <input
        className="screening-input"
        type="number"
        min="0"
        step="50"
        value={rule.target}
        disabled={!enabled}
        onChange={(event) => onChange('target', event.target.value)}
      />
      <span className="screening-min-prefix">±%</span>
      <input
        className="screening-input screening-input-narrow"
        type="number"
        min="0"
        max="90"
        step="5"
        value={rule.tolerancePct}
        disabled={!enabled}
        onChange={(event) => onChange('tolerancePct', event.target.value)}
      />
      {enabled && rule.tolerancePct > 0 && (
        <span className="screening-range-hint">
          {low}–{high} Cr
        </span>
      )}
    </label>
  );
}

export default function ScreeningFilters() {
  const screening = useFilterStore((state) => state.screening);
  const toggleScreening = useFilterStore((state) => state.toggleScreening);
  const setScreeningValue = useFilterStore((state) => state.setScreeningValue);

  return (
    <section className="sidebar-section">
      <div className="section-label">FUNDAMENTAL SCREENING (SCREENER.IN)</div>
      <p className="screening-hint">
        Set a target market cap with tolerance band (e.g. ₹100 Cr ±50% → ₹50–150 Cr). Only stocks matching these criteria are displayed.
      </p>
      <div className="screening-list">
        <MarketCapRow
          rule={screening.marketCap}
          enabled={screening.marketCap.enabled}
          onToggle={() => toggleScreening('marketCap')}
          onChange={(field, value) => setScreeningValue('marketCap', field, value)}
        />

        {['promoter', 'fii', 'dii'].map((key) => {
          const rule = screening[key];
          return (
            <label className={`screening-row ${rule.enabled ? 'is-active' : ''}`} key={key}>
              <input type="checkbox" checked={rule.enabled} onChange={() => toggleScreening(key)} />
              <span className="screening-label">{rule.label}</span>
              <span className="screening-min-prefix">&gt;=</span>
              <input
                className="screening-input"
                type="number"
                min="0"
                step="0.5"
                value={rule.min}
                disabled={!rule.enabled}
                onChange={(event) => setScreeningValue(key, 'min', event.target.value)}
              />
            </label>
          );
        })}
      </div>
    </section>
  );
}
