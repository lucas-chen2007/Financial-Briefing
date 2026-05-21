from __future__ import annotations

from datetime import datetime
from typing import Any

from .db import get_all_market_rows, insert_macro_feature


def compute_and_store_features() -> dict[str, Any]:
    rows = get_all_market_rows()
    latest_by_symbol: dict[str, dict[str, Any]] = {}
    for row in rows:
        symbol = row['symbol']
        existing = latest_by_symbol.get(symbol)
        if existing is None:
            latest_by_symbol[symbol] = row
            continue

        if datetime.fromisoformat(row['timestamp']) > datetime.fromisoformat(existing['timestamp']):
            latest_by_symbol[symbol] = row

    spy = latest_by_symbol.get('SPY')
    vix = latest_by_symbol.get('VIXY')
    tlt = latest_by_symbol.get('TLT')

    if not spy or not vix or not tlt:
        raise RuntimeError('Missing SPY, VIXY, or TLT data in market table')

    feature = {
        'timestamp': spy['timestamp'],
        'spy_change': spy.get('change_percent'),
        'vix_change': vix.get('change_percent'),
        'tlt_change': tlt.get('change_percent'),
        'risk_on_score': int((spy.get('change_percent', 0) > 0)) + int((vix.get('change_percent', 0) < 0)) + int((tlt.get('change_percent', 0) < 0)),
    }
    insert_macro_feature(feature)
    return feature
