import { SECTORS, useFilterStore } from '../../stores/filterStore.js';

export default function SectorPills() {
  const selectedSector = useFilterStore((state) => state.selectedSector);
  const setSector = useFilterStore((state) => state.setSector);

  return (
    <section className="sidebar-section">
      <div className="section-label">NSE SECTOR FOCUS</div>
      <div className="sector-grid">
        {SECTORS.map((sector) => (
          <button
            className={selectedSector === sector ? 'pill-button is-active' : 'pill-button'}
            key={sector}
            type="button"
            onClick={() => setSector(sector)}
          >
            {sector}
          </button>
        ))}
      </div>
    </section>
  );
}
