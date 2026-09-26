/** Normalize backend stock-card payload for StockCard component. */

export function mapApiStockCard(card) {
  if (!card) return null;
  return {
    id: card.id || `${card.symbol}-${card.status}`,
    symbol: card.symbol,
    name: card.name || card.symbol,
    sector: card.sector,
    status: card.status || 'matched',
    cmp: card.cmp,
    cmpValue: card.cmpValue,
    marketCap: card.marketCap,
    marketCapCr: card.marketCapCr,
    promoter: card.promoter,
    fii: card.fii,
    dii: card.dii,
    breakout: card.breakout,
    distance: card.distance,
    distanceAway: card.distanceAway,
    timeframe: card.timeframe,
    breakoutType: card.breakoutType,
    progress: card.progress ?? 0,
    rating: card.rating,
    conviction: card.conviction || (card.status === 'rejected' ? 'rejected' : 'watch'),
    summary: card.summary,
    screenerUrl: card.screenerUrl,
    rejectionReasons: card.rejectionReasons || [],
    breakoutTargetPct: card.breakoutTargetPct,
    breakoutPotentialPct: card.breakoutPotentialPct,
    nearBreakout: Boolean(card.nearBreakout),
    agentReasons: card.agentReasons || [],
    agentThesis: card.agentThesis || '',
    isOperatorPick: Boolean(card.isOperatorPick)
  };
}

export function mergeStockInsights(cards, insights = {}) {
  if (!insights || !cards?.length) return cards;
  return cards.map((card) => {
    const extra = insights[card.symbol];
    if (!extra) return card;
    const thesis = typeof extra === 'string' ? extra : extra.thesis || '';
    const upside =
      typeof extra === 'object' && extra.breakoutPotentialPct != null
        ? extra.breakoutPotentialPct
        : card.breakoutPotentialPct;
    return {
      ...card,
      agentThesis: thesis || card.agentThesis,
      breakoutPotentialPct: upside ?? card.breakoutPotentialPct
    };
  });
}

export function mapStockCardsPayload(payload) {
  if (!payload) {
    return { matched: [], rejectedTable: [], operatorPick: null };
  }
  const matched = (payload.matched || []).map(mapApiStockCard).filter(Boolean);
  const rejectedTable = payload.rejectedTable || [];
  const operatorPick = payload.operatorPick ? mapApiStockCard(payload.operatorPick) : matched[0] || null;
  return { matched, rejectedTable, operatorPick };
}
