# Data Dictionary

This document details all database models and their fields.

## Entity Relationship Diagram

```
┌─────────────┐     ┌─────────────────┐     ┌─────────────┐
│   Member    │────<│ StockTransaction│<────│    Ticker   │
│  (Congress) │     └─────────────────┘     └─────────────┘
└─────────────┘            │
       │                   │
       │                   │ (via Disclosure)
       │                   ▼
       │            ┌────────────────┐
       │            │FinancialDiscl │
       │            └────────────────┘
       │
       │ (receives)
       ▼
┌─────────────┐     ┌─────────────────┐
│  Donation   │────<│   Committee    │
└─────────────┘     └─────────────────┘
       │
       ▼
┌─────────────────────┐
│ EntityRelationship  │ (Knowledge Graph)
└─────────────────────┘
```

## Models

### Member

Congress members (Representatives and Senators).

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| first_name | String(100) | First name |
| last_name | String(100) | Last name |
| full_name | String(255) | Full display name |
| party | String(10) | D, R, I |
| chamber | String(20) | House, Senate |
| state | String(2) | State code |
| district | Integer | House district (1-50) |
| bicicle_id | String | CapitolTrades member ID |
| fec_candidate_id | String | FEC candidate ID |
| os_id | String | OpenSecrets ID |
| created_at | DateTime | Record creation |
| updated_at | DateTime | Last update |

### StockTransaction

Stock trades reported under the STOCK Act.

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| member_id | Integer | FK to Member |
| ticker | String(20) | Stock symbol |
| security_name | String(255) | Company name |
| transaction_type | String(20) | buy, sell, exchange |
| amount_lower | Float | Lower bound ($) |
| amount_upper | Float | Upper bound ($) |
| amount_value | Float | Estimated value |
| transaction_date | Date | Date of transaction |
| filed_date | Date | Date filed |
| owner | String(20) | self, spouse, dependent |
| capital_gains | Boolean | >$200 gain |
| capitol_trades_id | String | External ID |
| raw_data | JSONB | Full API response |
| created_at | DateTime | Record creation |
| updated_at | DateTime | Last update |

### Donation

Campaign contributions from FEC data.

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| member_id | Integer | FK to Member (recipient) |
| committee_id | Integer | FK to Committee (recipient) |
| contributor_name | String(255) | Donor name |
| contributor_state | String(2) | Donor state |
| contributor_employer | String(255) | Donor employer |
| contributor_occupation | String(255) | Donor occupation |
| contribution_amount | Float | Donation amount |
| contribution_date | Date | Date of donation |
| fec_record_id | String | FEC record ID |
| raw_data | JSONB | Full API response |
| created_at | DateTime | Record creation |
| updated_at | DateTime | Last update |

### Committee

Campaign committees (PACs, parties, campaigns).

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| fec_id | String(20) | FEC committee ID |
| name | String(255) | Committee name |
| committee_type | String(10) | P, H, S, etc. |
| party | String(10) | D, R, etc. |
| candidate_id | String | Linked candidate |
| filing_frequency | String | A, M, Q, etc. |
| total_receipts | Float | Total receipts |
| total_disbursements | Float | Total spending |
| cash_on_hand | Float | Available funds |
| raw_data | JSONB | Full API response |
| created_at | DateTime | Record creation |
| updated_at | DateTime | Last update |

### FinancialDisclosure

Annual financial disclosure reports.

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| member_id | Integer | FK to Member |
| filing_type | String(50) | Annual, Periodic, etc. |
| year | Integer | Filing year |
| filing_date | Date | Date filed |
| document_url | String | PDF URL |
| raw_data | JSONB | Parsed disclosure data |
| created_at | DateTime | Record creation |
| updated_at | DateTime | Last update |

### EntityRelationship

Knowledge graph edges.

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| source_type | String(50) | Member, Donor, etc. |
| source_id | Integer | FK to source |
| target_type | String(50) | Member, Committee, etc. |
| target_id | Integer | FK to target |
| relationship_type | String(50) | donated_to, traded, employed_by |
| weight | Float | Relationship strength |
| metadata | JSONB | Additional data |
| created_at | DateTime | Record creation |

### DataSource

Tracks data source sync status.

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| name | String(100) | Source name |
| source_type | String(50) | api, bulk, scraper |
| api_endpoint | String | API URL |
| api_key_env_var | String | Env var for key |
| config | JSONB | Source configuration |
| last_sync | DateTime | Last sync time |
| record_count | Integer | Total records |
| status | String(20) | active, inactive, error |
| created_at | DateTime | Record creation |
| updated_at | DateTime | Last update |

## Indexes

| Table | Index | Fields |
|-------|-------|--------|
| members | idx_member_state | state |
| members | idx_member_bicicle | bicicle_id |
| stock_transactions | idx_trade_member | member_id |
| stock_transactions | idx_trade_ticker | ticker |
| stock_transactions | idx_trade_date | transaction_date |
| donations | idx_donation_member | member_id |
| donations | idx_donation_committee | committee_id |
| donations | idx_donation_date | contribution_date |
| committees | idx_committee_fec | fec_id |
| entity_relationships | idx_rel_source | source_type, source_id |
| entity_relationships | idx_rel_target | target_type, target_id |

## Enums

### TransactionType
- `buy`
- `sell`
- `exchange`

### Owner
- `self`
- `spouse`
- `dependent`

### Chamber
- `House`
- `Senate`

### Party
- `D` (Democrat)
- `R` (Republican)
- `I` (Independent)

### SourceType (DataSource)
- `api`
- `bulk`
- `scraper`

---
*Last Updated: March 2026*
