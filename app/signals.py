from __future__ import annotations

from typing import Any

SECTOR_MAP = {
    'NVDA': 'tech', 'AAPL': 'tech', 'MSFT': 'tech', 'AMD': 'tech', 'TSLA': 'tech',
    'JPM': 'financials', 'BAC': 'financials', 'GS': 'financials',
    'XOM': 'energy', 'CVX': 'energy',
}


def compute_signals(market: dict[str, dict[str, Any]], ranked_stocks: list[dict[str, Any]]) -> dict[str, Any]:
    top = ranked_stocks[:10]
    positives = len([stock for stock in top if stock['change'] > 0])
    negatives = len([stock for stock in top if stock['change'] < 0])
    dominant_direction = 'bullish bias' if positives > negatives else 'bearish bias'

    sector_moves: dict[str, list[float]] = {}
    for stock in top:
        sector = SECTOR_MAP.get(stock['ticker'])
        if not sector:
            continue
        sector_moves.setdefault(sector, []).append(stock['change'])

    sector_strength = {
        sector: (sum(values) / len(values))
        for sector, values in sector_moves.items()
    }

    vix = market.get('VIXY', {}).get('change_percent', 0)
    bonds = market.get('TLT', {}).get('change_percent', 0)
    oil = market.get('USO', {}).get('change_percent', 0)

    return {
        'dominant_direction': dominant_direction,
        'top_movers': top,
        'sector_strength': sector_strength,
        'risk_sentiment': 'risk-off' if vix > 0 else 'risk-on',
        'yields_direction': 'yields rising' if bonds < 0 else 'yields falling',
        'oil_direction': 'oil up' if oil > 0 else 'oil down',
    }


def build_chroma_document(timestamp: str, signals: dict[str, Any]) -> dict[str, str]:
    text = (
        f"\nMarket Direction: {signals['dominant_direction']}\n"
        f"Risk Sentiment: {signals['risk_sentiment']}\n"
        f"Yields: {signals['yields_direction']}\n\n"
        f"Top movers:\n{', '.join(item['ticker'] for item in signals['top_movers'])}\n\n"
        f"Sector Strength:\n{signals['sector_strength']}\n\n"
        f"Timestamp:\n{timestamp}\n"
    )
    return {'id': timestamp, 'document': text}


def build_data_row(timestamp: str, market: dict[str, Any], ranked_stocks: list[dict[str, Any]], signals: dict[str, Any], news_text: str) -> dict[str, Any]:
    import json

    return {
        'id': timestamp,
        'timestamp': timestamp,
        'market': json.dumps(market),
        'ranked_stocks': json.dumps(ranked_stocks),
        'signals': json.dumps(signals),
        'news': news_text or '',
    }
