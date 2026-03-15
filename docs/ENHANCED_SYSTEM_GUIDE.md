# Enhanced GovAnalysis System Guide

This guide explains how to use the enhanced GovAnalysis platform with advanced MCP servers, NLP processing, knowledge graphs, and fraud detection capabilities.

## Overview

The enhanced system includes:

1. **Enhanced MCP Servers** - New data sources and analysis capabilities
2. **Advanced NLP Processing** - Domain-specific entity and relationship extraction
3. **Enhanced Knowledge Graph** - Multi-modal graph analysis with Neo4j integration
4. **Fraud Detection Engine** - Advanced pattern analysis and risk assessment
5. **Comprehensive Testing** - Full test suite for all components

## Quick Start

### 1. Install Dependencies

```bash
# Install additional dependencies for enhanced features
pip install neo4j python-louvain community pytest pytest-asyncio
```

### 2. Configure Neo4j (Optional)

For enhanced knowledge graph capabilities:

```bash
# Add to .env file
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password
```

### 3. Initialize Enhanced System

```python
from gov_analysis.mcp.servers import GovInfoServer, SECEDGARServer, FraudDetectionServer
from gov_analysis.nlp.enhanced_processor import FinancialDomainProcessor
from gov_analysis.graph.enhanced_knowledge import EnhancedKnowledgeGraph

# Initialize components
nlp_processor = FinancialDomainProcessor()
knowledge_graph = EnhancedKnowledgeGraph(db_session)

# Initialize MCP servers
govinfo_server = GovInfoServer()
sec_server = SECEDGARServer()
fraud_server = FraudDetectionServer(db_session)
```

## Enhanced MCP Servers

### GovInfo Server

Access government publications, bills, and congressional records.

```python
async with GovInfoServer() as server:
    # Search for bills
    results = await server.search_govinfo("infrastructure", collection="BILLS")
    
    # Get bill details
    bill = await server.get_bill_details("H.R. 1234")
    
    # Analyze sponsorship patterns
    analysis = await server.analyze_bill_sponsorship("Senator Smith")
    
    # Get legislative calendar
    calendar = await server.get_legislative_calendar(
        date.today(), date.today() + timedelta(days=30)
    )
```

**Key Features:**
- Bill sponsorship analysis
- Legislative calendar tracking
- Congressional record analysis
- Committee hearing tracking

### SEC EDGAR Server

Analyze SEC filings, insider transactions, and company information.

```python
async with SECEDGARServer() as server:
    # Get company information
    company = await server.get_company_info("AAPL")
    
    # Get insider transactions
    transactions = await server.get_insider_transactions("AAPL", days_back=90)
    
    # Analyze filing sentiment
    sentiment = await server.analyze_filing_sentiment(filing_url)
    
    # Detect insider patterns
    patterns = await server.detect_insider_patterns("AAPL", days_back=30)
```

**Key Features:**
- Insider transaction tracking
- Financial statement analysis
- Filing sentiment analysis
- Pattern detection for suspicious activity

### Fraud Detection Server

Advanced fraud detection and risk assessment.

```python
# Perform comprehensive risk assessment
assessment = await fraud_server.perform_comprehensive_risk_assessment(
    politician_id=123, 
    analysis_period_days=365
)

print(f"Risk Score: {assessment.risk_score}")
print(f"Risk Level: {assessment.risk_level}")
print(f"Recommendations: {assessment.recommendations}")

# Detect systemic risks
systemic_risks = await fraud_server.detect_systemic_risks(days_back=365)
```

**Key Features:**
- Insider trading detection
- Campaign finance anomaly detection
- Financial disclosure inconsistency detection
- Network-based risk analysis
- Systemic risk assessment

## Enhanced NLP Processing

### Basic Usage

```python
from gov_analysis.nlp.enhanced_processor import FinancialDomainProcessor

processor = FinancialDomainProcessor()

# Process a financial disclosure document
disclosure_text = """
Senator John Smith (D-CA) owns 1,000 shares of Apple Inc. (AAPL) 
purchased at $150 per share. He donated $50,000 to the campaign 
on January 15, 2024.
"""

results = processor.process_document(disclosure_text)

# Extract entities
entities = results["entities"]
for entity in entities:
    print(f"{entity.entity_type}: {entity.text} (confidence: {entity.confidence})")

# Extract relationships
relationships = results["relationships"]
for rel in relationships:
    print(f"{rel.source.text} -> {rel.relationship_type} -> {rel.target.text}")

# Detect conflicts of interest
conflicts = processor.detect_potential_conflicts(disclosure_text)
for conflict in conflicts:
    print(f"Potential conflict: {conflict['description']}")
```

