import { Cpu, RotateCcw } from 'lucide-react';
import { useFilterStore } from '../../stores/filterStore.js';
import { useChatStore } from '../../stores/chatStore.js';

export default function SessionMemory() {
  const selectedSector = useFilterStore((state) => state.selectedSector);
  const selectedTimeframes = useFilterStore((state) => state.selectedTimeframes);
  const activeFilters = useFilterStore((state) => state.getActiveFilterChips());
  const resetFilters = useFilterStore((state) => state.resetFilters);
  const sessionId = useChatStore((state) => state.sessionId);

  return (
    <section className="panel-section">
      <div className="section-title-row">
        <div className="section-label">
          <Cpu size={14} className="text-amber-400" />
          <span>ACTIVE SCAN PARAMETERS</span>
        </div>
        <button type="button" onClick={resetFilters} title="Reset all screening criteria to defaults">
          <RotateCcw size={13} />
        </button>
      </div>

      <div className="memory-grid">
        <div>
          <span>Target Sector</span>
          <strong>{selectedSector || 'All Sectors'}</strong>
        </div>
        <div>
          <span>Breakout Window</span>
          <strong>{selectedTimeframes.join(', ')}</strong>
        </div>
        <div>
          <span>Session ID</span>
          <strong className="text-amber-300">{sessionId.slice(0, 8)}</strong>
        </div>
      </div>

      {activeFilters.length > 0 && (
        <div className="memory-filters">
          {activeFilters.map((filter) => (
            <span key={filter.id} className="memory-filter-chip">
              {filter.label}
            </span>
          ))}
        </div>
      )}
    </section>
  );
}
