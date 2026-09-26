import { create } from 'zustand';

const THEME_STORAGE_KEY = 'operator_theme';

function getInitialTheme() {
  if (typeof window === 'undefined') return 'dark';
  const saved = localStorage.getItem(THEME_STORAGE_KEY);
  if (saved === 'light' || saved === 'dark') return saved;
  return 'dark'; // Default to ultra-rich Obsidian Gold
}

function applyThemeToDom(theme) {
  if (typeof document === 'undefined') return;
  document.documentElement.setAttribute('data-theme', theme);
  document.documentElement.classList.remove('theme-dark', 'theme-light');
  document.documentElement.classList.add(`theme-${theme}`);
}

// Apply immediately on module load to prevent flash
const initialTheme = getInitialTheme();
applyThemeToDom(initialTheme);

export const useThemeStore = create((set, get) => ({
  theme: initialTheme,

  toggleTheme: () => {
    const current = get().theme;
    const next = current === 'dark' ? 'light' : 'dark';
    localStorage.setItem(THEME_STORAGE_KEY, next);
    applyThemeToDom(next);
    set({ theme: next });
  },

  setTheme: (theme) => {
    if (theme !== 'dark' && theme !== 'light') return;
    localStorage.setItem(THEME_STORAGE_KEY, theme);
    applyThemeToDom(theme);
    set({ theme });
  }
}));
