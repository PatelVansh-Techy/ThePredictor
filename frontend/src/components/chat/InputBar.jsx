import { useEffect, useRef, useState } from 'react';
import { CornerDownLeft, Send, Sparkles, Square } from 'lucide-react';
import { useChatStore } from '../../stores/chatStore.js';

export default function InputBar() {
  const [value, setValue] = useState('');
  const textareaRef = useRef(null);
  const sendMessage = useChatStore((state) => state.sendMessage);
  const stopStreaming = useChatStore((state) => state.stopStreaming);
  const isStreaming = useChatStore((state) => state.isStreaming);
  const scanHistory = useChatStore((state) => state.scanHistory);

  useEffect(() => {
    const focusInput = () => textareaRef.current?.focus();
    window.addEventListener('operator:focus-input', focusInput);
    return () => window.removeEventListener('operator:focus-input', focusInput);
  }, []);

  useEffect(() => {
    const node = textareaRef.current;
    if (!node) return;
    node.style.height = '0px';
    node.style.height = `${Math.min(node.scrollHeight, 140)}px`;
  }, [value]);

  const submit = () => {
    const prompt = value.trim();
    if (!prompt) return;

    sendMessage(prompt);
    setValue('');
  };

  const handleKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      submit();
    }
  };

  return (
    <div className="input-dock">
      {scanHistory.length > 0 && (
        <div className="quick-chip-row" aria-label="Quick scan prompts">
          {scanHistory.slice(0, 5).map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => sendMessage(item.prompt)}
              title={item.prompt}
            >
              <Sparkles size={11} className="inline mr-1 text-amber-300" />
              {item.label}
            </button>
          ))}
        </div>
      )}

      <div className="composer">
        <textarea
          ref={textareaRef}
          value={value}
          rows={1}
          placeholder="Ask Operator — e.g. 'Pharma stocks near 52-week high', 'Top banking breakouts with FII accumulation', 'Defence sector picks'..."
          aria-label="Stock screening query input"
          onChange={(event) => setValue(event.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button
          className="send-button"
          type="button"
          disabled={!isStreaming && !value.trim()}
          onClick={isStreaming ? stopStreaming : submit}
          title={isStreaming ? 'Stop stream (Esc)' : 'Send (Enter)'}
          aria-label={isStreaming ? 'Stop stream' : 'Send message'}
        >
          {isStreaming ? (
            <Square size={16} fill="currentColor" />
          ) : (
            <Send size={16} />
          )}
        </button>
      </div>

      <div className="composer-hints" aria-hidden="true">
        <span>
          <kbd className="px-1.5 py-0.5 rounded bg-amber-500/10 border border-amber-500/20 text-amber-300 text-[10px] mr-1">↵</kbd>
          Send
        </span>
        <span>
          <kbd className="px-1.5 py-0.5 rounded bg-amber-500/10 border border-amber-500/20 text-amber-300 text-[10px] mr-1">⇧↵</kbd>
          Newline
        </span>
        <span>
          <kbd className="px-1.5 py-0.5 rounded bg-amber-500/10 border border-amber-500/20 text-amber-300 text-[10px] mr-1">⌘K</kbd>
          Focus
        </span>
        <span>
          <kbd className="px-1.5 py-0.5 rounded bg-amber-500/10 border border-amber-500/20 text-amber-300 text-[10px] mr-1">Esc</kbd>
          Stop
        </span>
      </div>
    </div>
  );
}
