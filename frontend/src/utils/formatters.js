export function formatPercent(value, fallback = '--') {
  const number = Number.parseFloat(String(value).replace(/[^\d.-]/g, ''));
  if (Number.isNaN(number)) return fallback;
  return `${number.toFixed(Math.abs(number) < 10 ? 1 : 0)}%`;
}

export function formatProgress(value) {
  const number = Number.parseFloat(value);
  if (Number.isNaN(number)) return 0;
  return Math.max(0, Math.min(100, number));
}

export function formatCurrency(value, fallback = '--') {
  if (!value) return fallback;
  const raw = String(value).trim();
  if (/^(rs\.?|inr|₹)/i.test(raw)) return raw;
  if (/[a-z]/i.test(raw)) return raw;
  return `Rs. ${raw}`;
}

export function compactText(value, length = 42) {
  if (!value) return '';
  return value.length > length ? `${value.slice(0, length - 1)}...` : value;
}

export function getChangeDirection(value) {
  const number = Number.parseFloat(String(value).replace(/[^\d.-]/g, ''));
  if (Number.isNaN(number)) return 'neutral';
  if (number > 0) return 'up';
  if (number < 0) return 'down';
  return 'neutral';
}
