import { Clock3, Trash2 } from 'lucide-react';
import { useChatStore } from '../../stores/chatStore.js';

export default function SessionHistory() {
  const scanHistory = useChatStore((state) => state.scanHistory);
  const rerunHistory = useChatStore((state) => state.rerunHistory);
  const removeHistoryItem = useChatStore((state) => state.removeHistoryItem);

  return (
    <section className="sidebar-section history-section">
      <div className="section-label">RECENT SCAN HISTORY</div>
      <div className="history-list">
        {scanHistory.length === 0 ? (
          <div className="empty-line">No scan history yet</div>
        ) : (
          scanHistory.map((item) => (
            <div className="history-row" key={item.id}>
              <button type="button" onClick={() => rerunHistory(item.prompt)} title={item.prompt}>
                <Clock3 size={13} />
                <span>{item.label}</span>
              </button>
              <button
                className="danger-icon"
                type="button"
                onClick={() => removeHistoryItem(item.id)}
                title="Remove this scan from history"
              >
                <Trash2 size={13} />
              </button>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
