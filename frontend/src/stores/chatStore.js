import { create } from 'zustand';
import { getHealth, streamChat } from '../services/api';
import { useFilterStore } from './filterStore.js';
import { getSessionId, resetSessionId } from '../services/session';
import { mapStockCardsPayload, mergeStockInsights } from '../utils/stockCards.js';
import { compactText } from '../utils/formatters';
import { sanitizeChatText } from '../utils/sanitizeChat.js';

function makeId(prefix = 'msg') {
  return `${prefix}_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
}

function historyItemFrom(message) {
  return {
    id: makeId('scan'),
    prompt: message,
    label: compactText(message, 46),
    createdAt: Date.now()
  };
}

export const useChatStore = create((set, get) => ({
  sessionId: getSessionId(),
  messages: [],
  scanHistory: [],
  activeStocks: [],
  operatorPick: null,
  health: null,
  error: null,
  isStreaming: false,
  isScraping: false,
  streamController: null,

  clearError: () => set({ error: null }),

  checkHealth: async () => {
    try {
      const health = await getHealth();
      set({ health });
      // If there was a transient network error banner, auto-clear it now that backend is back online
      const currentError = get().error;
      if (
        currentError &&
        (typeof currentError === 'string' &&
          (currentError.includes('Network Error') ||
            currentError.includes('Unable to reach') ||
            currentError.includes('connection failed') ||
            currentError.includes('Failed to fetch')))
      ) {
        set({ error: null });
      }
      return health;
    } catch (error) {
      set({
        health: { status: 'offline', error: error.message }
      });
      return null;
    }
  },

  sendMessage: async (input) => {
    const message = input.trim();
    if (!message || get().isStreaming) return;

    const sessionId = get().sessionId || getSessionId();
    const assistantId = makeId('assistant');
    const controller = new AbortController();
    let accumulated = '';

    const userMessage = {
      id: makeId('user'),
      role: 'user',
      content: message,
      createdAt: Date.now()
    };

    const assistantMessage = {
      id: assistantId,
      role: 'assistant',
      content: '',
      status: 'streaming',
      createdAt: Date.now()
    };

    set((state) => ({
      sessionId,
      messages: [...state.messages, userMessage, assistantMessage],
      scanHistory: [historyItemFrom(message), ...state.scanHistory].slice(0, 10),
      streamController: controller,
      isStreaming: true,
      isScraping: true,
      error: null
    }));

    try {
      const chatPayload = useFilterStore.getState().getChatPayload();
      await streamChat({
        sessionId,
        message,
        sector: chatPayload.sector,
        timeframes: chatPayload.timeframes,
        filters: chatPayload.filters,
        signal: controller.signal,
        onScraping: (active) => set({ isScraping: active }),
        onMeta: (frame) => {
          const payload =
            frame?.type === 'stock-cards' || frame?.type === 'stock-insights'
              ? frame.payload
              : frame?.payload?.event
                ? frame.payload
                : frame;

          if (payload?.event === 'stock-cards') {
            const { matched, rejectedTable, operatorPick } = mapStockCardsPayload(payload);

            const intro =
              payload.chatIntro ||
              (matched.length
                ? `Operator highlighted **${matched.length}** pick(s) below.`
                : 'No operator picks for this question — see reply.');

            set((state) => ({
              isScraping: false,
              activeStocks: matched,
              operatorPick: operatorPick?.isOperatorPick ? operatorPick : matched[0] || null,
              messages: state.messages.map((item) =>
                item.id === assistantId
                  ? {
                      ...item,
                      stockCards: matched,
                      rejectedTable,
                      stocks: matched,
                      operatorPick: operatorPick?.isOperatorPick ? operatorPick : null,
                      content: intro
                    }
                  : item
              )
            }));
            return;
          }

          if (payload?.event === 'stock-insights' && payload.insights) {
            set((state) => ({
              messages: state.messages.map((item) => {
                if (item.id !== assistantId) return item;
                const stockCards = mergeStockInsights(item.stockCards, payload.insights);
                return {
                  ...item,
                  stockCards,
                  stocks: stockCards,
                  operatorPick: stockCards[0] || item.operatorPick
                };
              }),
              activeStocks: mergeStockInsights(
                state.messages.find((item) => item.id === assistantId)?.stockCards,
                payload.insights
              ),
              operatorPick: mergeStockInsights(
                state.messages.find((item) => item.id === assistantId)?.stockCards,
                payload.insights
              )?.[0]
            }));
          }
        },
        onToken: (token) => {
          const chunk = sanitizeChatText(token);
          if (!chunk || /SCAN RESULT|Candidates scanned|VERIFIED_FACTS|^\|/i.test(chunk)) {
            return;
          }

          accumulated += chunk;

          set((state) => ({
            isScraping: false,
            messages: state.messages.map((item) =>
              item.id === assistantId ? { ...item, content: (item.content || '') + chunk } : item
            )
          }));
        },
        onDone: () => {
          set((state) => ({
            isStreaming: false,
            isScraping: false,
            streamController: null,
            messages: state.messages.map((item) =>
              item.id === assistantId ? { ...item, status: 'complete' } : item
            )
          }));
        },
        onError: (error) => {
          const messageText = typeof error === 'string' ? error : error?.message || 'Streaming failed';
          set({ error: messageText, isScraping: false });
        }
      });
    } catch (error) {
      if (controller.signal.aborted) return;

      const rawMessage = error?.message || '';
      const isConnError =
        rawMessage.includes('Network Error') ||
        rawMessage.includes('Failed to fetch') ||
        rawMessage.includes('connect') ||
        rawMessage.includes('ERR_CONNECTION');
      const messageText = isConnError
        ? 'Unable to connect to backend server. If you just restarted python app.py, please wait a moment and retry.'
        : rawMessage || 'Unable to reach the backend chat stream';
      set((state) => ({
        error: messageText,
        isStreaming: false,
        isScraping: false,
        streamController: null,
        messages: state.messages.map((item) =>
          item.id === assistantId
            ? {
                ...item,
                status: 'error',
                content: item.content || `Connection notice: ${messageText}`
              }
            : item
        )
      }));
    }
  },

  stopStreaming: () => {
    const controller = get().streamController;
    controller?.abort();

    set((state) => ({
      isStreaming: false,
      isScraping: false,
      streamController: null,
      messages: state.messages.map((item) =>
        item.status === 'streaming' ? { ...item, status: 'stopped' } : item
      )
    }));
  },

  newScan: () => {
    const sessionId = resetSessionId();
    get().streamController?.abort();

    set({
      sessionId,
      messages: [],
      activeStocks: [],
      operatorPick: null,
      isStreaming: false,
      isScraping: false,
      streamController: null,
      error: null
    });
  },

  clearError: () => set({ error: null }),
  removeHistoryItem: (id) =>
    set((state) => ({
      scanHistory: state.scanHistory.filter((item) => item.id !== id)
    })),
  rerunHistory: (prompt) => get().sendMessage(prompt)
}));
