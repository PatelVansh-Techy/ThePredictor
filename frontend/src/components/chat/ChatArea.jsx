import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { ShieldCheck, Target, TrendingUp, Zap } from 'lucide-react';
import { useChatStore } from '../../stores/chatStore.js';
import { useFilterStore } from '../../stores/filterStore.js';
import InputBar from './InputBar.jsx';
import LoadingIndicator from './LoadingIndicator.jsx';
import MessageBubble from './MessageBubble.jsx';

const SUGGESTIONS = [
  'Pharma breakout stocks within 10% of 52-week high',
  'Banking sector stocks near all-time highs with strong FII buying',
  'Defence sector high-conviction picks with 70%+ promoter holding',
  'Auto ancillary stocks under ₹10,000 Cr cap with institutional accumulation'
];

function ScrapingIndicator() {
  return (
    <div className="scraping-indicator" role="status" aria-live="polite">
      <span>
        <Zap size={14} className="text-amber-400 animate-pulse" />
        LIVE QUANTITATIVE ANALYSIS — SCANNING NSE EQUITIES VIA SCREENER.IN
      </span>
      <div className="scan-track" />
    </div>
  );
}

function EmptyState() {
  const sendMessage = useChatStore((state) => state.sendMessage);
  const composePrompt = useFilterStore((state) => state.composePrompt);

  return (
    <motion.div
      className="empty-state"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, ease: [0.16, 1, 0.3, 1] }}
    >
      <div className="empty-radar-wrap" aria-hidden="true">
        <div className="radar-ring" />
        <div className="radar-ring" />
        <div className="radar-ring" />
        <div className="empty-icon">
          <Zap size={28} />
        </div>
      </div>

      <div className="empty-copy">
        <h1>AI-Powered Indian Stock Screener</h1>
        <p>
          Institutional-grade equity research engine analysing 2,000+ NSE-listed stocks in real time.
          Identify high-conviction breakout candidates within striking distance of 52-week highs —
          backed by verified Screener.in fundamentals, promoter holding data, and FII/DII flow analysis.
        </p>
      </div>

      <div className="scan-workflow">
        <div className="wf-step">
          <div className="wf-num">
            <Target size={14} />
          </div>
          <strong>1. Set Screening Criteria</strong>
          <span>Select your target sector, breakout timeframe, and institutional ownership filters from the control panel.</span>
        </div>
        <div className="wf-step">
          <div className="wf-num">
            <TrendingUp size={14} />
          </div>
          <strong>2. Execute Market Scan</strong>
          <span>Run AI-driven analysis across NSE cash equities — comparing live prices against 52-week highs and volume breakouts.</span>
        </div>
        <div className="wf-step">
          <div className="wf-num">
            <ShieldCheck size={14} />
          </div>
          <strong>3. Review & Track Picks</strong>
          <span>Analyse the Operator&apos;s top conviction picks with target prices, risk levels, and add them to your live breakout watchlist.</span>
        </div>
      </div>

      <div className="suggestion-row">
        {[composePrompt(), ...SUGGESTIONS].map((suggestion) => (
          <button
            key={suggestion}
            type="button"
            onClick={() => sendMessage(suggestion)}
            title={`Scan: ${suggestion}`}
          >
            {suggestion}
          </button>
        ))}
      </div>
    </motion.div>
  );
}

export default function ChatArea() {
  const messages = useChatStore((state) => state.messages);
  const isScraping = useChatStore((state) => state.isScraping);
  const isStreaming = useChatStore((state) => state.isStreaming);
  const error = useChatStore((state) => state.error);
  const clearError = useChatStore((state) => state.clearError);
  const checkHealth = useChatStore((state) => state.checkHealth);
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [messages, isStreaming]);

  return (
    <section className="chat-shell">
      {isScraping && <ScrapingIndicator />}
      {error && (
        <div className="error-banner">
          <span className="error-text">{error}</span>
          <div className="error-actions">
            <button
              type="button"
              className="error-retry-btn"
              onClick={async () => {
                const res = await checkHealth();
                if (res?.status === 'ok') clearError();
              }}
              title="Retry connection"
            >
              Retry
            </button>
            <button
              type="button"
              className="error-dismiss-btn"
              onClick={clearError}
              title="Dismiss notice"
              aria-label="Dismiss notice"
            >
              ✕
            </button>
          </div>
        </div>
      )}

      <div className="chat-scroll">
        {messages.length === 0 ? (
          <EmptyState />
        ) : (
          <div className="message-stack">
            {messages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))}
            {isStreaming && messages.at(-1)?.role === 'assistant' && !messages.at(-1)?.content && (
              <LoadingIndicator />
            )}
            <div ref={scrollRef} />
          </div>
        )}
      </div>

      <InputBar />
    </section>
  );
}
