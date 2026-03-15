# Quickstart Guide

Get GovAnalysis running in 5 minutes.

## Prerequisites

- Python 3.11+
- PostgreSQL (or use SQLite for testing)
- Poetry (`pip install poetry`)

## Step 1: Install

```bash
cd financial_disclosure
poetry install
```

## Step 2: Configure

```bash
cp .env.example .env
```

Edit `.env`:
```bash
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/gov_analysis
VECTOR_DB_PATH=./data/vector_db
# Optional: FEC_API_KEY=your_free_key_from_fec.gov
```

## Step 3: Initialize Database

```bash
python -m gov_analysis.main cli
# Or run directly:
python -m gov_analysis.cli init-db
python -m gov_analysis.cli register-sources
```

## Step 4: Sync Data

```bash
# Get stock trades (last 90 days)
python -m gov_analysis.cli sync-trades --days-back 90 --limit 100

# Get FEC donations
python -m gov_analysis.cli sync-donations --limit 100

# Download FEC bulk data (larger, more complete)
python -m gov_analysis.cli download-bulk-data indiv --year 2024
```

## Step 5: Run Interface

```bash
# GUI (recommended for first-time)
python -m gov_analysis.main gui

# Terminal UI
python -m gov_analysis.main tui
```

## What Now?

| Task | Command |
|------|---------|
| Search data | `python -m gov_analysis.cli search "Apple stock"` |
| Build knowledge graph | `python -m gov_analysis.cli build-graph` |
| Vectorize for search | `python -m gov_analysis.cli vectorize transaction` |
| View all CLI commands | `python -m gov_analysis.cli --help` |

## Troubleshooting

### "Database connection failed"
- Ensure PostgreSQL is running
- Check DATABASE_URL in .env

### "No module named 'gov_analysis'"
- Run from project root
- Try: `PYTHONPATH=. python -m gov_analysis.main cli`

### "FEC API rate limit"
- Get a free API key at https://api.open.fec.gov/developers/
- Add to .env: `FEC_API_KEY=your_key`

## Next Steps

- Read `docs/ARCHITECTURE.md` for system design
- Read `docs/DATA_SOURCES.md` for API details
- Read `docs/PROJECT_GOALS.md` for roadmap

---
*Last Updated: March 2026*
