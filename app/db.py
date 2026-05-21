from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any

from .config import settings


@contextmanager
def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(
            '''
            CREATE TABLE IF NOT EXISTS market (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                symbol TEXT NOT NULL,
                price REAL,
                change_value REAL,
                change_percent REAL,
                high REAL,
                low REAL,
                open REAL,
                prev_close REAL
            );

            CREATE TABLE IF NOT EXISTS raw_stocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                ticker TEXT NOT NULL,
                price REAL,
                change_value REAL,
                change_percent REAL,
                high REAL,
                low REAL,
                open REAL,
                previous_close REAL
            );

            CREATE TABLE IF NOT EXISTS news (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                title TEXT,
                content TEXT
            );

            CREATE TABLE IF NOT EXISTS macro_features (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                spy_change REAL,
                vix_change REAL,
                tlt_change REAL,
                risk_on_score INTEGER
            );

            CREATE TABLE IF NOT EXISTS data (
                id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                market TEXT NOT NULL,
                ranked_stocks TEXT NOT NULL,
                signals TEXT NOT NULL,
                news TEXT NOT NULL
            );
            '''
        )


def insert_market_rows(rows: list[dict[str, Any]]) -> None:
    with get_connection() as conn:
        conn.executemany(
            '''
            INSERT INTO market (
                timestamp, symbol, price, change_value, change_percent,
                high, low, open, prev_close
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            [
                (
                    row['timestamp'], row['symbol'], row.get('price'), row.get('change_value'),
                    row.get('change_percent'), row.get('high'), row.get('low'),
                    row.get('open'), row.get('prev_close')
                )
                for row in rows
            ],
        )


def insert_raw_stock_rows(rows: list[dict[str, Any]]) -> None:
    with get_connection() as conn:
        conn.executemany(
            '''
            INSERT INTO raw_stocks (
                timestamp, ticker, price, change_value, change_percent,
                high, low, open, previous_close
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            [
                (
                    row['timestamp'], row['ticker'], row.get('price'), row.get('change_value'),
                    row.get('change_percent'), row.get('high'), row.get('low'),
                    row.get('open'), row.get('prev_close')
                )
                for row in rows
            ],
        )


def insert_news_rows(rows: list[dict[str, Any]]) -> None:
    with get_connection() as conn:
        conn.executemany(
            'INSERT INTO news (timestamp, title, content) VALUES (?, ?, ?)',
            [(row.get('timestamp'), row.get('title'), row.get('content')) for row in rows],
        )


def insert_macro_feature(row: dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            '''
            INSERT INTO macro_features (timestamp, spy_change, vix_change, tlt_change, risk_on_score)
            VALUES (?, ?, ?, ?, ?)
            ''',
            (
                row['timestamp'], row.get('spy_change'), row.get('vix_change'),
                row.get('tlt_change'), row.get('risk_on_score'),
            ),
        )


def upsert_data_row(row: dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            '''
            INSERT INTO data (id, timestamp, market, ranked_stocks, signals, news)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                timestamp=excluded.timestamp,
                market=excluded.market,
                ranked_stocks=excluded.ranked_stocks,
                signals=excluded.signals,
                news=excluded.news
            ''',
            (
                row['id'], row['timestamp'], row['market'], row['ranked_stocks'],
                row['signals'], row['news'],
            ),
        )


def get_latest_data_row() -> dict[str, Any] | None:
    with get_connection() as conn:
        result = conn.execute(
            'SELECT id, timestamp, market, ranked_stocks, signals, news FROM data ORDER BY timestamp DESC LIMIT 1'
        ).fetchone()
    return dict(result) if result else None


def delete_old_data_rows(days: int = 7) -> int:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    with get_connection() as conn:
        cursor = conn.execute('DELETE FROM data WHERE timestamp < ?', (cutoff,))
        return cursor.rowcount


def get_all_market_rows() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            '''
            SELECT timestamp, symbol, price, change_value, change_percent,
                   high, low, open, prev_close
            FROM market
            ORDER BY timestamp DESC
            '''
        ).fetchall()
    return [dict(row) for row in rows]


def deserialize_data_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        **row,
        'market': json.loads(row['market']),
        'ranked_stocks': json.loads(row['ranked_stocks']),
        'signals': json.loads(row['signals']),
    }
