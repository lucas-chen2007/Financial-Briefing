from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

import requests

from .config import settings

INDEX_SYMBOLS = ['EWC', 'GLD', 'USO', 'VIXY', 'TLT', 'VWO', 'VEA', 'QQQ', 'SPY']
YAHOO_SCREENER_URLS = [
    'https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?count=50&scrIds=most_actives',
    'https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?count=50&scrIds=day_losers',
    'https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?count=50&scrIds=day_gainers',
]
YAHOO_HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/124.0.0.0 Safari/537.36'
    ),
    'Accept': 'application/json,text/plain,*/*',
}


def _raise_for_status(response: requests.Response) -> None:
    response.raise_for_status()


def _retry_after_seconds(response: requests.Response, fallback_seconds: float) -> float:
    retry_after = response.headers.get('Retry-After')
    if not retry_after:
        return fallback_seconds
    try:
        return max(float(retry_after), fallback_seconds)
    except ValueError:
        return fallback_seconds


def _get_yahoo_json(session: requests.Session, url: str) -> dict[str, Any]:
    delay_seconds = max(settings.yahoo_screener_delay_seconds, 0.0)
    max_retries = max(settings.yahoo_screener_max_retries, 0)
    last_error: requests.HTTPError | None = None

    for attempt in range(max_retries + 1):
        response = session.get(url, timeout=30)
        try:
            _raise_for_status(response)
            return response.json()
        except requests.HTTPError as exc:
            last_error = exc
            if response.status_code != 429 or attempt >= max_retries:
                break
            wait_seconds = _retry_after_seconds(response, delay_seconds * (attempt + 1))
            time.sleep(wait_seconds)

    if last_error is not None:
        raise last_error
    raise RuntimeError(f'Failed to fetch Yahoo screener data for {url}')


def _iso_from_unix(ts: int | float | None) -> str:
    if not ts:
        return datetime.now(timezone.utc).isoformat()
    return datetime.fromtimestamp(float(ts), tz=timezone.utc).isoformat()


def fetch_finnhub_quote(symbol: str) -> dict[str, Any]:
    response = requests.get(
        'https://finnhub.io/api/v1/quote',
        params={'symbol': symbol, 'token': settings.finnhub_api_key},
        timeout=30,
    )
    _raise_for_status(response)
    data = response.json()
    return {
        'timestamp': _iso_from_unix(data.get('t')),
        'symbol': symbol,
        'price': data.get('c', 0),
        'change_value': data.get('d', 0),
        'change_percent': data.get('dp', 0),
        'high': data.get('h', 0),
        'low': data.get('l', 0),
        'open': data.get('o', 0),
        'prev_close': data.get('pc', 0),
    }


def fetch_index_market() -> dict[str, dict[str, Any]]:
    market: dict[str, dict[str, Any]] = {}
    for symbol in INDEX_SYMBOLS:
        row = fetch_finnhub_quote(symbol)
        market[symbol] = {
            'timestamp': row['timestamp'],
            'price': row['price'],
            'change_value': row['change_value'],
            'change_percent': row['change_percent'],
            'high': row['high'],
            'low': row['low'],
            'open': row['open'],
            'prev_close': row['prev_close'],
        }
    return market


def fetch_xeqt() -> dict[str, Any]:
    response = requests.get(
        'https://www.alphavantage.co/query',
        params={
            'function': 'TIME_SERIES_DAILY',
            'symbol': 'XEQT.TO',
            'apikey': settings.alpha_api_key,
        },
        timeout=30,
    )
    _raise_for_status(response)
    data = response.json()
    series = data['Time Series (Daily)']
    dates = list(series.keys())
    today_key, previous_key = dates[0], dates[1]
    today = series[today_key]
    previous = series[previous_key]
    price = float(today['4. close'])
    prev_close = float(previous['4. close'])
    change_value = price - prev_close
    change_percent = (change_value / prev_close) * 100 if prev_close else 0.0
    return {
        'timestamp': datetime.fromisoformat(today_key).replace(tzinfo=timezone.utc).isoformat(),
        'symbol': 'XEQT',
        'price': price,
        'change_value': change_value,
        'change_percent': change_percent,
        'high': float(today['2. high']),
        'low': float(today['3. low']),
        'open': float(today['1. open']),
        'prev_close': prev_close,
    }


def fetch_yahoo_screeners() -> list[str]:
    tickers: list[str] = []
    session = requests.Session()
    session.headers.update(YAHOO_HEADERS)
    try:
        for index, url in enumerate(YAHOO_SCREENER_URLS):
            try:
                data = _get_yahoo_json(session, url)
            except requests.HTTPError:
                return []

            quotes = data.get('finance', {}).get('result', [{}])[0].get('quotes', [])
            for quote in quotes:
                symbol = quote.get('symbol')
                if symbol:
                    tickers.append(symbol)

            if (
                settings.yahoo_screener_delay_seconds > 0
                and index < len(YAHOO_SCREENER_URLS) - 1
            ):
                time.sleep(settings.yahoo_screener_delay_seconds)
    finally:
        session.close()

    unique = list(dict.fromkeys(tickers))
    return unique[:100]


def fetch_top_ticker_rows(tickers: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, ticker in enumerate(tickers):
        quote = fetch_finnhub_quote(ticker)
        rows.append(
            {
                'timestamp': quote['timestamp'],
                'ticker': ticker,
                'price': quote['price'],
                'change_value': quote['change_value'],
                'change_percent': quote['change_percent'],
                'high': quote['high'],
                'low': quote['low'],
                'open': quote['open'],
                'prev_close': quote['prev_close'],
            }
        )
        if settings.top_ticker_delay_seconds > 0 and index < len(tickers) - 1:
            time.sleep(settings.top_ticker_delay_seconds)
    return rows


def rank_stocks(raw_stock_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ranked = [
        {
            'ticker': row['ticker'],
            'change': row.get('change_percent') or 0,
            'magnitude': abs(row.get('change_percent') or 0),
        }
        for row in raw_stock_rows
    ]
    ranked.sort(key=lambda item: item['magnitude'], reverse=True)
    return ranked


def market_rows_from_market_dict(market: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for symbol, data in market.items():
        rows.append(
            {
                'timestamp': data['timestamp'],
                'symbol': symbol,
                'price': data['price'],
                'change_value': data['change_value'],
                'change_percent': data['change_percent'],
                'high': data['high'],
                'low': data['low'],
                'open': data['open'],
                'prev_close': data['prev_close'],
            }
        )
    return rows
