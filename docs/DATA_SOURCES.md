# Data Sources Documentation

## Overview

GovAnalysis integrates with multiple US government data sources to collect congressional financial data. This document details each source, its data types, access methods, and limitations.

---

## 1. CapitolTrades

### Overview
Crowdsourced and official data on congressional stock trades, sourced from required STOCK Act filings.

### Data Provided
- **Stock Transactions**: Buy/Sell trades by Congress members
- **Timing**: Daily updates as trades are filed
- **Coverage**: 2012-present (STOCK Act effective date)

### Fields Available
| Field | Type | Description |
|-------|------|-------------|
| member | string | Congress member name |
| ticker | string | Stock ticker symbol |
| security_name | string | Company name |
| transaction_type | enum | buy, sell, exchange |
| amount_lower | float | Lower bound of amount range |
| amount_upper | float | Upper bound of amount range |
| transaction_date | date | Date of transaction |
| filed_date | date | Date filed with House/Senate |
| owner | enum | Self, spouse, dependent |

### Access
- **Type**: REST API
- **URL**: `https://www.capitoltrades.com/api`
- **Authentication**: None required
- **Rate Limit**: Reasonable use (we use 3 retries with backoff)

### Code Usage
```python
from gov_analysis.mcp.clients import CapitolTradesClient

async with CapitolTradesClient() as client:
    trades = await client.get_trades(
        days_back=90,
        limit=100,
        ticker="AAPL"
    )
```

---

## 2. FEC API (OpenFEC)

### Overview
Official Federal Election Commission API for campaign finance data.

### Data Provided
- **Candidates**: Candidate information and registration
- **Committees**: Campaign committees (PACs, parties, campaigns)
- **Contributions**: Individual and PAC donations
- **Disbursements**: Campaign spending
- **Filings**: All filed reports

### Fields Available (Contributions)
| Field | Type | Description |
|-------|------|-------------|
| contributor_name | string | Donor name |
| contributor_state | string | Donor state |
| contributor_employer | string | Donor employer |
| contributor_occupation | string | Donor occupation |
| contribution_amount | float | Donation amount |
| contribution_date | date | Date of donation |
| recipient_name | string | Recipient committee/candidate |

### Access
- **Type**: REST API
- **URL**: `https://api.open.fec.gov/v1`
- **Authentication**: Free API key required
- **Rate Limit**: 25 requests/minute (unauthenticated), higher with key

### Getting an API Key
1. Visit https://api.open.fec.gov/developers/
2. Register for an account
3. Generate API key
4. Add to `.env`: `FEC_API_KEY=your_key_here`

### Code Usage
```python
from gov_analysis.mcp.clients import FECClient

async with FECClient() as client:
    contributions = await client.get_contributions(
        limit=100,
        candidate_id="H0CA12345"
    )
```

---

## 3. FEC Bulk Data Downloads

### Overview
Complete historical data files from FEC, covering all disclosure requirements since 1979.

### Available Files

| File Type | Code | Description | Records (2024) |
|-----------|------|-------------|----------------|
| Candidates | cn | All FEC candidates | ~15,000 |
| Candidate Summary | candidate_summary | Financial summaries | ~15,000 |
| Committees | cm | All committees | ~20,000 |
| Individual Contributions | indiv | Person→Committee donations | 100M+ |
| PAC→Candidate | pas2 | PAC/party donations | 10M+ |
| Operating Expenditures | oppexp | Campaign spending | 20M+ |
| Independent Expenditures | ie | Super PAC spending | 500K+ |
| Loans | loans | Campaign loans | 1M+ |
| CCL Linkages | ccl | Candidate↔Committee | 100K+ |

### Access
- **Type**: Direct file downloads
- **URL Pattern**: `https://www.fec.gov/files/bulk-downloads/{cycle}/{file}{cycle2}.zip`
- **Authentication**: None required
- **Format**: ZIP files containing CSV files

### Cycle Years
FEC uses 2-year election cycles:
- 2025-2026 → cycle 2026
- 2023-2024 → cycle 2024
- 2021-2022 → cycle 2022
- etc.

### Code Usage
```python
from gov_analysis.mcp.bulk_data import FECBulkDataClient, BulkDataType

client = FECBulkDataClient()

# Download
files = client.download_cycle_data(
    BulkDataType.INDIVIDUAL_CONTRIBUTIONS,
    year=2024
)

# Stream-parse in batches
for batch in client.download_and_parse(
    BulkDataType.INDIVIDUAL_CONTRIBUTIONS,
    year=2024,
    batch_size=1000,
    max_records=10000
):
    # Process batch
    process(batch)
```

### CLI Commands
```bash
# List available data types
python -m gov_analysis.cli list-bulk-data-types

# Download specific file
python -m gov_analysis.cli download-bulk-data indiv --year 2024

# Parse and preview
python -m gov_analysis.cli parse-bulk-csv ./data/fec_bulk/indiv24.csv --limit 100

# Sync to database
python -m gov_analysis.cli sync-bulk-donations --year 2024 --limit 100000
```

---

## 4. House Financial Disclosure (Planned)

### Overview
Official House of Representatives financial disclosure reports.

### Data Provided
- Annual financial disclosure forms
- Periodic transaction reports (stock trades)
- Travel reports
- Gift disclosures

### Access
- **Type**: House Disclosure Portal
- **URL**: https://disclosures.house.gov/
- **Authentication**: Public

### Implementation Status
- Not yet implemented
- Would require PDF parsing
- May need Apify actor for scalable scraping

---

## 5. Senate Financial Disclosure (Planned)

### Overview
Official Senate financial disclosure reports.

### Data Provided
- Annual financial disclosure
- Periodic transaction reports
- Blind trust reports

### Access
- **Type**: Senate PDF repository
- **URL**: https://www.senate.gov/legislative/common/financial_disclosure.htm
- **Authentication**: Public

### Implementation Status
- Not yet implemented

---

## 6. Additional Future Sources

### Potential Integrations
| Source | Data | Priority |
|--------|------|----------|
| Lobbying Disclosure Act (LDA) | Lobbyist activity | Medium |
| California LLC | Corporate ownership | Low |
| LinkedIn | Employment history | Low |
| Ballotpedia | Candidate info | Low |
| VoteSmart | Vote records | Low |
| GovTrack | Legislative history | Medium |

---

## Data Quality Notes

### CapitolTrades
- ✅ High accuracy (official filings)
- ⚠️ Timing varies by member
- ✅ Machine-readable format

### FEC API
- ✅ Official data
- ✅ Comprehensive
- ⚠️ Some delays in processing
- ✅ Well-documented

### FEC Bulk
- ✅ Complete historical record
- ✅ Same as API source
- ⚠️ Large file sizes
- ⚠️ May have processing delays vs API

---

## Rate Limits & Etiquette

1. **CapitolTrades**: Be reasonable (~100 requests/minute max)
2. **FEC API**: 
   - Without key: 25 requests/minute
   - With key: 1,000 requests/minute
3. **FEC Bulk**: No rate limits, but:
   - Download during off-peak hours when possible
   - Don't overwhelm server
   - Cache locally after first download

---

*Last Updated: March 2026*
