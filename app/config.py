from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(',') if item.strip()]


@dataclass(frozen=True)
class Settings:
    finnhub_api_key: str = os.getenv('FINNHUB_API_KEY', '')
    alpha_api_key: str = os.getenv('ALPHA_API_KEY', '')
    resend_api_key: str = os.getenv('RESEND_API_KEY', '')
    ollama_url: str = os.getenv('OLLAMA_URL', 'http://localhost:11434').rstrip('/')
    chroma_url: str = os.getenv('CHROMA_URL', 'http://localhost:8000').rstrip('/')
    chroma_collection_id: str = os.getenv('CHROMA_COLLECTION_ID', '')
    ollama_generate_model: str = os.getenv('OLLAMA_GENERATE_MODEL', 'llama3.1:8b')
    ollama_embed_model: str = os.getenv('OLLAMA_EMBED_MODEL', 'nomic-embed-text')
    email_from: str = os.getenv('EMAIL_FROM', 'Morning Briefing <briefing@lucaschen.ca>')
    email_to: str = os.getenv('EMAIL_TO', 'briefing@lucaschen.ca')
    email_bcc_raw: str = os.getenv('EMAIL_BCC', '')
    database_path: str = os.getenv('DATABASE_PATH', './data.db')
    top_ticker_delay_seconds: float = float(os.getenv('TOP_TICKER_DELAY_SECONDS', '1.0'))
    yahoo_screener_delay_seconds: float = float(os.getenv('YAHOO_SCREENER_DELAY_SECONDS', '2.0'))
    yahoo_screener_max_retries: int = int(os.getenv('YAHOO_SCREENER_MAX_RETRIES', '3'))

    @property
    def email_bcc(self) -> list[str]:
        return _split_csv(self.email_bcc_raw)


settings = Settings()
