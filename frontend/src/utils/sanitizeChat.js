/** Strip broken tables / mojibake from streamed agent text. */
export function sanitizeChatText(text = '') {
  if (!text) return '';
  return text
    .normalize('NFKC')
    .replace(/\u00a0/g, ' ')
    .replace(/\u202f/g, ' ')
    .replace(/₹/g, 'Rs.')
    .replace(/⭐/g, '*')
    .replace(/â­ |â |â¹/g, '')
    .replace(new RegExp('\\n?\\|[^\\n]+\\|\\n\\|[' + '-:\\s|' + ']+\\|(?:\\n\\|[^\\n]+\\|)+', 'g'), '\n')
    .replace(/\*\*OPERATOR ANALYSIS[^\n]*\*\*/gi, '')
    .replace(/\n{3,}/g, '\n\n');
}
