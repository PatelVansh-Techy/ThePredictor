import { useEffect, useState } from 'react';

const PHRASES = [
  'Scanning 2,000+ NSE equities...',
  'Analysing 52-week high proximity...',
  'Cross-referencing Screener.in fundamentals...',
  'Evaluating institutional ownership patterns...',
  'Identifying high-conviction breakout setups...'
];

export default function LoadingIndicator() {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setIndex((current) => (current + 1) % PHRASES.length);
    }, 2000);

    return () => window.clearInterval(timer);
  }, []);

  return (
    <div className="loading-row">
      <div className="thinking-dots" aria-hidden="true">
        <span />
        <span />
        <span />
      </div>
      <span>{PHRASES[index]}</span>
    </div>
  );
}
