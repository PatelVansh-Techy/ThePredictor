import { Plus } from 'lucide-react';
import { useChatStore } from '../../stores/chatStore.js';
import { useFilterStore } from '../../stores/filterStore.js';
import SectorPills from '../sidebar/SectorPills.jsx';
import TimeframeFilter from '../sidebar/TimeframeFilter.jsx';
import ScreeningFilters from '../sidebar/ScreeningFilters.jsx';
import SessionHistory from '../sidebar/SessionHistory.jsx';

function FilterChips() {
  const activeFilters = useFilterStore((state) => state.getActiveFilterChips());

  if (!activeFilters.length) {
    return null;
  }

  return (
    <section className="sidebar-section">
      <div className="section-label">ACTIVE SCREENING FILTERS</div>
      <div className="chip-cloud">
        {activeFilters.map((filter) => (
          <span className="filter-chip is-static" key={filter.id}>
            <span>{filter.label}</span>
          </span>
        ))}
      </div>
    </section>
  );
}

export default function Sidebar({ className = '' }) {
  const newScan = useChatStore((state) => state.newScan);

  return (
    <aside className={`sidebar ${className}`.trim()}>
      <button className="new-scan-button" type="button" onClick={newScan}>
        <Plus size={16} />
        <span>NEW STOCK SCAN</span>
      </button>
      <SectorPills />
      <TimeframeFilter />
      <ScreeningFilters />
      <FilterChips />
      <SessionHistory />
    </aside>
  );
}
