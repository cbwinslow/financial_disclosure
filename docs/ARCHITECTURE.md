# Architecture Documentation

## Overview

GovAnalysis is a Python-based data pipeline that collects, processes, and analyzes US government financial disclosure data. The system uses a modular architecture with clear separation between data ingestion, storage, and presentation layers.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Interfaces                                      │
├─────────────────┬─────────────────┬─────────────────┬─────────────────────────┤
│    GUI         │      TUI       │      CLI        │      MCP Server        │
│ (CustomTkinter)│  (Textual)     │    (Typer)      │   (Future/Optional)    │
└────────┬────────┴────────┬────────┴────────┬────────┴──────────┬────────────┘
         │                │                │                   │
         └────────────────┴────────────────┴───────────────────┘
                                         │
                                         ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            Core Services                                      │
├─────────────────┬─────────────────┬─────────────────┬─────────────────────────┤
│  cli.py         │  ingestion/     │    nlp/        │      graph/            │
│  (Commands)     │  services.py   │   processor.py  │    knowledge.py       │
│                 │                │                 │                        │
│  - init_db     │  - Member      │  - NLPProcessor │   - KnowledgeGraph    │
│  - sync_trades │  - Transaction │  - EntityLinker │   - EntityRelationships│
│  - sync_donate │  - Donation   │  - Relationship │   - NetworkX          │
│  - download    │  - Disclosure  │    Extractor    │                        │
└────────┬────────┴────────┬────────┴────────┬────────┴────────┬────────────────┘
         │                │                │                │
         └────────────────┴────────────────┴────────────────┘
                                         │
                                         ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Data Layer                                      │
├─────────────────┬─────────────────┬──────────────────────────────────────────┤
│  PostgreSQL      │   ChromaDB     │              File System               │
│                 │                │                                            │
│  Tables:        │  Collections:   │  data/                                    │
│  - members      │  - gov_analysis│    - fec_bulk/    (downloaded CSVs)      │
│  - transactions │  - transactions │    - vector_db/   (Chroma data)          │
│  - donations    │  - donations   │    - knowledge_graph.json               │
│  - disclosures │  - disclosures │                                            │
│  - committees  │                │                                            │
│  - relationships│               │                                            │
└─────────────────┴────────────────┴──────────────────────────────────────────┘
         │
         └───────────────────────┬───────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          External Data Sources                               │
├─────────────────┬─────────────────┬──────────────────────────────────────────┤
│ CapitolTrades   │   FEC API       │           FEC Bulk Downloads             │
│                 │                 │                                            │
│ Stock trades    │ Donations       │ All historical data:                      │
│ - Real-time    │ - Real-time     │ - Candidates (1979-present)               │
│ - Free         │ - API key      │ - Committees (1979-present)              │
│ - REST API     │ - REST API     │ - Contributions (1979-present)            │
│                 │                 │ - Expenditures (1979-present)           │
└─────────────────┴─────────────────┴──────────────────────────────────────────┘
```

## Component Details

### 1. Data Sources (`mcp/`)

#### `clients.py` - API Clients
- **CapitolTradesClient**: Fetches congressional stock trades
  - Async HTTP client using httpx
  - Rate limiting with tenacity retry
  - Progress callbacks
- **FECClient**: FEC OpenFEC API integration
  - Candidate search
  - Committee finances
  - Contribution data

#### `bulk_data.py` - Bulk Downloads
- **FECBulkDataClient**: Downloads FEC bulk data files
  - Supports 11 data types
  - Stream-parse large CSVs
  - No API key required
  - Progress tracking

### 2. Data Models (`models/`)

| Model | Purpose | Key Fields |
|-------|---------|------------|
| Member | Congress members | name, party, chamber, state, district |
| StockTransaction | Trades | member_id, ticker, amount, date |
| Donation | Campaign contributions | member_id, amount, donor, employer |
| FinancialDisclosure | Annual reports | member_id, year, filing_type |
| Committee | Campaign committees | fec_id, name, type, finances |
| EntityRelationship | Graph edges | source→target, relationship_type |

### 3. Ingestion (`ingestion/`)

Services that sync API data to database:
- **MemberIngestionService**: Create/find members
- **TransactionIngestionService**: Sync stock trades
- **DonationIngestionService**: Sync FEC donations
- **DisclosureIngestionService**: Sync financial reports

### 4. Analysis (`nlp/`, `graph/`)

- **NLPProcessor**: spaCy-based text analysis
  - Entity extraction (persons, orgs, money)
  - Sentiment analysis
  - Keyword extraction
  
- **KnowledgeGraph**: NetworkX-based relationship mapping
  - Member→Trade relationships
  - Member→Donor relationships
  - Industry classification

### 5. Storage (`db/`)

- **database.py**: SQLAlchemy configuration
  - PostgreSQL connection
  - Session management
  - Migration support

- **vector_store.py**: ChromaDB integration
  - Document chunking
  - Semantic search
  - Embedding generation

### 6. Interfaces (`interface/`)

- **gui.py**: CustomTkinter GUI
  - Member/trade/donation browsing
  - Search functionality
  - Data sync controls

- **tui.py**: Textual terminal UI
  - Keyboard navigation
  - Data tables
  - Quick actions

---

## Database Schema

```sql
-- Core entities
members                    -- Congress members
stock_transactions         -- Stock trades (STOCK Act)
donations                  -- Campaign contributions
financial_disclosures      -- Annual reports
committees                -- Campaign committees

-- Relationships
entity_relationships      -- Graph edges
committee_memberships      -- Committee assignments

-- Metadata
data_sources              -- Track sync status
states                    -- US states
```

---

## Configuration

Environment variables (`.env`):

```bash
DATABASE_URL=postgresql://user:pass@host:5432/gov_analysis
VECTOR_DB_PATH=./data/vector_db
FEC_API_KEY=your_fec_key  # Optional, for higher rate limits
SPACY_MODEL=en_core_web_sm
```

---

## Data Flow Examples

### 1. Sync Stock Trades
```
CLI → CapitolTradesClient → parse JSON → TransactionIngestionService → PostgreSQL
```

### 2. Search Donations
```
GUI Search → VectorStore (ChromaDB) → Return results
         → OR PostgreSQL LIKE query → Return results
```

### 3. Build Knowledge Graph
```
PostgreSQL (all tables) → KnowledgeGraph (NetworkX) → JSON export → Cytoscape.js
```

### 4. NLP Analysis
```
Disclosure PDF → text extraction → NLPProcessor → entities → EntityRelationship table
```

---

## Error Handling

- **Retry Logic**: Tenacity with exponential backoff (3 attempts)
- **Rate Limiting**: Detection and wait for FEC API limits
- **Network Errors**: Graceful degradation, continue with cached data
- **Validation**: Pydantic models for API response validation

---

## Dependencies

### Core
- sqlalchemy - ORM
- pydantic - Data validation
- httpx - Async HTTP
- requests - Sync HTTP

### Database
- psycopg2 - PostgreSQL driver
- alembic - Migrations
- chromadb - Vector store

### Analysis
- spacy - NLP
- networkx - Graph analysis

### Interface
- customtkinter - GUI
- textual - TUI
- typer - CLI

---

*Last Updated: March 2026*
