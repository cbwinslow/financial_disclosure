# Agent Working Guide

This document provides instructions for AI agents and developers working on the GovAnalysis project.

## Project Structure

```
financial_disclosure/
├── pyproject.toml              # Poetry config (dependencies, scripts)
├── alembic.ini               # Database migration config
├── README.md                 # Quick overview
├── .env.example              # Environment template
│
├── docs/                     # Documentation
│   ├── MANIFESTO.md         # Project vision and principles
│   ├── ARCHITECTURE.md      # System architecture
│   ├── DATA_SOURCES.md      # Data source documentation
│   ├── PROJECT_GOALS.md     # Goals and objectives
│   └── AGENT_GUIDE.md       # This file
│
├── migrations/               # Alembic database migrations
│   ├── env.py
│   └── versions/
│
├── tests/                   # Unit tests
│   ├── __init__.py
│   └── test_bulk_data.py
│
└── gov_analysis/            # Main package
    ├── __init__.py
    ├── main.py              # Entry point (chooses gui/tui/cli)
    ├── cli.py               # CLI commands (Typer)
    ├── config.py            # Settings (Pydantic)
    │
    ├── db/                  # Database layer
    │   ├── database.py      # SQLAlchemy setup
    │   └── vector_store.py  # ChromaDB integration
    │
    ├── models/              # SQLAlchemy ORM models
    │   ├── __init__.py
    │   ├── member.py        # Congress members
    │   ├── transaction.py    # Stock trades
    │   ├── donation.py      # Campaign donations
    │   ├── disclosure.py    # Financial disclosures
    │   ├── committee.py     # Campaign committees
    │   ├── relationship.py  # Entity relationships
    │   └── datasource.py    # Data source tracking
    │
    ├── mcp/                 # API clients (MCP-style)
    │   ├── __init__.py
    │   ├── clients.py       # CapitolTrades & FEC API clients
    │   └── bulk_data.py     # FEC bulk download client
    │
    ├── ingestion/           # Data ingestion services
    │   ├── __init__.py
    │   └── services.py      # Member, Transaction, Donation services
    │
    ├── nlp/                 # NLP processing
    │   ├── __init__.py
    │   └── processor.py     # spaCy NLP processor
    │
    ├── graph/               # Knowledge graph
    │   ├── __init__.py
    │   └── knowledge.py     # NetworkX knowledge graph
    │
    ├── utils/               # Utilities
    │   └── __init__.py
    │
    └── interface/           # User interfaces
        ├── __init__.py
        ├── tui.py           # Textual TUI
        └── gui.py           # CustomTkinter GUI
```

## Key Technologies

| Purpose | Technology |
|---------|------------|
| Package Manager | Poetry |
| Database | PostgreSQL + SQLAlchemy |
| Migrations | Alembic |
| Vector Store | ChromaDB |
| NLP | spaCy |
| Graph | NetworkX |
| CLI | Typer |
| TUI | Textual |
| GUI | CustomTkinter |
| HTTP | httpx (async), requests (sync) |

## Common Tasks

### Running the Application

```bash
# GUI interface
python -m gov_analysis.main gui

# Terminal UI
python -m gov_analysis.main tui

# CLI
python -m gov_analysis.main cli
```

### Database Operations

```bash
# Initialize database
python -m gov_analysis.cli init-db

# Register data sources
python -m gov_analysis.cli register-sources
```

### Data Sync

```bash
# Sync stock trades from CapitolTrades
python -m gov_analysis.cli sync-trades --days-back 90 --limit 100
python -m gov_analysis.cli sync-trades --ticker AAPL

# Sync donations from FEC API
python -m gov_analysis.cli sync-donations --limit 100

# Download FEC bulk data
python -m gov_analysis.cli download-bulk-data indiv --year 2024
python -m gov_analysis.cli download-bulk-data cm --year 2024

# Parse and sync bulk donations to database
python -m gov_analysis.cli sync-bulk-donations --year 2024 --limit 100000
```

### Analysis

```bash
# Vectorize data for search
python -m gov_analysis.cli vectorize transaction

# Search
python -m gov_analysis.cli search "tech stocks congress"

# Build knowledge graph
python -m gov_analysis.cli build-graph
```

## Important Patterns

### Adding a New API Client

1. Create client in `gov_analysis/mcp/clients.py`:
```python
class NewClient:
    def __init__(self, base_url: str, api_key: str = None):
        self.base_url = base_url
        self.api_key = api_key
    
    async def fetch_data(self, params: dict) -> list[dict]:
        # Use httpx with retry logic
        pass
```

2. Add ingestion service in `gov_analysis/ingestion/services.py`:
```python
class NewDataIngestionService:
    def __init__(self, session: Session, client: NewClient):
        self.session = session
        self.client = client
    
    async def sync(self, **kwargs) -> int:
        # Fetch and store data
        pass
```

3. Add CLI command in `gov_analysis/cli.py`:
```python
@app.command()
def sync_new_data(limit: int = 100):
    """Sync new data from API"""
    # Implementation
    pass
```

### Database Models

All models inherit from `Base` in `gov_analysis/db/database.py`:

```python
from gov_analysis.db.database import Base

class MyModel(Base):
    __tablename__ = "my_models"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
```

### Configuration

Use `gov_analysis/config.py` for settings:

```python
from gov_analysis.config import settings

# Access settings
db_url = settings.database_url
api_key = settings.fec_api_key
```

## Code Style

- Line length: 100 characters
- Type hints: Required
- Docstrings: Google style
- Testing: pytest

## Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=gov_analysis

# Run specific test file
pytest tests/test_bulk_data.py -v
```

## Known Issues

1. **LSP Type Errors**: Some SQLAlchemy column typing errors appear in IDE but don't affect runtime. These are due to SQLAlchemy's ORM type annotations.

2. **Fixture Issues**: Some tests have fixture scope issues that need addressing.

3. **Missing Dependencies**: Some imports (alembic, chromadb) may show as unresolved in IDE but work at runtime if installed.

## Environment Variables

Create `.env` file:

```bash
DATABASE_URL=postgresql://user:pass@localhost:5432/gov_analysis
VECTOR_DB_PATH=./data/vector_db
FEC_API_KEY=your_free_api_key_here
SPACY_MODEL=en_core_web_sm
```

## Getting Help

- Read `docs/MANIFESTO.md` for project vision
- Read `docs/ARCHITECTURE.md` for system design
- Read `docs/DATA_SOURCES.md` for API documentation

---
*Last Updated: March 2026*
