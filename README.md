# Morning Brief Python Pipeline

Local Python replacement for the three n8n workflows:
- Data Scraper
- Feature Builder
- Morning Financial Briefing

## Run locally

```bash
uv sync
uv run python -m app.main all
```

## Commands

```bash
uv run python -m app.main scrape
uv run python -m app.main feature
uv run python -m app.main briefing
uv run python -m app.main all
```

## Notes

- This project expects Ollama and Chroma to already be running locally.
- SQLite replaces n8n data tables.
- The `.env` is prefilled from your current n8n configuration.
