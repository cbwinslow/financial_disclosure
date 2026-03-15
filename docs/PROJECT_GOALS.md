# GovAnalysis Project Goals & Objectives

## Project Vision

GovAnalysis is an open-source platform for tracking and analyzing congressional financial activities, built to promote government transparency through accessible data.

## Core Goals

### 1. Data Collection
- **Stock Trades**: Fetch and store all congressional stock trades from CapitolTrades API (STOCK Act filings)
- **Financial Disclosures**: Store annual financial disclosure reports from House and Senate
- **Campaign Donations**: Track all campaign contributions via FEC API and bulk data
- **Entity Relationships**: Build knowledge graphs connecting members, donors, trades, and industries

### 2. Data Accessibility
- Multiple interfaces: CLI, TUI, GUI for different user needs
- Vector search for semantic queries
- Database search for exact lookups
- Export capabilities (CSV, JSON, GraphML)

### 3. Analysis Capabilities
- NLP entity extraction using spaCy
- Knowledge graph construction with NetworkX
- Relationship mapping (donor → member → trade)
- Industry classification of trades and donors

## Objectives by Data Source

### CapitolTrades (Stock Trades)
| Objective | Status | Priority |
|-----------|--------|----------|
| Fetch recent trades | ✅ Complete | Critical |
| Historical trade sync | ✅ Complete | High |
| Ticker-based filtering | ✅ Complete | High |
| Member-based filtering | ✅ Complete | High |

### FEC API (Real-time Donations)
| Objective | Status | Priority |
|-----------|--------|----------|
| Contribution search | ✅ Complete | Critical |
| Candidate lookup | ✅ Complete | High |
| Committee lookup | ✅ Complete | High |
| Rate limit handling | ✅ Complete | High |

### FEC Bulk Data (Historical)
| Objective | Status | Priority |
|-----------|--------|----------|
| Download all file types | ✅ Complete | Critical |
| Stream parsing | ✅ Complete | Critical |
| Database sync | ✅ Complete | High |
| Incremental updates | 🔲 Planned | Medium |

### Financial Disclosures (House/Senate)
| Objective | Status | Priority |
|-----------|--------|----------|
| House disclosure scraping | 🔲 Planned | High |
| Senate disclosure scraping | 🔲 Planned | High |
| PDF parsing | 🔲 Planned | High |
| Transaction extraction | 🔲 Planned | High |

## Technical Objectives

### Database Layer
- [x] PostgreSQL with SQLAlchemy
- [x] Alembic migrations
- [x] Data models for all entities

### Vector Store
- [x] ChromaDB integration
- [ ] Embedding generation for all records
- [ ] Semantic search optimization

### Knowledge Graph
- [x] NetworkX integration
- [ ] Graph export to GraphML
- [ ] Interactive visualization

### Interfaces
- [x] CLI with Typer
- [x] TUI with Textual
- [x] GUI with CustomTkinter

## Success Metrics

| Metric | Target | Current |
|--------|--------|---------|
| Congress members tracked | 540 | 0 |
| Stock trades in DB | 100,000+ | 0 |
| Donations in DB | 1,000,000+ | 0 |
| Disclosure documents | 10,000+ | 0 |
| Vector embeddings | All records | 0 |

## Roadmap

### Phase 1: Foundation (Complete)
- Project setup and structure
- Database models and migrations
- API clients for CapitolTrades and FEC
- Bulk data downloader
- CLI, TUI, GUI interfaces

### Phase 2: Data Ingestion (In Progress)
- Complete FEC bulk data parsing
- Implement House disclosure scraper
- Implement Senate disclosure scraper
- Build automated sync workers

### Phase 3: Analysis (Planned)
- Full vector embedding pipeline
- Knowledge graph visualization
- Anomaly detection for trades/donations
- Industry/sector classification

### Phase 4: Platform (Future)
- Web dashboard
- REST API server
- Multi-user support
- Real-time notifications

## Non-Goals

- **Private Data**: We only use publicly disclosed government data
- **Leaked Information**: No leaked or stolen data
- **Surveillance**: This is for transparency, not surveillance of private citizens
- **Commercial Use**: Not intended for trading or investment advice

## Contact & Governance

This is an open-source project. Contributions welcome.

---
*Last Updated: March 2026*
