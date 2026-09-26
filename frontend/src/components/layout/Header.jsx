import { useEffect, useMemo, useState } from 'react';
import { Activity, Circle, Clock, Moon, Sparkles, Sun } from 'lucide-react';
import { useChatStore } from '../../stores/chatStore.js';
import { useThemeStore } from '../../stores/themeStore.js';
import { API_BASE_URL, getMarketPulse } from '../../services/api.js';

function getMarketStatus() {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: 'Asia/Kolkata',
    weekday: 'short',
    hour: 'numeric',
    minute: 'numeric',
    hour12: false
  }).formatToParts(new Date());

  const weekday = parts.find((part) => part.type === 'weekday')?.value;
  const hour = Number(parts.find((part) => part.type === 'hour')?.value || 0);
  const minute = Number(parts.find((part) => part.type === 'minute')?.value || 0);
  const current = hour * 60 + minute;
  const isWeekday = !['Sat', 'Sun'].includes(weekday);
  const isOpen = isWeekday && current >= 9 * 60 + 15 && current <= 15 * 60 + 30;

  return isOpen ? 'NSE MARKET LIVE' : 'NSE MARKET CLOSED';
}

function formatIndexValue(entry) {
  if (entry?.value == null) return '--';
  return Number(entry.value).toLocaleString('en-IN', { maximumFractionDigits: 2 });
}

function formatIndexChange(entry) {
  const pct = entry?.changePct;
  if (pct == null) return '--';
  const sign = pct >= 0 ? '+' : '';
  return `${sign}${pct.toFixed(2)}%`;
}

function LiveClock() {
  const [time, setTime] = useState('');

  useEffect(() => {
    const update = () => {
      const now = new Intl.DateTimeFormat('en-IN', {
        timeZone: 'Asia/Kolkata',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: false
      }).format(new Date());
      setTime(`${now} IST`);
    };
    update();
    const interval = window.setInterval(update, 1000);
    return () => window.clearInterval(interval);
  }, []);

  return (
    <div className="backend-state" title="Indian Standard Time">
      <Clock size={12} className="text-amber-400" />
      <span>{time || '--:--:-- IST'}</span>
    </div>
  );
}

function MarketPulse({ indices }) {
  const rows = [
    { key: 'nifty50', label: 'NIFTY 50' },
    { key: 'sensex', label: 'SENSEX' },
    { key: 'bankNifty', label: 'BANKNIFTY' },
    { key: 'indiaVix', label: 'INDIA VIX' }
  ];

  return (
    <div className="market-pulse" aria-label="Market pulse">
      {rows.map((row) => {
        const tick = indices?.[row.key] || {};
        const change = formatIndexChange(tick);
        const isDown = change.startsWith('-');
        return (
          <div className="market-tick" key={row.key}>
            <span>{row.label}</span>
            <strong>{formatIndexValue(tick)}</strong>
            <em className={isDown ? 'is-down' : 'is-up'}>{change}</em>
          </div>
        );
      })}
    </div>
  );
}

export default function Header() {
  const health = useChatStore((state) => state.health);
  const checkHealth = useChatStore((state) => state.checkHealth);
  const theme = useThemeStore((state) => state.theme);
  const toggleTheme = useThemeStore((state) => state.toggleTheme);
  const [indices, setIndices] = useState(null);
  const status = useMemo(getMarketStatus, []);
  const online = health?.status && health.status !== 'offline';

  useEffect(() => {
    let active = true;
    let timerId = null;

    const runCheck = async () => {
      if (!active) return;
      const res = await checkHealth();
      if (!active) return;
      // Fast polling (2.5s) if offline so we recover immediately upon backend restart;
      // Normal polling (25s) once confirmed online.
      const delay = res?.status === 'ok' ? 25000 : 2500;
      timerId = window.setTimeout(runCheck, delay);
    };

    runCheck();

    return () => {
      active = false;
      if (timerId) window.clearTimeout(timerId);
    };
  }, [checkHealth]);

  useEffect(() => {
    let active = true;

    const pull = async () => {
      try {
        const data = await getMarketPulse();
        if (active && data?.indices) setIndices(data.indices);
      } catch {
        if (active) {
          const fallback = useChatStore.getState().health?.marketPulse;
          if (fallback) setIndices(fallback);
        }
      }
    };

    pull();
    const timer = window.setInterval(pull, 15000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  return (
    <header className="header-bar">
      <div className="brand-lockup">
        <div className="brand-crest" title="OPERATOR — AI Indian Stock Screener">
          OP
        </div>
        <div className="brand-info">
          <div className="brand-mark">OPERATOR</div>
          <span className="brand-subtitle">AI EQUITY RESEARCH ENGINE</span>
        </div>
      </div>

      <MarketPulse indices={indices} />

      <div className="session-strip">
        <LiveClock />
        <div
          className={`backend-state ${online ? 'is-online' : 'is-reconnecting'}`}
          title={online ? `Connected to ${API_BASE_URL}` : `Reconnecting to ${API_BASE_URL}...`}
        >
          <Activity size={13} className={online ? 'text-emerald-400' : 'text-amber-400 animate-pulse'} />
          <span>{online ? (health?.status || 'ONLINE').toUpperCase() : 'RECONNECTING'}</span>
        </div>
        <div className={`market-state ${status.includes('LIVE') ? 'is-open' : ''}`}>
          <Circle size={7} fill="currentColor" />
          <span>{status}</span>
        </div>
        <button
          className="icon-button theme-toggle-btn"
          type="button"
          onClick={toggleTheme}
          title={theme === 'dark' ? 'Switch to Light Theme' : 'Switch to Dark Theme'}
          aria-label="Toggle dark/light theme"
        >
          {theme === 'dark' ? (
            <Sun size={15} className="text-amber-300 transition-transform duration-300 hover:rotate-45" />
          ) : (
            <Moon size={15} className="text-amber-600 transition-transform duration-300 hover:-rotate-12" />
          )}
        </button>
        <button
          className="icon-button"
          type="button"
          title="Focus Query Input (⌘K)"
          onClick={() => {
            window.dispatchEvent(new CustomEvent('operator:focus-input'));
          }}
        >
          <Sparkles size={15} />
        </button>
      </div>
    </header>
  );
}
