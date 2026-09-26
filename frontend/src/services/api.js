import axios from 'axios';
import { fetchEventSource } from '@microsoft/fetch-event-source';

export const API_BASE_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:5001').replace(/\/$/, '');

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json'
  }
});

export async function getHealth() {
  const { data } = await api.get('/api/health');
  return data;
}

export async function getMarketPulse() {
  const { data } = await api.get('/api/market/pulse');
  return data;
}

function normalizeStreamPayload(raw) {
  if (!raw) return null;

  try {
    const parsed = JSON.parse(raw);

    if (parsed.done) return { type: 'done' };
    if (parsed.error) return { type: 'error', error: parsed.error };
    if (typeof parsed.text === 'string') return { type: 'token', text: parsed.text };
    if (typeof parsed.delta === 'string') return { type: 'token', text: parsed.delta };
    if (typeof parsed.content === 'string') return { type: 'token', text: parsed.content };
    if (parsed.event === 'scraping') return { type: 'scraping', active: Boolean(parsed.active) };
    if (parsed.event === 'stock-cards') return { type: 'stock-cards', payload: parsed };
    if (parsed.event === 'stock-insights') return { type: 'stock-insights', payload: parsed };
    if (parsed.event === 'agent-context') return { type: 'agent-context', payload: parsed };
    if (parsed.event === 'market-data') return { type: 'market-data', payload: parsed };

    return { type: 'meta', payload: parsed };
  } catch {
    return { type: 'token', text: raw };
  }
}

export async function streamChat({
  sessionId,
  message,
  sector,
  timeframes,
  filters,
  signal,
  onToken,
  onDone,
  onScraping,
  onMeta,
  onError
}) {
  await fetchEventSource(`${API_BASE_URL}/api/chat`, {
    method: 'POST',
    signal,
    openWhenHidden: true,
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream'
    },
    body: JSON.stringify({ sessionId, message, sector, timeframes, filters }),
    async onopen(response) {
      const contentType = response.headers.get('content-type') || '';
      if (!response.ok) {
        const body = await response.text().catch(() => '');
        throw new Error(body || `Chat request failed with ${response.status}`);
      }

      if (!contentType.includes('text/event-stream')) {
        throw new Error(`Expected SSE stream, received ${contentType || 'unknown content type'}`);
      }
    },
    onmessage(event) {
      const payload = normalizeStreamPayload(event.data);
      if (!payload) return;

      if (payload.type === 'done') {
        onDone?.();
        return;
      }

      if (payload.type === 'token') {
        onToken?.(payload.text);
        return;
      }

      if (payload.type === 'scraping') {
        onScraping?.(payload.active);
        return;
      }

      if (payload.type === 'error') {
        onError?.(payload.error);
        return;
      }

      onMeta?.(payload);
    },
    onclose() {
      onDone?.();
    },
    onerror(error) {
      onError?.(error);
      throw error;
    }
  });
}
