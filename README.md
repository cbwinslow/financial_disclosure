# Government Financial Analysis System

A comprehensive system for analyzing government financial disclosures and detecting potential fraud patterns using advanced data processing and machine learning techniques.

## 🚀 Features

- **Multi-Agency Data Integration**: Connects to FEC, SEC EDGAR, and GPO FDsys APIs
- **Bulk Data Processing**: Downloads and processes large government datasets efficiently
- **Fraud Detection**: Advanced algorithms to identify suspicious financial patterns
- **Knowledge Graph**: Builds relationship networks between entities
- **MCP Server Architecture**: Modular Component Protocol for extensible data sources
- **Real-time Analysis**: Stream processing for up-to-date insights

## 📊 Data Sources

### Federal Election Commission (FEC)
- Campaign finance data
- Individual and committee contributions
- Candidate and committee information
- Independent expenditures

### Securities and Exchange Commission (SEC) EDGAR
- Corporate financial disclosures
- Insider trading reports
- Company registration data
- Financial statements

### Government Publishing Office (GPO) FDsys
- Federal register documents
- Congressional records
- Government publications
- Regulatory filings

## 🛠️ Installation

### Prerequisites
- Python 3.9+
- Git
- Access to government APIs (no authentication required for most endpoints)

### Quick Start

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd financial-disclosure-analysis
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Run the system:**
   ```bash
   python gov_analysis/main.py
   ```

## 📁 Project Structure

```
financial-disclosure-analysis/
├── gov_analysis/               # Main application code
│   ├── mcp/                   # MCP server implementations
│   │   ├── servers/           # Individual data source servers
│   │   ├── bulk_data.py       # Bulk data processing
│   │   └── manager.py         # MCP server management
│   ├── ingestion/             # Data ingestion services
│   ├── nlp/                   # Natural language processing
│   ├── graph/                 # Knowledge graph functionality
│   ├── db/                    # Database operations
│   └── cli.py                 # Command-line interface
├── tests/                     # Test suite
├── docs/                      # Documentation
├── scripts/                   # Utility scripts
└── data/                      # Data storage (excluded from git)
```

## 🔧 Configuration

### Environment Variables

Create a `.env` file with the following variables:

```bash
# Database Configuration
DATABASE_URL=sqlite:///data/gov_analysis.db

# API Configuration
FEC_API_KEY=your_fec_api_key
SEC_API_KEY=your_sec_api_key
GPO_API_KEY=your_gpo_api_key

# Data Processing
BATCH_SIZE=1000
MAX_RECORDS=100000
DATA_DIR=./data

# Logging
LOG_LEVEL=INFO
LOG_FILE=data/logs/app.log
```

### MCP Server Configuration

The system uses MCP (Modular Component Protocol) servers for data access. Configure servers in `gov_analysis/mcp/servers/`:

- `govinfo_server.py` - GPO FDsys integration
- `sec_edgar_server.py` - SEC EDGAR integration  
- `fraud_detection_server.py` - Fraud detection algorithms
- `bulk_data_server.py` - Bulk data processing

## 🧪 Testing

Run the test suite:

```bash
# Run all tests
pytest tests/

# Run specific test modules
pytest tests/test_data_source_access.py
pytest tests/test_enhanced_system.py

# Run with coverage
pytest tests/ --cov=gov_analysis --cov-report=html
```

## 🚀 Deployment

### Docker

Build and run with Docker:

```bash
# Build image
docker build -t gov-analysis .

# Run container
docker run -p 8080:8080 gov-analysis
```

### Production

For production deployment:

1. Set up a proper database (PostgreSQL recommended)
2. Configure environment variables for production
3. Set up monitoring and logging
4. Use a production WSGI server (Gunicorn, uWSGI)

## 📈 Usage Examples

### Basic Data Access

```python
from gov_analysis.mcp.clients import get_data_source_client

# Get FEC data
client = get_data_source_client('fec')
candidates = client.get_candidates(cycle=2024)
```

### Fraud Detection

```python
from gov_analysis.mcp.servers.fraud_detection_server import FraudDetectionServer

# Initialize fraud detection
detector = FraudDetectionServer()
suspicious_transactions = detector.analyze_contributions(candidates)
```

### Bulk Data Processing

```python
from gov_analysis.mcp.bulk_data import FECBulkDataClient, BulkDataType

# Download and process bulk data
client = FECBulkDataClient()
for batch in client.download_and_parse(BulkDataType.INDIVIDUAL_CONTRIBUTIONS, 2024):
    process_contributions(batch)
```

## 🔍 MCP Server Usage

### Starting MCP Servers

```bash
# Start all MCP servers
python -m gov_analysis.mcp.manager

# Start specific server
python gov_analysis/mcp/servers/fraud_detection_server.py
```

### Server Endpoints

- **FEC Server**: `http://localhost:8001` - Campaign finance data
- **SEC Server**: `http://localhost:8002` - Corporate disclosures
- **Fraud Detection**: `http://localhost:8003` - Analysis algorithms
- **Bulk Data**: `http://localhost:8004` - Large dataset processing

## 📊 Data Models

### Core Entities

- **Member**: Congressional representatives and senators
- **Committee**: Political action committees and campaign committees
- **Disclosure**: Financial disclosure reports
- **Transaction**: Financial transactions and contributions
- **Donation**: Individual and organizational contributions

### Relationships

- Members ↔ Committees (membership)
- Committees ↔ Transactions (financial flows)
- Donors ↔ Transactions (contributions)
- Members ↔ Disclosures (reporting)

## 🔒 Security

- API key management
- Rate limiting for external APIs
- Data validation and sanitization
- Secure database connections
- Audit logging

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Run the test suite
6. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Federal Election Commission for open data
- Securities and Exchange Commission for EDGAR data
- Government Publishing Office for FDsys data
- Open source community for supporting libraries

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Join our Discord community
- Email: support@govanalysis.org

## 🔗 Related Projects

- [OpenSecrets](https://www.opensecrets.org/) - Campaign finance tracking
- [ProPublica Congress API](https://projects.propublica.org/api-docs/congress-api/) - Legislative data
- [Data.gov](https://www.data.gov/) - Government open data

---

**Note**: This system is for research and analysis purposes only. Always comply with applicable laws and regulations when using government data.