### Advanced Features

```python
# Extract financial disclosure entities
entities = processor.extract_financial_disclosure_entities(disclosure_text)

politicians = entities['politicians']
companies = entities['companies']
financial_instruments = entities['financial_instruments']
amounts = entities['amounts']

# Analyze sentiment
sentiment = results["sentiment"]
print(f"Document sentiment: {sentiment['sentiment']}")
```

## Enhanced Knowledge Graph

### Basic Usage

```python
from gov_analysis.graph.enhanced_knowledge import EnhancedKnowledgeGraph, GraphNode, GraphRelationship, NodeType, RelationshipType

# Create knowledge graph
graph = EnhancedKnowledgeGraph(db_session)

# Add nodes
politician_node = GraphNode(
    id="politician_123",
    node_type=NodeType.PERSON,
    properties={
        "name": "John Smith",
        "party": "Democrat",
        "state": "CA"
    },
    confidence=1.0
)

stock_node = GraphNode(
    id="stock_AAPL",
    node_type=NodeType.FINANCIAL_INSTRUMENT,
    properties={
        "ticker": "AAPL",
        "name": "Apple Inc."
    },
    confidence=1.0
)

graph.add_node(politician_node)
graph.add_node(stock_node)

# Add relationships
ownership_rel = GraphRelationship(
    source_id="politician_123",
    target_id="stock_AAPL",
    relationship_type=RelationshipType.OWNS,
    properties={
        "shares": 1000,
        "purchase_date": "2024-01-01"
    },
    confidence=0.9
)

graph.add_relationship(ownership_rel)
```

### Advanced Analysis

```python
# Find paths between entities
paths = graph.find_paths("politician_123", "stock_MSFT", max_depth=3)
print(f"Paths: {paths}")

# Analyze influence network
influence = graph.analyze_influence_network(politician_id=123)
print(f"Influence score: {influence['influence_score']}")

# Detect communities
communities = graph.detect_communities()
print(f"Communities detected: {len(communities)}")

# Detect anomalies
anomalies = graph.detect_anomalies()
for anomaly in anomalies:
    print(f"Anomaly: {anomaly['type']} - {anomaly['severity']}")

# Export for visualization
cytoscape_data = graph.export_to_cytoscape()
```

### Neo4j Integration

```python
# Initialize with Neo4j
graph = EnhancedKnowledgeGraph(
    db_session=db_session,
    neo4j_uri="bolt://localhost:7687",
    neo4j_auth=("neo4j", "password")
)

# Execute Cypher queries
results = graph.query_neo4j("""
    MATCH (p:Person)-[r:OWNS]->(s:FinancialInstrument)
    WHERE s.ticker = 'AAPL'
    RETURN p.name, r.shares, r.purchase_date
""")

# Get graph statistics
stats = graph.get_statistics()
print(f"Total nodes: {stats['total_nodes']}")
print(f"Total edges: {stats['total_edges']}")
```

## Integration Examples

### End-to-End Analysis Workflow

```python
async def comprehensive_analysis(politician_id: int):
    """Complete analysis workflow"""
    
    # 1. Get data from multiple sources
    async with GovInfoServer() as govinfo, SECEDGARServer() as sec:
        # Get legislative activity
        sponsorship = await govinfo.analyze_bill_sponsorship(politician_id)
        
        # Get financial data
        company_overview = await sec.get_company_overview("AAPL")
    
    # 2. Process with NLP
    nlp_processor = FinancialDomainProcessor()
    
    # Combine text from multiple sources
    analysis_text = f"""
    {sponsorship} 
    {company_overview}
    """
    
    nlp_results = nlp_processor.process_document(analysis_text)
    
    # 3. Build knowledge graph
    graph = EnhancedKnowledgeGraph(db_session)
    
    # Add NLP results to graph
    graph.build_from_nlp_results(nlp_results, source="comprehensive_analysis")
    
    # Add database data to graph
    graph.build_from_database()
    
    # 4. Perform fraud detection
    fraud_server = FraudDetectionServer(db_session)
    
    risk_assessment = await fraud_server.perform_comprehensive_risk_assessment(
        politician_id, analysis_period_days=365
    )
    
    # 5. Generate report
    report = {
        "politician_id": politician_id,
        "risk_assessment": {
            "score": risk_assessment.risk_score,
            "level": risk_assessment.risk_level,
            "indicators": [i.indicator_type for i in risk_assessment.indicators]
        },
        "graph_statistics": graph.get_statistics(),
        "anomalies": graph.detect_anomalies(),
        "recommendations": risk_assessment.recommendations
    }
    
    return report
```

