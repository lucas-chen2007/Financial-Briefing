# Morning Brief Python Pipeline

Local Python replacement for the three n8n workflows:
- Data Scraper
- Feature Builder
- Morning Financial Briefing

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.main all
```

## Commands

```bash
python -m app.main scrape
python -m app.main feature
python -m app.main briefing
python -m app.main all
```

## Notes

- This project expects Ollama and Chroma to already be running locally.
- SQLite replaces n8n data tables.
- The `.env` is prefilled from your current n8n configuration.
