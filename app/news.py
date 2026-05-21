from __future__ import annotations

from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import feedparser

FEEDS = [
    'https://www.ft.com/?format=rss',
    'https://www.cnbc.com/id/100003114/device/rss/rss.html',
    'https://finance.yahoo.com/news/rssindex',
    'https://feeds.marketwatch.com/marketwatch/topstories',
    'https://feeds.marketwatch.com/marketwatch/marketpulse/',
    'https://www.investing.com/rss/news_25.rss',
    'https://www.investing.com/rss/news_11.rss',
    'https://rss.nytimes.com/services/xml/rss/nyt/Business.xml',
    'https://rss.nytimes.com/services/xml/rss/nyt/Economy.xml',
]


def _safe_datetime(entry: dict[str, Any]) -> datetime | None:
    for key in ('published', 'pubDate', 'updated', 'timestamp'):
        value = entry.get(key)
        if value:
            try:
                parsed = parsedate_to_datetime(str(value))
            except Exception:
                try:
                    parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
                except ValueError:
                    continue

            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
    return None


def _is_recent(entry: dict[str, Any], *, days: int = 3) -> bool:
    published_at = _safe_datetime(entry)
    if published_at is None:
        return False
    return published_at >= datetime.now(timezone.utc) - timedelta(days=days)


def _entry_text(entry: dict[str, Any]) -> str:
    title = str(entry.get('title', ''))
    snippet = str(entry.get('summary', '') or entry.get('contentSnippet', '') or '')
    content = ''
    if entry.get('content'):
        content = ' '.join(part.get('value', '') for part in entry['content'] if isinstance(part, dict))
    return f'{title} {snippet} {content}'.lower()


def _is_relevant(entry: dict[str, Any]) -> bool:
    text = _entry_text(entry)
    keywords = [
        'inflation', 'rate', 'fed', 'yield', 'economy', 'gdp',
        'market', 'stocks', 'bond', 'treasury', 'volatility',
        'earnings', 'revenue', 'guidance', 'tech', 'energy',
        'oil', 'commodity', 'currency', 'dollar',
    ]
    return any(keyword in text for keyword in keywords)


def _classify_source(link: str) -> str:
    link = link.lower()
    if 'ft.com' in link:
        return 'HIGH SIGNAL - MACRO'
    if 'nytimes' in link:
        return 'HIGH SIGNAL - NARRATIVE'
    if 'cnbc' in link:
        return 'MARKET MOVE'
    if 'investing' in link:
        return 'MARKET DATA'
    return 'GENERAL'


def fetch_news_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for url in FEEDS:
        feed = feedparser.parse(url)
        for entry in feed.entries:
            item = {
                'title': str(entry.get('title', '')),
                'content': str(entry.get('summary', '') or entry.get('description', '') or ''),
                'timestamp': entry.get('published') or entry.get('updated') or entry.get('pubDate') or '',
                'link': str(entry.get('link', '')),
                'author': str(entry.get('author', '') or entry.get('creator', '') or ''),
            }
            rows.append(item)
    return rows


def build_combined_news_text(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], str]:
    filtered = [row for row in rows if _is_relevant(row) and _is_recent(row)]

    seen: set[str] = set()
    deduped: list[dict[str, str]] = []
    for row in filtered:
        title_key = row['title'].strip().lower()
        if title_key in seen:
            continue
        seen.add(title_key)
        deduped.append(row)

    deduped.sort(
        key=lambda row: _safe_datetime(row) or parsedate_to_datetime('Thu, 01 Jan 1970 00:00:00 GMT'),
        reverse=True,
    )
    limited = deduped[:30]

    parts: list[str] = []
    for row in limited:
        parts.append(
            f"[{_classify_source(row['link'])}]\n"
            f"Date: {row['timestamp']}\n"
            f"Author: {row['author']}\n"
            f"Title: {row['title']}\n\n"
            f"Summary: {row['content']}"
        )
    combined = '\n\n---\n\n'.join(parts)[:12000]
    news_rows = [
        {'timestamp': row['timestamp'], 'title': row['title'], 'content': row['content']}
        for row in deduped
    ]
    return news_rows, combined
