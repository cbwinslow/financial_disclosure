# Project Roadmap & Tasks

## Current Status: Phase 1 Complete, Phase 2 In Progress

## Phase 1: Foundation (✅ Complete)

- [x] Project structure with Poetry
- [x] SQLAlchemy models
- [x] Database migrations
- [x] CapitolTrades API client
- [x] FEC API client
- [x] FEC Bulk data downloader
- [x] CLI interface (Typer)
- [x] TUI interface (Textual)
- [x] GUI interface (CustomTkinter)
- [x] Basic NLP processing
- [x] Knowledge graph basics

## Phase 2: Data Ingestion (🔲 In Progress)

### High Priority

- [ ] Complete FEC bulk data parsing for all file types
  - [x] Individual contributions (indiv)
  - [x] Committees (cm)
  - [ ] Candidate summaries
  - [ ] PAC contributions (pas2)
  - [ ] Operating expenditures (oppexp)
  - [ ] Independent expenditures (ie)
  - [ ] Loans
  - [ ] Candidate-committee linkages (ccl)

- [ ] Implement House Financial Disclosure scraper
  - [ ] Scrape disclosure portal
  - [ ] Parse PDF forms
  - [ ] Extract stock transactions
  - [ ] Extract assets/liabilities

- [ ] Implement Senate Financial Disclosure scraper
  - [ ] Scrape Senate disclosures
  - [ ] Parse PDF forms

- [ ] Fix test fixtures and increase coverage

### Medium Priority

- [ ] Add more CLI commands for bulk operations
- [ ] Add incremental sync (only new records)
- [ ] Add data validation and cleaning
- [ ] Add duplicate detection

## Phase 3: Analysis (🔲 Planned)

- [ ] Full vector embedding pipeline
  - [ ] Generate embeddings for all records
  - [ ] Optimize semantic search
  - [ ] Add cross-entity search

- [ ] Enhanced knowledge graph
  - [ ] Graph export to GraphML
  - [ ] Interactive visualization
  - [ ] Relationship scoring

- [ ] Anomaly detection
  - [ ] Unusual trade patterns
  - [ ] Suspicious donation patterns
  - [ ] Late filings

- [ ] Industry classification
  - [ ] Classify stocks by sector
  - [ ] Classify donors by industry
  - [ ] Track industry influence

## Phase 4: Platform (🔲 Future)

- [ ] Web dashboard
  - [ ] Flask/FastAPI backend
  - [ ] React/Vue frontend
  - [ ] Interactive charts

- [ ] REST API server
  - [ ] Authentication
  - [ ] Rate limiting
  - [ ] API documentation

- [ ] Real-time features
  - [ ] WebSocket notifications
  - [ ] New filing alerts
  - [ ] Email/webhook notifications

- [ ] Multi-user support
  - [ ] User accounts
  - [ ] Saved searches
  - [ ] Custom dashboards

## Known Issues to Fix

### Bugs

- [ ] LSP type errors in clients.py (SQLAlchemy column typing)
- [ ] LSP type errors in services.py
- [ ] Test fixture scope issues in test_bulk_data.py

### Missing Features

- [ ] Proper error recovery in GUI
- [ ] Progress bars in all async operations
- [ ] Comprehensive logging

## External Data Sources (Planned)

| Source | Status | Notes |
|--------|--------|-------|
| CapitolTrades | ✅ Working | Stock trades |
| FEC API | ✅ Working | Real-time donations |
| FEC Bulk | ✅ Working | Historical data |
| House Disclosure | 🔲 Planned | PDF scraping needed |
| Senate Disclosure | 🔲 Planned | PDF scraping needed |
| OpenSecrets | 🔲 Planned | Money in politics |
| GovTrack | 🔲 Planned | Legislative history |

## Acceptance Criteria

Before Phase 2 completion:

1. [ ] All FEC bulk file types can be downloaded
2. [ ] All bulk data can be parsed and stored
3. [ ] House disclosures can be scraped and parsed
4. [ ] At least 100,000 stock trades in database
5. [ ] At least 1,000,000 donations in database
6. [ ] Tests pass for core functionality

Before Phase 3 completion:

1. [ ] All records have vector embeddings
2. [ ] Semantic search returns relevant results
3. [ ] Knowledge graph shows relationships
4. [ ] Basic anomaly detection works

Before Phase 4 completion:

1. [ ] Web dashboard is functional
2. [ ] API server is operational
3. [ ] Real-time notifications work

---
*Last Updated: March 2026*
