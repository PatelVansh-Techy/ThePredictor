import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { motion } from 'framer-motion';
import { stripStockSyntax } from '../../utils/parseStockData.js';
import { sanitizeChatText } from '../../utils/sanitizeChat.js';
import OperatorPick from './OperatorPick.jsx';
import RejectedStocksTable from './RejectedStocksTable.jsx';
import StockCard from './StockCard.jsx';

function MarkdownBlock({ content }) {
  if (!content) return null;

  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        table: ({ children }) => <table className="markdown-table">{children}</table>,
        a: ({ children, href }) => (
          <a href={href} target="_blank" rel="noreferrer">
            {children}
          </a>
        )
      }}
    >
      {content}
    </ReactMarkdown>
  );
}

function stripBackendNoise(content = '') {
  return sanitizeChatText(content)
    .replace(/\*\*SCAN RESULT[\s\S]*?(?=\*\*[0-9]+ stock|\*\*No stocks|$)/i, '')
    .replace(/\*\*VERIFIED STOCKS[\s\S]*?(?=\*\*OPERATOR|\*\*[0-9]+|$)/i, '')
    .replace(/```json[\s\S]*?```/g, '')
    .replace(/\*\*"⚡ Operator's Pick[\s\S]*?\*\*None[\s\S]*?(?=\n\n|$)/i, '')
    .trim();
}

export default function MessageBubble({ message }) {
  if (message.role === 'user') {
    return (
      <motion.div
        className="message-row is-user"
        initial={{ opacity: 0, x: 16 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.2 }}
      >
        <div className="user-bubble">{message.content}</div>
      </motion.div>
    );
  }

  const matchedCards = message.stockCards || [];
  const rejectedTable = message.rejectedTable || [];
  const operatorPick =
    message.operatorPick && message.operatorPick.cmp !== '--' && message.operatorPick.cmp !== 'N/A'
      ? message.operatorPick
      : null;

  const markdown = stripBackendNoise(stripStockSyntax(message.content));
  const showMarkdown = markdown && !/^(no stocks passed|\*\*0 stock)/i.test(markdown);
  const showOperatorPickBlock =
    operatorPick && !matchedCards.some((card) => card.symbol === operatorPick.symbol);

  return (
    <motion.div
      className="message-row is-ai"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.24 }}
    >
      <div className="ai-message">
        {showMarkdown && <MarkdownBlock content={markdown} />}

        {matchedCards.length > 0 && (
          <div className="stock-cards-section">
            <div className="stock-cards-heading">
              Top pick{matchedCards.length > 1 ? 's' : ''} by Operator ({matchedCards.length})
            </div>
            <div className="stock-card-stack">
              {matchedCards.map((stock, index) => (
                <StockCard key={`${message.id}-match-${stock.id}`} stock={stock} index={index} />
              ))}
            </div>
          </div>
        )}

        <RejectedStocksTable rows={rejectedTable} />

        {showOperatorPickBlock && <OperatorPick stock={operatorPick} />}
        {message.status === 'streaming' && <span className="typing-cursor" />}
      </div>
    </motion.div>
  );
}
