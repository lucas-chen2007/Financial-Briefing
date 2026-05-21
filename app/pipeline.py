from __future__ import annotations

from .briefing import build_today_context, generate_briefing
from .chroma_client import embed_text, query_similar_context, upsert_document
from .db import (
    delete_old_data_rows,
    deserialize_data_row,
    get_latest_data_row,
    init_db,
    insert_market_rows,
    insert_news_rows,
    insert_raw_stock_rows,
    upsert_data_row,
)
from .emailer import send_briefing_email
from .features import compute_and_store_features
from .market_data import (
    fetch_index_market,
    fetch_top_ticker_rows,
    fetch_xeqt,
    fetch_yahoo_screeners,
    market_rows_from_market_dict,
    rank_stocks,
)
from .news import build_combined_news_text, fetch_news_rows
from .signals import build_chroma_document, build_data_row, compute_signals


def run_data_scraper() -> dict:
    init_db()

    market = fetch_index_market()
    xeqt = fetch_xeqt()
    market['XEQT'] = {
        'timestamp': xeqt['timestamp'],
        'price': xeqt['price'],
        'change_value': xeqt['change_value'],
        'change_percent': xeqt['change_percent'],
        'high': xeqt['high'],
        'low': xeqt['low'],
        'open': xeqt['open'],
        'prev_close': xeqt['prev_close'],
    }

    tickers = fetch_yahoo_screeners()
    raw_stock_rows = fetch_top_ticker_rows(tickers)
    ranked_stocks = rank_stocks(raw_stock_rows)
    signals = compute_signals(market, ranked_stocks)

    raw_news_rows = fetch_news_rows()
    news_rows, combined_news_text = build_combined_news_text(raw_news_rows)

    market_rows = market_rows_from_market_dict(market)
    insert_market_rows(market_rows)
    insert_raw_stock_rows(raw_stock_rows)
    insert_news_rows(news_rows)

    timestamp = market_rows[0]['timestamp'] if market_rows else xeqt['timestamp']
    data_row = build_data_row(timestamp, market, ranked_stocks, signals, combined_news_text)
    upsert_data_row(data_row)

    chroma_doc = build_chroma_document(timestamp=timestamp, signals=signals)
    embedding = embed_text(chroma_doc['document'])
    upsert_document(doc_id=chroma_doc['id'], document=chroma_doc['document'], embedding=embedding)

    deleted_rows = delete_old_data_rows(days=7)
    feature = compute_and_store_features()

    return {
        'timestamp': timestamp,
        'market': market,
        'ranked_stocks': ranked_stocks,
        'signals': signals,
        'news': combined_news_text,
        'deleted_rows': deleted_rows,
        'feature': feature,
    }


def run_feature_builder() -> dict:
    init_db()
    return compute_and_store_features()


def run_briefing(send_email: bool = True) -> dict:
    init_db()
    latest_row = get_latest_data_row()
    if not latest_row:
        raise RuntimeError('No data row found. Run scrape first.')

    data = deserialize_data_row(latest_row)
    today_context, xeqt = build_today_context(data)
    query_embedding = embed_text(today_context)
    chroma_context = query_similar_context(query_embedding, n_results=3)
    briefing = generate_briefing(today_context=today_context, chroma_context=chroma_context, xeqt=xeqt)

    email_result = None
    if send_email:
        email_result = send_briefing_email(briefing)

    return {
        'briefing': briefing,
        'today_context': today_context,
        'chroma_context': chroma_context,
        'xeqt': xeqt,
        'email_result': email_result,
    }


def run_all() -> dict:
    import logging
    from datetime import datetime
    log_filename = datetime.now().strftime("morningbrief_%Y-%m-%d.log")
    logging.basicConfig(
        filename=log_filename,
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(message)s',
    )
    logging.info("Starting full 'all' workflow.")
    try:
        logging.info("Running data scraper...")
        scrape = run_data_scraper()
        logging.info("Data scraper completed.")
        logging.info("Running briefing...")
        briefing = run_briefing(send_email=True)
        logging.info("Briefing completed.")
        logging.info("All workflow completed successfully.")
        return {'scrape': scrape, 'briefing': briefing}
    except Exception as e:
        logging.exception(f"Error in 'all' workflow: {e}")
        raise
