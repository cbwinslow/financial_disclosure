# GovAnalysis Project

## Manifesto: Government Transparency Through Data

### Our Mission

To democratize access to congressional financial data by building an open-source platform that collects, analyzes, and visualizes:
- Stock trades by Members of Congress
- Financial disclosures (assets, income, liabilities)
- Campaign donations and fundraising
- Lobbying activity
- Committee memberships and relationships

### Why This Matters

1. **Transparency**: The STOCK Act requires Congress members to disclose financial transactions, but the data is scattered across multiple government websites in difficult-to-parse formats.

2. **Accountability**: By connecting the dots between donations, trades, and legislative activity, we can identify potential conflicts of interest.

3. **Research**: Journalists, researchers, and citizens need accessible data to analyze the influence of money in politics.

4. **Automation**: AI agents can help process and analyze at scale what would take humans decades.

### Core Principles

1. **Open Source**: All code is free and open. No proprietary data sources.

2. **Public Data Only**: We only use officially disclosed government data - no leaked or stolen information.

3. **Attribution**: Always credit government sources for their disclosure requirements.

4. **Accuracy**: Prioritize data integrity over speed. Validate and cross-reference where possible.

5. **Privacy**: We analyze politicians, not private citizens. Donor addresses are never stored in detail.

---

## Technical Vision

### Architecture Goals

```
┌─────────────────────────────────────────────────────────────────┐
│                        Interfaces                                │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐        │
│  │   GUI   │  │   TUI   │  │   CLI   │  │  MCP    │        │
│  └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘        │
└───────┼────────────┼────────────┼────────────┼───────────────┘
        │            │            │            │
        └────────────┴────────────┼────────────┘
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Data Layer                                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │ PostgreSQL │  │  ChromaDB  │  │  NetworkX   │             │
│  │ (Tables)   │  │ (Vectors)  │  │   (Graph)  │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
└─────────────────────────────────────────────────────────────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        ▼                        ▼                        ▼
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│  Capitol    │      │     FEC      │      │   Other     │
│  Trades    │      │  (API/Bulk)  │      │  Sources    │
│  (Stock)   │      │  (Donations) │      │ (Future)    │
└──────────────┘      └──────────────┘      └──────────────┘
```

### Data Flow

1. **Ingest**: Fetch from APIs → Parse → Validate → Store
2. **Enrich**: Add embeddings → Build relationships → Link entities
3. **Analyze**: Query → Graph traversals → NLP extraction
4. **Present**: Search → Visualize → Export

### Success Metrics

- [ ] All current Congress members tracked
- [ ] Historical trades from 2012 (STOCK Act) available
- [ ] Campaign donations 1979-present accessible
- [ ] Semantic search working across all data types
- [ ] Knowledge graph showing donor→member→trade relationships
- [ ] Real-time sync capability for new disclosures

---

## Current Status

### Completed

- [x] Project structure with Poetry
- [x] SQLAlchemy models for all entity types
- [x] CapitolTrades API client (stock trades)
- [x] FEC API client (donations)
- [x] FEC Bulk data downloader (all historical data)
- [x] PostgreSQL database with Alembic migrations
- [x] ChromaDB vector store integration
- [x] spaCy NLP pipeline for entity extraction
- [x] NetworkX knowledge graph builder
- [x] GUI interface (CustomTkinter)
- [x] TUI interface (Textual)
- [x] CLI with multiple commands
- [x] Unit tests for bulk data client

### In Progress

- [ ] Full test coverage
- [ ] Error handling refinement
- [ ] Documentation completeness

### Planned

- [ ] Real-time sync workers
- [ ] More data source integrations
- [ ] Web dashboard
- [ ] API server
- [ ] Data export formats (CSV, JSON, GraphML)

---

## Getting Started

### Quick Start

```bash
# Clone and install
cd gov-analysis
poetry install

# Configure
cp .env.example .env
# Edit .env with your settings

# Initialize database
python -m gov_analysis.cli init-db
python -m gov_analysis.cli register-sources

# Sync data
python -m gov_analysis.cli sync-trades --days-back 90
python -m gov_analysis.cli sync-donations --limit 1000
python -m gov_analysis.cli download-bulk-data indiv --year 2024

# Build knowledge graph
python -m gov_analysis.cli build-graph
python -m gov_analysis.cli vectorize transaction

# Launch interface
python -m gov_analysis.main gui    # GUI
python -m gov_analysis.main tui     # Terminal UI
```

### Data Sources

| Source | Type | API Key | Records |
|--------|------|---------|---------|
| CapitolTrades | Stock Trades | None | ~50K |
| FEC API | Donations | Free | Limited |
| FEC Bulk | All Historical | None | Millions |

---

*Last Updated: March 2026*
*Version: 0.1.0*