### Real-time Monitoring

```python
async def monitor_politician_activity(politician_id: int, check_interval_hours: int = 24):
    """Monitor politician for suspicious activity"""
    
    fraud_server = FraudDetectionServer(db_session)
    
    while True:
        # Perform risk assessment
        assessment = await fraud_server.perform_comprehensive_risk_assessment(
            politician_id, analysis_period_days=30
        )
        
        # Check for high risk
        if assessment.risk_level in ["high", "critical"]:
            # Generate alert
            alert = {
                "politician_id": politician_id,
                "risk_level": assessment.risk_level,
                "risk_score": assessment.risk_score,
                "indicators": assessment.indicators,
                "timestamp": datetime.now(),
                "recommendations": assessment.recommendations
            }
            
            # Send alert (implement your alert mechanism)
            send_alert(alert)
        
        # Wait before next check
        await asyncio.sleep(check_interval_hours * 3600)
```

## Testing

### Run Tests

```bash
# Run all tests
pytest tests/test_enhanced_system.py -v

# Run specific test classes
pytest tests/test_enhanced_system.py::TestGovInfoServer -v
pytest tests/test_enhanced_system.py::TestSECEDGARServer -v
pytest tests/test_enhanced_system.py::TestEnhancedNLPProcessor -v
pytest tests/test_enhanced_system.py::TestEnhancedKnowledgeGraph -v
pytest tests/test_enhanced_system.py::TestFraudDetectionServer -v

# Run with coverage
pytest tests/test_enhanced_system.py --cov=gov_analysis --cov-report=html
```

### Test Examples

```python
# Test NLP processing
def test_nlp_processing():
    processor = FinancialDomainProcessor()
    
    text = "Senator Smith owns 1000 shares of AAPL purchased at $150."
    results = processor.process_document(text)
    
    # Check entity extraction
    politicians = [e for e in results["entities"] if e.entity_type == "PERSON"]
    assert len(politicians) > 0
    
    # Check relationship extraction
    relationships = results["relationships"]
    donation_rels = [r for r in relationships if r.relationship_type == "OWNED"]
    assert len(donation_rels) > 0

# Test knowledge graph
def test_knowledge_graph():
    graph = EnhancedKnowledgeGraph()
    
    # Add test nodes
    node1 = GraphNode(id="test1", node_type=NodeType.PERSON, properties={"name": "Test"})
    node2 = GraphNode(id="test2", node_type=NodeType.ORGANIZATION, properties={"name": "Org"})
    
    graph.add_node(node1)
    graph.add_node(node2)
    
    # Add relationship
    rel = GraphRelationship(
        source_id="test1", 
        target_id="test2", 
        relationship_type=RelationshipType.AFFILIATED_WITH
    )
    graph.add_relationship(rel)
    
    # Test path finding
    paths = graph.find_paths("test1", "test2")
    assert len(paths) > 0

# Test fraud detection
def test_fraud_detection():
    server = FraudDetectionServer()
    
    # Test donation pattern detection
    donations = [
        {"amount": 1000, "donor_id": "donor1"},
        {"amount": 50000, "donor_id": "donor2"}  # Unusually large
    ]
    
    indicators = server._detect_unusual_donation_patterns(donations)
    assert len(indicators) > 0
```

## Configuration

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/gov_analysis

# Neo4j (Optional)
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password

# API Keys
FEC_API_KEY=your_fec_key
SEC_API_KEY=your_sec_key

# NLP
SPACY_MODEL=en_core_web_sm

# Fraud Detection
INSIDER_TRADING_THRESHOLD=0.7
ANOMALY_THRESHOLD=2.5
HIGH_VALUE_THRESHOLD=1000000
```

### Configuration File

```python
# config.py
from gov_analysis.config import settings

