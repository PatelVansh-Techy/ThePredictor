import { create } from 'zustand';

export const SECTORS = [
  'Banking',
  'IT',
  'Pharma',
  'FMCG',
  'Auto',
  'CapGoods',
  'Infra',
  'Energy',
  'Chemicals',
  'Metals',
  'Realty',
  'Defence'
];

export const TIMEFRAMES = ['1M', '3M', '6M', '1Y'];

const DEFAULT_SCREENING = {
  marketCap: {
    enabled: true,
    target: 7000,
    tolerancePct: 0,
    label: 'Market Cap (Cr)'
  },
  promoter: { enabled: true, min: 70, label: 'Promoter Holding (%)' },
  fii: { enabled: false, min: 5, label: 'FII Holding (%)' },
  dii: { enabled: false, min: 5, label: 'DII Holding (%)' }
};

function marketCapChip(rule) {
  const target = Number(rule.target) || 0;
  const tolerance = Number(rule.tolerancePct) || 0;
  if (tolerance > 0) {
    const low = Math.round(target * (1 - tolerance / 100));
    const high = Math.round(target * (1 + tolerance / 100));
    return `Mkt Cap ~${target}Cr (${low}–${high})`;
  }
  return `Mkt Cap >= ${target}Cr`;
}

function screeningToChips(screening) {
  const chips = [];
  if (screening.marketCap.enabled) {
    chips.push({ id: 'market-cap', label: marketCapChip(screening.marketCap) });
  }
  if (screening.promoter.enabled) {
    chips.push({ id: 'promoter', label: `Promoter >= ${screening.promoter.min}%` });
  }
  if (screening.fii.enabled) {
    chips.push({ id: 'fii', label: `FII >= ${screening.fii.min}%` });
  }
  if (screening.dii.enabled) {
    chips.push({ id: 'dii', label: `DII >= ${screening.dii.min}%` });
  }
  return chips;
}

export const useFilterStore = create((set, get) => ({
  selectedSector: null,
  selectedTimeframes: ['3M'],
  screening: DEFAULT_SCREENING,

  setSector: (sector) =>
    set((state) => ({
      selectedSector: state.selectedSector === sector ? null : sector
    })),

  toggleTimeframe: (timeframe) =>
    set((state) => {
      const selected = state.selectedTimeframes.includes(timeframe)
        ? state.selectedTimeframes.filter((item) => item !== timeframe)
        : [...state.selectedTimeframes, timeframe];

      return { selectedTimeframes: selected.length ? selected : ['3M'] };
    }),

  toggleScreening: (key) =>
    set((state) => ({
      screening: {
        ...state.screening,
        [key]: { ...state.screening[key], enabled: !state.screening[key].enabled }
      }
    })),

  setScreeningValue: (key, field, value) =>
    set((state) => ({
      screening: {
        ...state.screening,
        [key]: { ...state.screening[key], [field]: Number(value) || 0 }
      }
    })),

  resetFilters: () =>
    set({
      selectedSector: null,
      selectedTimeframes: ['3M'],
      screening: DEFAULT_SCREENING
    }),

  getActiveFilterChips: () => screeningToChips(get().screening),

  getChatPayload: () => {
    const { selectedSector, selectedTimeframes, screening } = get();
    return {
      sector: selectedSector,
      timeframes: selectedTimeframes,
      filters: {
        marketCap: {
          enabled: screening.marketCap.enabled,
          target: screening.marketCap.target,
          tolerancePct: screening.marketCap.tolerancePct
        },
        promoter: { enabled: screening.promoter.enabled, min: screening.promoter.min },
        fii: { enabled: screening.fii.enabled, min: screening.fii.min },
        dii: { enabled: screening.dii.enabled, min: screening.dii.min }
      }
    };
  },

  composePrompt: () => {
    const { selectedSector, selectedTimeframes, screening } = get();
    const sector = selectedSector || 'Indian market';
    const timeframe = selectedTimeframes.join(', ');
    const filterText = screeningToChips(screening)
      .map((chip) => chip.label)
      .join(', ');

    const filters = filterText ? ` with ${filterText}` : '';
    return `${sector} breakout stocks near ${timeframe} high${filters} — Screener.in verified data only`;
  }
}));
