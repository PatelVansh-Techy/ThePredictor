import { useEffect, useState } from 'react';
import { MessageSquare, SlidersHorizontal, RadioTower } from 'lucide-react';
import Header from './components/layout/Header.jsx';
import Sidebar from './components/layout/Sidebar.jsx';
import LivePanel from './components/layout/LivePanel.jsx';
import ChatArea from './components/chat/ChatArea.jsx';
import { useChatStore } from './stores/chatStore.js';

export default function App() {
  const stopStreaming = useChatStore((state) => state.stopStreaming);
  const [mobileTab, setMobileTab] = useState('chat'); // 'chat' | 'filters' | 'radar'

  useEffect(() => {
    const handleShortcut = (event) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setMobileTab('chat');
        window.dispatchEvent(new CustomEvent('operator:focus-input'));
      }

      if (event.key === 'Escape') {
        stopStreaming();
      }
    };

    window.addEventListener('keydown', handleShortcut);
    return () => window.removeEventListener('keydown', handleShortcut);
  }, [stopStreaming]);

  return (
    <div className="operator-shell">
      <Header />
      <main className="workspace-grid">
        <Sidebar className={mobileTab === 'filters' ? 'mobile-active' : ''} />
        <ChatArea />
        <LivePanel className={mobileTab === 'radar' ? 'mobile-active' : ''} />
      </main>

      {/* Mobile Navigation Dock (< 1024px) */}
      <nav className="mobile-nav-dock" aria-label="Mobile Navigation">
        <button
          type="button"
          className={`mobile-nav-btn ${mobileTab === 'filters' ? 'is-active' : ''}`}
          onClick={() => setMobileTab(mobileTab === 'filters' ? 'chat' : 'filters')}
        >
          <SlidersHorizontal size={18} />
          <span>Filters</span>
        </button>
        <button
          type="button"
          className={`mobile-nav-btn ${mobileTab === 'chat' ? 'is-active' : ''}`}
          onClick={() => setMobileTab('chat')}
        >
          <MessageSquare size={18} />
          <span>Terminal</span>
        </button>
        <button
          type="button"
          className={`mobile-nav-btn ${mobileTab === 'radar' ? 'is-active' : ''}`}
          onClick={() => setMobileTab(mobileTab === 'radar' ? 'chat' : 'radar')}
        >
          <RadioTower size={18} />
          <span>Radar & Watch</span>
        </button>
      </nav>
    </div>
  );
}
