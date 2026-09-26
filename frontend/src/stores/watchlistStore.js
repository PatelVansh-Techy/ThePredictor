import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export const useWatchlistStore = create(
  persist(
    (set, get) => ({
      items: [],
      addToWatchlist: (stock) => {
        if (!stock?.symbol) return;
        const exists = get().items.some((item) => item.symbol === stock.symbol);
        if (exists) return;

        set((state) => ({
          items: [
            {
              ...stock,
              addedAt: Date.now()
            },
            ...state.items
          ].slice(0, 30)
        }));
      },
      removeFromWatchlist: (symbol) =>
        set((state) => ({
          items: state.items.filter((item) => item.symbol !== symbol)
        })),
      clearWatchlist: () => set({ items: [] })
    }),
    {
      name: 'operator.watchlist',
      version: 1
    }
  )
);
