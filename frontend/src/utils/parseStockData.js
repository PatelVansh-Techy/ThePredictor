const STOCK_LINE_PATTERN =
  /(?:^|\n)\s*(?:[^\w*|]{0,6}\s*)?\*\*([A-Z0-9&.\-\s]{2,32})\*\*\s*\|\s*([^|\n]+?)\s*(?:->|→)\s*([^|\n(]+?)\s*\(([^)\n]*?away)\)\s*\|\s*\[([^\]\n]+)\]/giu;

const TABLE_ROW_PATTERN =
  /^\|\s*(\d+)\s*\|\s*([A-Z0-9&.\-\s]{2,40})\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$/gimu;

function makeId(seed, index) {
  return `${seed.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-${index}`;
}

function parseDistance(raw) {
  const match = String(raw || '').match(/([\d.]+)\s*%/);
  return match ? Number.parseFloat(match[1]) : null;
}

function parseRating(block) {
  const stars = block.match(/\u2B50/g);
  if (stars?.length) return Math.min(5, stars.length);

  const numeric = block.match(/(?:rating|conviction)\D+([1-5](?:\.\d)?)/i);
  return numeric ? Number.parseFloat(numeric[1]) : null;
}

function convictionFrom({ rating, block, distanceAway }) {
  if (/operator'?s pick|high conviction/i.test(block)) return 'high';
  if (rating >= 4 || (typeof distanceAway === 'number' && distanceAway <= 3)) return 'high';
  if (rating >= 3 || (typeof distanceAway === 'number' && distanceAway <= 7)) return 'mid';
  return 'watch';
}

function extractSummary(block) {
  const quoted = block
    .split('\n')
    .filter((line) => /^>\s?/.test(line.trim()))
    .map((line) => line.replace(/^>\s?/, '').trim())
    .find((line) => line && !line.includes('**'));

  if (quoted) return quoted;

  const plainLine = block
    .split('\n')
    .map((line) => line.trim())
    .find((line) => line.length > 24 && !line.includes('**') && !line.startsWith('|'));

  return plainLine || 'Breakout setup detected from the streamed analysis.';
}

export function parseStockCards(content = '') {
  const matches = [...content.matchAll(STOCK_LINE_PATTERN)];
  const lineCards = matches.map((match, index) => {
    const [, rawSymbol, cmp, breakout, distanceRaw, timeframe] = match;
    const nextMatch = matches[index + 1];
    const block = content.slice(match.index, nextMatch?.index ?? content.length);
    const symbol = rawSymbol.trim().replace(/\s+/g, ' ');
    const distanceAway = parseDistance(distanceRaw);
    const rating = parseRating(block);
    const progress = distanceAway == null ? 0 : Math.max(0, Math.min(100, 100 - distanceAway));

    return {
      id: makeId(symbol, index),
      symbol,
      name: symbol,
      cmp: cmp.trim(),
      breakout: breakout.trim(),
      distance: distanceRaw.trim(),
      distanceAway,
      timeframe: timeframe.trim(),
      rating,
      progress,
      summary: extractSummary(block),
      conviction: convictionFrom({ rating, block, distanceAway })
    };
  });

  const tableMatches = [...content.matchAll(TABLE_ROW_PATTERN)];
  const tableCards = tableMatches
    .filter((match) => !/stock\s*\(nse\)/i.test(match[2]) && !/^-+$/.test(match[1]))
    .map((match, index) => {
      const [, rowNumber, rawSymbol, cmp, breakout, distanceRaw, timeframe, breakoutType, promoter, marketCap, quality] =
        match;
      const nextMatch = tableMatches[index + 1];
      const block = content.slice(match.index, nextMatch?.index ?? content.length);
      const symbol = rawSymbol.trim().replace(/\s+/g, ' ');
      const distanceAway = parseDistance(distanceRaw);
      const starCount = (quality.match(/\u2B50/g) || []).length;
      const rating = starCount || parseRating(block);
      const progress = distanceAway == null ? 0 : Math.max(0, Math.min(100, 100 - distanceAway));

      return {
        id: makeId(symbol, Number(rowNumber) || index),
        symbol,
        name: symbol,
        cmp: cmp.trim(),
        breakout: breakout.trim(),
        distance: distanceRaw.trim().includes('away') ? distanceRaw.trim() : `${distanceRaw.trim()} away`,
        distanceAway,
        timeframe: timeframe.trim(),
        breakoutType: breakoutType.trim(),
        promoter: promoter.trim(),
        marketCap: marketCap.trim(),
        rating,
        progress,
        summary: extractSummary(block),
        conviction: convictionFrom({ rating, block: `${block}\n${quality}`, distanceAway })
      };
    });

  const byKey = new Map();
  [...lineCards, ...tableCards].forEach((stock) => {
    const key = `${stock.symbol}-${stock.timeframe}-${stock.breakout}`;
    if (!byKey.has(key)) byKey.set(key, stock);
  });

  return [...byKey.values()];
}

export function parseOperatorPick(content = '') {
  const markerIndex = content.toLowerCase().lastIndexOf("operator's pick");
  const alternateIndex = content.toLowerCase().lastIndexOf('operators pick');
  const index = Math.max(markerIndex, alternateIndex);

  if (index < 0) {
    return null;
  }

  const block = content.slice(index);
  if (/\bnone\b/i.test(block.split('\n').slice(0, 3).join(' '))) {
    return null;
  }

  const stock = parseStockCards(block)[0];
  if (stock) return { ...stock, isOperatorPick: true };

  const line = block.split('\n').find(Boolean) || '';
  const name = line.replace(/operator'?s pick/i, '').replace(new RegExp('[' + '-:|*' + ']', 'g'), '').trim();
  if (!name || /^none$/i.test(name)) return null;

  return {
    id: makeId(name, 0),
    symbol: name.toUpperCase(),
    name,
    cmp: '--',
    breakout: '--',
    distance: '--',
    distanceAway: null,
    timeframe: 'SESSION',
    rating: null,
    progress: 0,
    summary: 'Highest-conviction setup from the current operator read.',
    conviction: 'high',
    isOperatorPick: true
  };
}

export function stripStockSyntax(content = '') {
  const lines = content.split('\n');
  const result = [];
  let skippingQuote = false;

  for (const line of lines) {
    const isStockLine = /\*\*[A-Z0-9&.\-\s]{2,32}\*\*\s*\|/.test(line);
    const isQuote = /^>\s?/.test(line.trim());

    if (isStockLine) {
      skippingQuote = true;
      continue;
    }

    if (skippingQuote && isQuote) {
      continue;
    }

    skippingQuote = false;
    result.push(line);
  }

  return result.join('\n').trim();
}
