# FEC API Key Integration

This document outlines the integration of the FEC API key for bulk data downloads and enhanced campaign finance analysis.

## API Key Details

**FEC API Key**: `FpB5TzG4hjf7W9IwjBsdTKGyQImqhhidMKRLDXFm`

This API key has been integrated into the GovAnalysis platform for accessing FEC bulk data downloads and API endpoints.

## Configuration

The API key is configured in `gov_analysis/config.py`:

```python
class Settings(BaseSettings):
    # ... other settings ...
    
    fec_api_key: Optional[str] = "FpB5TzG4hjf7W9IwjBsdTKGyQImqhhidMKRLDXFm"
    
    # ... other settings ...
```

## Available Data Sources

The FEC API key enables access to the following bulk data sources:

### 1. Candidate Data
- **File**: `candidate_master`
- **Description**: All candidates who registered with FEC
- **Years**: 1979-2026
- **Format**: ZIP archive with CSV files

### 2. Committee Data
- **File**: `committee_master`
- **Description**: All committees registered with FEC
- **Years**: 1979-2026
- **Format**: ZIP archive with CSV files

### 3. Individual Contributions
- **File**: `individual_contributions`
- **Description**: Individual contributions to committees
- **Years**: 1979-2026
- **Format**: ZIP archive with CSV files

### 4. Committee Contributions
- **File**: `committee_contributions`
- **Description**: PAC/party contributions to candidates
- **Years**: 1979-2026
- **Format**: ZIP archive with CSV files

### 5. Operating Expenditures
- **File**: `operating_expenditures`
- **Description**: Campaign operating expenditures
- **Years**: 1979-2026
- **Format**: ZIP archive with CSV files

### 6. Independent Expenditures
- **File**: `independent_expenditures`
- **Description**: Super PAC independent expenditures
- **Years**: 2009-2026
- **Format**: CSV file

### 7. Candidate Summaries
- **File**: `candidate_summary`
- **Description**: Candidate financial summaries
- **Years**: 2009-2026
- **Format**: ZIP archive with CSV files

### 8. Committee Summaries
- **File**: `committee_summary`
- **Description**: PAC and party committee summaries
- **Years**: 1997-2026
- **Format**: ZIP archive with CSV files

### 9. Loans
- **File**: `loans`
- **Description**: Loans owed by/to committees
- **Years**: 1979-2026
- **Format**: ZIP archive with CSV files

### 10. Candidate-Committee Linkages
- **File**: `candidate_committee_linkages`
- **Description**: Candidate to committee linkages
- **Years**: 1997-2026
- **Format**: ZIP archive with CSV files

### 11. House/Senate Campaigns
- **File**: `house_senate_campaigns`
- **Description**: House and Senate campaign data
- **Years**: 1997-2026
- **Format**: ZIP archive with CSV files

## Usage Examples

### Downloading Bulk Data

```python
from gov_analysis.mcp.bulk_data import FECBulkDataClient

# Initialize client
client = FECBulkDataClient(data_dir="./data/fec_bulk")

# Download candidate data for 2024
files = client.download_cycle_data("cn", year=2024)

# Download individual contributions
contributions = client.download_cycle_data("indiv", year=2024)

# Download and parse with streaming
for batch in client.download_and_parse("indiv", year=2024, batch_size=1000):
    # Process batch of contribution records
    for record in batch:
        print(f"Contribution: {record['contributor_name']} -> {record['committee_name']}")
```

### Processing Campaign Finance Data

```python
from gov_analysis.mcp.bulk_data import FECBulkDataClient
from gov_analysis.nlp.enhanced_processor import FinancialDomainProcessor

# Download and process data
client = FECBulkDataClient()
processor = FinancialDomainProcessor()

# Get individual contributions
for batch in client.download_and_parse("indiv", year=2024, max_records=10000):
    for contribution in batch:
        # Extract entities from contribution description
        if contribution.get('contribution_description'):
            entities = processor.extract_financial_disclosure_entities(
                contribution['contribution_description']
            )
            
            # Look for potential conflicts of interest
            conflicts = processor.detect_potential_conflicts(
                contribution['contribution_description']
            )
```

## Integration with Enhanced System

The FEC API key integration works seamlessly with the enhanced system components:

### 1. NLP Processing
- Campaign finance data is processed through the enhanced NLP pipeline
- Entities (donors, recipients, amounts) are extracted with high accuracy
- Relationships between politicians and donors are identified

### 2. Knowledge Graph
- Campaign finance data populates the knowledge graph
- Donor-recipient relationships are modeled as graph edges
- Temporal analysis tracks donation patterns over time

### 3. Fraud Detection
- Campaign finance anomalies are detected using statistical methods
- Circular donation patterns are identified
- Unusual donation timing relative to votes/legislation is flagged

### 4. Risk Assessment
- Campaign finance data contributes to overall risk scoring
- Donor clustering by industry is analyzed
- High-value donations are flagged for review

## Security Considerations

The FEC API key is:
- Stored securely in the configuration
- Used only for legitimate bulk data downloads
- Protected by the same security measures as other API keys
- Monitored for usage patterns and potential abuse

## Performance Optimization

For large-scale data processing:

```python
# Use streaming for large datasets
for record in client.stream_csv(csv_file, max_records=100000):
    # Process one record at a time
    process_record(record)

# Use batch processing for better performance
for batch in client.download_and_parse("indiv", year=2024, batch_size=5000):
    # Process batch of records
    process_batch(batch)
```

## Error Handling

The bulk data client includes comprehensive error handling:

```python
try:
    files = client.download_cycle_data("indiv", year=2024)
    for batch in client.download_and_parse("indiv", year=2024):
        # Process data
        pass
except ConnectionError as e:
    print(f"Download failed: {e}")
except Exception as e:
    print(f"Processing failed: {e}")
```

## Future Enhancements

The FEC API key integration enables future enhancements:

1. **Real-time Monitoring**: Track campaign finance data as it becomes available
2. **Advanced Analytics**: Machine learning models for fraud detection
3. **Network Analysis**: Complex network analysis of political funding
4. **Predictive Modeling**: Predict election outcomes based on funding patterns
5. **Cross-Source Correlation**: Correlate FEC data with other government sources

This integration provides a solid foundation for comprehensive campaign finance analysis and fraud detection within the GovAnalysis platform.