# Enhanced configuration
ENHANCED_CONFIG = {
    "fraud_detection": {
        "insider_trading_threshold": 0.7,
        "anomaly_threshold": 2.5,
        "timing_window_days": 30,
        "high_value_threshold": 1000000,
        "frequency_threshold": 10
    },
    "nlp": {
        "model_name": "en_core_web_sm",
        "entity_confidence_threshold": 0.7,
        "relationship_confidence_threshold": 0.6
    },
    "graph": {
        "neo4j_enabled": True,
        "community_detection_enabled": True,
        "anomaly_detection_enabled": True
    }
}
```

## Performance Optimization

### Database Optimization

```python
# Use indexes for faster queries
# Add to your Alembic migrations

from alembic import op
import sqlalchemy as sa

def upgrade():
    # Add indexes for frequently queried fields
    op.create_index('idx_transactions_member_id', 'stock_transactions', ['member_id'])
    op.create_index('idx_transactions_ticker', 'stock_transactions', ['ticker'])
    op.create_index('idx_donations_member_id', 'donations', ['member_id'])
    op.create_index('idx_donations_date', 'donations', ['donation_date'])
```

### Caching

```python
from functools import lru_cache
import asyncio

class CachedFraudDetectionServer(FraudDetectionServer):
    @lru_cache(maxsize=100)
    async def perform_comprehensive_risk_assessment(self, politician_id: int, analysis_period_days: int):
        return await super().perform_comprehensive_risk_assessment(politician_id, analysis_period_days)
```

### Async Processing

```python
async def process_multiple_politicians(politician_ids: List[int]):
    """Process multiple politicians concurrently"""
    
    fraud_server = FraudDetectionServer(db_session)
    
    # Create tasks for all politicians
    tasks = [
        fraud_server.perform_comprehensive_risk_assessment(pid, 365)
        for pid in politician_ids
    ]
    
    # Execute concurrently
    results = await asyncio.gather(*tasks)
    
    return results
```

## Security Considerations

### Data Privacy

```python
# Always sanitize sensitive data
def sanitize_disclosure_text(text: str) -> str:
    """Remove or obfuscate sensitive personal information"""
    # Implement PII removal
    return text

# Use secure connections
NEO4J_URI = "bolt://localhost:7687"  # Use bolt+s for SSL
```

### Access Control

```python
# Implement role-based access
class SecureFraudDetectionServer(FraudDetectionServer):
    def __init__(self, db_session, user_role: str):
        super().__init__(db_session)
        self.user_role = user_role
    
    async def perform_comprehensive_risk_assessment(self, politician_id: int, analysis_period_days: int):
        # Check permissions
        if self.user_role not in ["analyst", "admin"]:
            raise PermissionError("Insufficient permissions")
        
        return await super().perform_comprehensive_risk_assessment(politician_id, analysis_period_days)
```

## Troubleshooting

### Common Issues

1. **Neo4j Connection Failed**
   ```bash
   # Check if Neo4j is running
   neo4j status
   
   # Check connection
   telnet localhost 7687
   ```

2. **SpaCy Model Not Found**
   ```bash
   # Download model
   python -m spacy download en_core_web_sm
   
   # Check installed models
   python -m spacy validate
   ```

3. **API Rate Limits**
   ```python
   # Implement retry logic
   from tenacity import retry, stop_after_attempt, wait_exponential
   
   @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, max=10))
   async def api_call():
       # Your API call here
   ```

4. **Memory Issues with Large Graphs**
   ```python
   # Use streaming for large datasets
   def process_large_dataset():
       for batch in get_data_batches():
           process_batch(batch)
           gc.collect()  # Force garbage collection
   ```

### Debugging

```python
import logging

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

# Log graph operations
graph = EnhancedKnowledgeGraph(db_session)
graph.graph.graph['debug'] = True

# Log NLP processing
processor = FinancialDomainProcessor()
processor.nlp.add_pipe("debugger", last=True)
```

## Next Steps

1. **Deploy to Production**
   - Set up proper infrastructure
   - Configure monitoring and alerting
   - Implement backup strategies

2. **Extend Functionality**
   - Add more data sources
   - Implement machine learning models
   - Create web dashboard

3. **Scale Up**
   - Use distributed processing
   - Implement caching layers
   - Optimize database queries

4. **Compliance**
   - Ensure regulatory compliance
   - Implement audit trails
   - Regular security assessments

This enhanced system provides a powerful foundation for analyzing government financial data and detecting potential fraud and conflicts of interest. The modular design allows for easy extension and customization based on specific requirements.