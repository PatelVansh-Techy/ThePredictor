import OperatorPick from '../chat/OperatorPick.jsx';
import BreakoutRadar from '../panel/BreakoutRadar.jsx';
import SessionMemory from '../panel/SessionMemory.jsx';
import Watchlist from '../panel/Watchlist.jsx';
import { useChatStore } from '../../stores/chatStore.js';

export default function LivePanel({ className = '' }) {
  const operatorPick = useChatStore((state) => state.operatorPick);

  return (
    <aside className={`live-panel ${className}`.trim()}>
      <Watchlist />
      <BreakoutRadar />
      <OperatorPick stock={operatorPick} compact />
      <SessionMemory />
    </aside>
  );
}
