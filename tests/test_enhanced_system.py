"""
Comprehensive tests for the enhanced GovAnalysis system

This module contains tests for the new MCP servers, enhanced NLP processor,
knowledge graph, and fraud detection algorithms.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, date, timedelta
from typing import List, Dict, Any

from gov_analysis.mcp.servers.govinfo_server import GovInfoServer, BillInfo, RegulationInfo
from gov_analysis.mcp.servers.sec_edgar_server import SECEDGARServer, CompanyInfo, InsiderTransaction
from gov_analysis.mcp.servers.fraud_detection_server import FraudDetectionServer, FraudIndicator, RiskAssessment
from gov_analysis.nlp.enhanced_processor import FinancialDomainProcessor, EnhancedEntity, Relationship
from gov_analysis.graph.enhanced_knowledge import EnhancedKnowledgeGraph, GraphNode, GraphRelationship, NodeType, RelationshipType


class TestGovInfoServer:
    """Test cases for GovInfo MCP Server"""
    
    @pytest.fixture
    async def govinfo_server(self):
        """Create a GovInfoServer instance for testing"""
        server = GovInfoServer()
        yield server
        await server.__aexit__(None, None, None)

    @pytest.mark.asyncio
    async def test_search_govinfo(self, govinfo_server):
        """Test searching government publications"""
        with patch.object(govinfo_server, '_request_with_retry') as mock_request:
            mock_response = Mock()
            mock_response.json.return_value = {
                "results": [
                    {
                        "title": "Test Bill",
                        "sponsor": "Test Sponsor",
                        "status": "Introduced"
                    }
                ],
                "total": 1
            }
            mock_request.return_value = mock_response
            
            result = await govinfo_server.search_govinfo("test query")
            
            assert "results" in result
            assert len(result["results"]) == 1
            assert result["results"][0]["title"] == "Test Bill"

    @pytest.mark.asyncio
    async def test_get_bill_details(self, govinfo_server):
        """Test getting detailed bill information"""
        with patch.object(govinfo_server, 'search_govinfo') as mock_search:
            mock_search.return_value = {
                "results": [{
                    "title": "H.R. 1234",
                    "sponsor": "John Doe",
                    "sponsorParty": "D",
                    "sponsorState": "CA",
                    "introducedDate": "2024-01-01",
                    "status": "Introduced",
                    "summary": "Test bill summary"
                }]
            }
            
            result = await govinfo_server.get_bill_details("H.R. 1234")
            
            assert result is not None
            assert result.bill_number == "H.R. 1234"
            assert result.title == "H.R. 1234"
            assert result.sponsor == "John Doe"

    @pytest.mark.asyncio
    async def test_analyze_bill_sponsorship(self, govinfo_server):
        """Test analyzing bill sponsorship patterns"""
        with patch.object(govinfo_server, 'search_govinfo') as mock_search:
            mock_search.return_value = {
                "results": [
                    {
                        "billNumber": "H.R. 1234",
                        "title": "Test Bill 1",
                        "status": "Introduced",
                        "introducedDate": "2024-01-01"
                    },
                    {
                        "billNumber": "H.R. 5678",
                        "title": "Test Bill 2",
                        "status": "Passed",
                        "introducedDate": "2024-02-01"
                    }
                ]
            }
            
            result = await govinfo_server.analyze_bill_sponsorship("John Doe")
            
            assert "total_bills" in result
            assert result["total_bills"] == 2
            assert "by_status" in result
            assert "Introduced" in result["by_status"]
            assert "Passed" in result["by_status"]


class TestSECEDGARServer:
    """Test cases for SEC EDGAR MCP Server"""
    
    @pytest.fixture
    async def sec_server(self):
        """Create a SECEDGARServer instance for testing"""
        server = SECEDGARServer()
        yield server
        await server.__aexit__(None, None, None)

    @pytest.mark.asyncio
    async def test_get_company_info(self, sec_server):
        """Test getting company information"""
        with patch.object(sec_server, '_request_with_retry') as mock_request:
            mock_response = Mock()
            mock_response.json.return_value = {
                "entityName": "Test Company",
                "facts": {
                    "dei": {
                        "SicDescription": {"label": "Technology"},
                        "Sic": {"value": "7372"}
                    }
                }
            }
            mock_request.return_value = mock_response
            
            result = await sec_server.get_company_info("AAPL")
            
            assert result is not None
            assert result.name == "Test Company"
            assert result.industry == "Technology"

    @pytest.mark.asyncio
    async def test_get_company_filings(self, sec_server):
        """Test getting company filings"""
        with patch.object(sec_server, '_request_with_retry') as mock_request:
            mock_response = Mock()
            mock_response.json.return_value = {
                "name": "Test Company",
                "filings": {
                    "recent": [
                        {
                            "form": "10-K",
                            "filingDate": "2024-03-01",
                            "accessionNumber": "0001234567-24-000001",
                            "primaryDocument": "form10k.htm"
                        }
                    ]
                }
            }
            mock_request.return_value = mock_response
            
            result = await sec_server.get_company_filings("AAPL", form_type="10-K")
            
            assert len(result) == 1
            assert result[0].form_type == "10-K"
            assert result[0].company_name == "Test Company"

    @pytest.mark.asyncio
    async def test_detect_insider_patterns(self, sec_server):
        """Test detecting insider trading patterns"""
        with patch.object(sec_server, 'get_insider_transactions') as mock_transactions:
            mock_transactions.return_value = [
                InsiderTransaction(
                    cik="12345",
                    company_name="Test Co",
                    insider_name="John Doe",
                    insider_relationship="Director",
                    transaction_date=date.today() - timedelta(days=10),
                    transaction_type="P",
                    securities_transacted=1000.0,
                    price=100.0,
                    total_value=100000.0,
                    shares_owned=5000.0,
                    filing_date=date.today(),
                    form_type="4",
                    url="http://example.com"
                )
            ]
            
            result = await sec_server.detect_insider_patterns("AAPL", days_back=30)
            
            assert "patterns" in result
            assert "risk_score" in result
            assert isinstance(result["patterns"], list)


class TestEnhancedNLPProcessor:
    """Test cases for Enhanced NLP Processor"""
    
    @pytest.fixture
    def nlp_processor(self):
        """Create an Enhanced NLP Processor instance for testing"""
        return FinancialDomainProcessor()

    def test_extract_enhanced_entities(self, nlp_processor):
        """Test extracting enhanced entities from text"""
        test_text = """
        Senator John Smith (D-CA) donated $50,000 to the campaign on January 15, 2024.
        He owns 1,000 shares of Apple Inc. (AAPL) which he purchased for $150 per share.
        The transaction was filed on February 1, 2024.
        """
        
        result = nlp_processor.process_document(test_text)
        
        assert "entities" in result
        assert len(result["entities"]) > 0
        
        # Check for politician entity
        politicians = [e for e in result["entities"] if e.entity_type == "PERSON"]
        assert len(politicians) > 0
        
        # Check for financial instrument entity
        instruments = [e for e in result["entities"] if e.entity_type == "FINANCIAL_INSTRUMENT"]
        assert len(instruments) > 0
        
        # Check for amount entity
        amounts = [e for e in result["entities"] if e.label in ["AMOUNTS", "MONEY"]]
        assert len(amounts) > 0

    def test_extract_relationships(self, nlp_processor):
        """Test extracting relationships between entities"""
        test_text = "Senator Smith donated $50,000 to the campaign."
        
        result = nlp_processor.process_document(test_text)
        
        assert "relationships" in result
        assert len(result["relationships"]) > 0
        
        # Check for donation relationship
        donation_rels = [r for r in result["relationships"] if r.relationship_type == "DONATED_TO"]
        assert len(donation_rels) > 0

    def test_detect_potential_conflicts(self, nlp_processor):
        """Test detecting potential conflicts of interest"""
        test_text = """
        Senator John Smith (D-CA) owns 1,000 shares of Apple Inc.
        He voted on legislation affecting the technology industry on January 15, 2024.
        The stock was purchased on January 10, 2024.
        """
        
        conflicts = nlp_processor.detect_potential_conflicts(test_text)
        
        assert isinstance(conflicts, list)
        # Should detect temporal conflict between stock ownership and vote
        assert len(conflicts) > 0

    def test_normalize_entity(self, nlp_processor):
        """Test entity normalization"""
        # Test politician name normalization
        normalized = nlp_processor._normalize_entity("Senator John Smith", "PERSON")
        assert normalized == "John Smith"
        
        # Test company name normalization
        normalized = nlp_processor._normalize_entity("Apple Inc.", "ORG")
        assert normalized == "Apple"
        
        # Test monetary value normalization
        normalized = nlp_processor._normalize_entity("$1,000,000", "MONEY")
        assert normalized == "1000000"


class TestEnhancedKnowledgeGraph:
    """Test cases for Enhanced Knowledge Graph"""
    
    @pytest.fixture
    def knowledge_graph(self):
        """Create an Enhanced Knowledge Graph instance for testing"""
        return EnhancedKnowledgeGraph()

    def test_add_node(self, knowledge_graph):
        """Test adding nodes to the graph"""
        node = GraphNode(
            id="test_node_1",
            node_type=NodeType.PERSON,
            properties={"name": "John Doe", "role": "Senator"},
            confidence=0.9
        )
        
        result = knowledge_graph.add_node(node)
        assert result is True
        assert "test_node_1" in knowledge_graph.graph.nodes

    def test_add_relationship(self, knowledge_graph):
        """Test adding relationships to the graph"""
        # Add source node
        source_node = GraphNode(
            id="politician_1",
            node_type=NodeType.PERSON,
            properties={"name": "John Doe"}
        )
        knowledge_graph.add_node(source_node)
        
        # Add target node
        target_node = GraphNode(
            id="stock_AAPL",
            node_type=NodeType.FINANCIAL_INSTRUMENT,
            properties={"ticker": "AAPL", "name": "Apple Inc."}
        )
        knowledge_graph.add_node(target_node)
        
        # Add relationship
        relationship = GraphRelationship(
            source_id="politician_1",
            target_id="stock_AAPL",
            relationship_type=RelationshipType.OWNS,
            properties={"shares": 1000, "purchase_date": "2024-01-01"},
            confidence=0.8
        )
        
        result = knowledge_graph.add_relationship(relationship)
        assert result is True
        
        # Check that relationship exists
        assert knowledge_graph.graph.has_edge("politician_1", "stock_AAPL")

    def test_find_paths(self, knowledge_graph):
        """Test finding paths between nodes"""
        # Create a simple graph: A -> B -> C
        nodes = [
            GraphNode(id="A", node_type=NodeType.PERSON, properties={"name": "A"}),
            GraphNode(id="B", node_type=NodeType.PERSON, properties={"name": "B"}),
            GraphNode(id="C", node_type=NodeType.PERSON, properties={"name": "C"})
        ]
        
        for node in nodes:
            knowledge_graph.add_node(node)
        
        relationships = [
            GraphRelationship(source_id="A", target_id="B", relationship_type=RelationshipType.AFFILIATED_WITH),
            GraphRelationship(source_id="B", target_id="C", relationship_type=RelationshipType.AFFILIATED_WITH)
        ]
        
        for rel in relationships:
            knowledge_graph.add_relationship(rel)
        
        # Find paths from A to C
        paths = knowledge_graph.find_paths("A", "C", max_depth=3)
        assert len(paths) > 0
        assert ["A", "B", "C"] in paths

    def test_detect_anomalies(self, knowledge_graph):
        """Test anomaly detection in the graph"""
        # Create nodes with suspicious patterns
        high_value_node = GraphNode(
            id="transaction_1",
            node_type=NodeType.TRANSACTION,
            properties={"amount_estimated": 50000000},  # $50M
            confidence=1.0
        )
        knowledge_graph.add_node(high_value_node)
        
        anomalies = knowledge_graph.detect_anomalies()
        
        # Should detect high-value transaction
        high_value_anomalies = [a for a in anomalies if a["type"] == "HIGH_VALUE_TRANSACTION"]
        assert len(high_value_anomalies) > 0

    def test_export_to_cytoscape(self, knowledge_graph):
        """Test exporting graph for Cytoscape.js visualization"""
        # Add some test nodes and relationships
        nodes = [
            GraphNode(id="politician_1", node_type=NodeType.PERSON, properties={"name": "John Doe"}),
            GraphNode(id="stock_AAPL", node_type=NodeType.FINANCIAL_INSTRUMENT, properties={"ticker": "AAPL"})
        ]
        
        for node in nodes:
            knowledge_graph.add_node(node)
        
        relationship = GraphRelationship(
            source_id="politician_1",
            target_id="stock_AAPL",
            relationship_type=RelationshipType.OWNS,
            properties={"shares": 1000}
        )
        knowledge_graph.add_relationship(relationship)
        
        # Export to Cytoscape format
        cytoscape_data = knowledge_graph.export_to_cytoscape()
        
        assert "nodes" in cytoscape_data
        assert "edges" in cytoscape_data
        assert len(cytoscape_data["nodes"]) == 2
        assert len(cytoscape_data["edges"]) == 1


class TestFraudDetectionServer:
    """Test cases for Fraud Detection Server"""
    
    @pytest.fixture
    async def fraud_server(self):
        """Create a Fraud Detection Server instance for testing"""
        server = FraudDetectionServer()
        yield server

    @pytest.mark.asyncio
    async def test_detect_unusual_donation_patterns(self, fraud_server):
        """Test detecting unusual donation patterns"""
        # Create test donation data with one unusually large donation
        donations = [
            {"amount": 1000, "donor_id": "donor_1"},
            {"amount": 2000, "donor_id": "donor_2"},
            {"amount": 50000, "donor_id": "donor_3"},  # Unusually large
            {"amount": 1500, "donor_id": "donor_4"}
        ]
        
        indicators = fraud_server._detect_unusual_donation_patterns(donations)
        
        assert len(indicators) > 0
        unusual_indicators = [i for i in indicators if i.indicator_type == "UNUSUAL_DONATION_AMOUNT"]
        assert len(unusual_indicators) > 0
        assert unusual_indicators[0].severity == "medium"

    @pytest.mark.asyncio
    async def test_detect_circular_donations(self, fraud_server):
        """Test detecting circular donation patterns"""
        # Create test data with multiple donations from same donor
        donations = []
        for i in range(8):  # 8 donations from same donor
            donations.append({
                "amount": 10000,
                "donor_id": "suspicious_donor",
                "donor_name": "Suspicious Donor"
            })
        
        indicators = fraud_server._detect_circular_donations(donations)
        
        assert len(indicators) > 0
        circular_indicators = [i for i in indicators if i.indicator_type == "CIRCULAR_DONATION_PATTERNS"]
        assert len(circular_indicators) > 0
        assert circular_indicators[0].severity == "high"

    @pytest.mark.asyncio
    async def test_calculate_risk_score(self, fraud_server):
        """Test calculating overall risk score"""
        indicators = [
            FraudIndicator(
                indicator_type="INSIDER_TRADING",
                severity="high",
                confidence=0.8,
                description="Suspicious trade",
                evidence=[],
                timestamp=datetime.now()
            ),
            FraudIndicator(
                indicator_type="CAMPAIGN_FINANCE",
                severity="medium",
                confidence=0.6,
                description="Unusual donation",
                evidence=[],
                timestamp=datetime.now()
            )
        ]
        
        risk_score = fraud_server._calculate_risk_score(indicators)
        
        assert 0.0 <= risk_score <= 1.0
        assert risk_score > 0.0  # Should be positive with indicators

    @pytest.mark.asyncio
    async def test_determine_risk_level(self, fraud_server):
        """Test determining risk level from score"""
        assert fraud_server._determine_risk_level(0.9) == "critical"
        assert fraud_server._determine_risk_level(0.7) == "high"
        assert fraud_server._determine_risk_level(0.5) == "medium"
        assert fraud_server._determine_risk_level(0.3) == "low"
        assert fraud_server._determine_risk_level(0.1) == "minimal"
        assert fraud_server._determine_risk_level(0.0) == "minimal"

    @pytest.mark.asyncio
    async def test_generate_recommendations(self, fraud_server):
        """Test generating recommendations based on risk level"""
        # Test high risk recommendations
        indicators = [FraudIndicator(
            indicator_type="INSIDER_TRADING",
            severity="high",
            confidence=0.8,
            description="Suspicious trade",
            evidence=[],
            timestamp=datetime.now()
        )]
        
        recommendations = fraud_server._generate_recommendations(indicators, "high")
        
        assert len(recommendations) > 0
        assert any("investigation" in rec.lower() for rec in recommendations)
        assert any("monitoring" in rec.lower() for rec in recommendations)


class TestIntegration:
    """Integration tests for the enhanced system"""
    
    @pytest.mark.asyncio
    async def test_end_to_end_analysis(self):
        """Test end-to-end analysis workflow"""
        # This would test the complete workflow:
        # 1. Data ingestion from multiple sources
        # 2. NLP processing and entity extraction
        # 3. Knowledge graph construction
        # 4. Fraud detection and risk assessment
        
        # For now, this is a placeholder for future integration tests
        assert True

    @pytest.mark.asyncio
    async def test_mcp_server_integration(self):
        """Test integration between MCP servers"""
        # Test that different MCP servers can work together
        # For example, GovInfo + SEC EDGAR + Fraud Detection
        
        # Placeholder for future integration tests
        assert True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])