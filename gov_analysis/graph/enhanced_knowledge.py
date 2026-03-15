"""
Enhanced Knowledge Graph for GovAnalysis Platform

This module provides advanced knowledge graph capabilities using both NetworkX
for in-memory analysis and Neo4j for persistent storage and complex queries.
"""

import networkx as nx
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass, asdict
from datetime import datetime, date
import logging
import json
from collections import defaultdict
from enum import Enum

from gov_analysis.config import settings
from gov_analysis.nlp.enhanced_processor import EnhancedEntity, Relationship, TemporalEvent

logger = logging.getLogger(__name__)


class NodeType(Enum):
    PERSON = "Person"
    ORGANIZATION = "Organization"
    FINANCIAL_INSTRUMENT = "FinancialInstrument"
    TRANSACTION = "Transaction"
    EVENT = "Event"
    LOCATION = "Location"
    POLITICAL_ENTITY = "PoliticalEntity"
    TEMPORAL = "Temporal"


class RelationshipType(Enum):
    OWNS = "OWNS"
    DONATED_TO = "DONATED_TO"
    TRADED = "TRADED"
    SERVES_ON = "SERVES_ON"
    SPONSORED = "SPONSORED"
    VOTED_ON = "VOTED_ON"
    REPRESENTS = "REPRESENTS"
    AFFILIATED_WITH = "AFFILIATED_WITH"
    CONNECTED_TO = "CONNECTED_TO"
    INFLUENCED_BY = "INFLUENCED_BY"
    TEMPORAL_ASSOCIATION = "TEMPORAL_ASSOCIATION"
    FINANCIAL_ASSOCIATION = "FINANCIAL_ASSOCIATION"
    POLITICAL_ASSOCIATION = "POLITICAL_ASSOCIATION"


@dataclass
class GraphNode:
    id: str
    node_type: NodeType
    properties: Dict[str, Any]
    confidence: float = 1.0
    source: str = "unknown"


@dataclass
class GraphRelationship:
    source_id: str
    target_id: str
    relationship_type: RelationshipType
    properties: Dict[str, Any]
    confidence: float = 1.0
    source: str = "unknown"


class EnhancedKnowledgeGraph:
    """Enhanced knowledge graph with multi-modal analysis capabilities"""
    
    def __init__(self, db_session=None, neo4j_uri: Optional[str] = None, neo4j_auth: Optional[Tuple[str, str]] = None):
        self.db = db_session
        self.graph = nx.MultiDiGraph()
        self.neo4j_enabled = neo4j_uri is not None
        
        if self.neo4j_enabled:
            try:
                from neo4j import GraphDatabase
                self.driver = GraphDatabase.driver(neo4j_uri, auth=neo4j_auth)
                logger.info("Neo4j driver initialized successfully")
            except ImportError:
                logger.warning("Neo4j not available, falling back to NetworkX only")
                self.neo4j_enabled = False
                self.driver = None
            except Exception as e:
                logger.error(f"Failed to connect to Neo4j: {e}")
                self.neo4j_enabled = False
                self.driver = None

    def add_node(self, node: GraphNode) -> bool:
        """Add a node to the graph"""
        try:
            # Add to NetworkX graph
            self.graph.add_node(node.id, **asdict(node))
            
            # Add to Neo4j if available
            if self.neo4j_enabled:
                self._add_node_to_neo4j(node)
            
            return True
        except Exception as e:
            logger.error(f"Error adding node {node.id}: {e}")
            return False

    def add_relationship(self, relationship: GraphRelationship) -> bool:
        """Add a relationship to the graph"""
        try:
            # Add to NetworkX graph
            self.graph.add_edge(
                relationship.source_id,
                relationship.target_id,
                relationship_type=relationship.relationship_type.value,
                **relationship.properties
            )
            
            # Add to Neo4j if available
            if self.neo4j_enabled:
                self._add_relationship_to_neo4j(relationship)
            
            return True
        except Exception as e:
            logger.error(f"Error adding relationship {relationship.source_id} -> {relationship.target_id}: {e}")
            return False

    def _add_node_to_neo4j(self, node: GraphNode):
        """Add node to Neo4j database"""
        with self.driver.session() as session:
            query = """
            MERGE (n:%s {id: $id})
            SET n += $properties
            SET n.confidence = $confidence
            SET n.source = $source
            SET n.last_updated = timestamp()
            """ % node.node_type.value
            
            session.run(query, {
                "id": node.id,
                "properties": node.properties,
                "confidence": node.confidence,
                "source": node.source
            })

    def _add_relationship_to_neo4j(self, relationship: GraphRelationship):
        """Add relationship to Neo4j database"""
        with self.driver.session() as session:
            query = """
            MATCH (a), (b)
            WHERE a.id = $source_id AND b.id = $target_id
            MERGE (a)-[r:%s]->(b)
            SET r += $properties
            SET r.confidence = $confidence
            SET r.source = $source
            SET r.last_updated = timestamp()
            """ % relationship.relationship_type.value
            
            session.run(query, {
                "source_id": relationship.source_id,
                "target_id": relationship.target_id,
                "properties": relationship.properties,
                "confidence": relationship.confidence,
                "source": relationship.source
            })

    def build_from_database(self) -> nx.MultiDiGraph:
        """Build graph from existing database records"""
        from gov_analysis.models.member import Member
        from gov_analysis.models.transaction import StockTransaction
        from gov_analysis.models.donation import Donation
        from gov_analysis.models.relationship import EntityRelationship
        from gov_analysis.models.disclosure import FinancialDisclosure

        # Add members
        members = self.db.query(Member).all()
        for member in members:
            node = GraphNode(
                id=f"member_{member.id}",
                node_type=NodeType.PERSON,
                properties={
                    "name": f"{member.first_name} {member.last_name}",
                    "party": member.party.value if member.party else None,
                    "chamber": member.chamber.value if member.chamber else None,
                    "state": member.state,
                    "district": member.district,
                    "source": "database"
                },
                confidence=1.0,
                source="database"
            )
            self.add_node(node)

        # Add stock transactions
        transactions = self.db.query(StockTransaction).all()
        for trans in transactions:
            # Add transaction node
            transaction_node = GraphNode(
                id=f"transaction_{trans.id}",
                node_type=NodeType.TRANSACTION,
                properties={
                    "transaction_type": trans.transaction_type.value if trans.transaction_type else None,
                    "amount_lower": float(trans.amount_lower) if trans.amount_lower else None,
                    "amount_upper": float(trans.amount_upper) if trans.amount_upper else None,
                    "amount_estimated": float(trans.amount_estimated) if trans.amount_estimated else None,
                    "transaction_date": trans.transaction_date.isoformat() if trans.transaction_date else None,
                    "filing_date": trans.filed_date.isoformat() if trans.filed_date else None,
                    "ticker": trans.ticker,
                    "security_name": trans.security_name,
                    "security_type": trans.security_type,
                    "owner": trans.owner,
                    "source": "database"
                },
                confidence=1.0,
                source="database"
            )
            self.add_node(transaction_node)

            # Add relationship from member to transaction
            relationship = GraphRelationship(
                source_id=f"member_{trans.member_id}",
                target_id=f"transaction_{trans.id}",
                relationship_type=RelationshipType.TRADED,
                properties={
                    "transaction_type": trans.transaction_type.value if trans.transaction_type else None,
                    "amount": float(trans.amount_estimated) if trans.amount_estimated else None,
                    "date": trans.transaction_date.isoformat() if trans.transaction_date else None
                },
                confidence=1.0,
                source="database"
            )
            self.add_relationship(relationship)

            # Add financial instrument node if ticker exists
            if trans.ticker:
                instrument_node = GraphNode(
                    id=f"stock_{trans.ticker}",
                    node_type=NodeType.FINANCIAL_INSTRUMENT,
                    properties={
                        "ticker": trans.ticker,
                        "name": trans.security_name,
                        "type": trans.security_type,
                        "source": "database"
                    },
                    confidence=1.0,
                    source="database"
                )
                self.add_node(instrument_node)

                # Add relationship from transaction to instrument
                instrument_relationship = GraphRelationship(
                    source_id=f"transaction_{trans.id}",
                    target_id=f"stock_{trans.ticker}",
                    relationship_type=RelationshipType.FINANCIAL_ASSOCIATION,
                    properties={
                        "ticker": trans.ticker,
                        "security_name": trans.security_name
                    },
                    confidence=1.0,
                    source="database"
                )
                self.add_relationship(instrument_relationship)

        # Add donations
        donations = self.db.query(Donation).filter(Donation.member_id.isnot(None)).all()
        for don in donations:
            if don.member_id:
                # Add relationship from donor to member
                relationship = GraphRelationship(
                    source_id=f"donor_{don.donor_name or 'unknown'}",
                    target_id=f"member_{don.member_id}",
                    relationship_type=RelationshipType.DONATED_TO,
                    properties={
                        "amount": float(don.amount) if don.amount else 0,
                        "date": don.donation_date.isoformat() if don.donation_date else None,
                        "employer": don.employer,
                        "occupation": don.occupation
                    },
                    confidence=1.0,
                    source="database"
                )
                self.add_relationship(relationship)

        # Add custom relationships
        relationships = self.db.query(EntityRelationship).all()
        for rel in relationships:
            relationship = GraphRelationship(
                source_id=f"{rel.source_type}_{rel.source_id}",
                target_id=f"{rel.target_type}_{rel.target_id}",
                relationship_type=RelationshipType(rel.relationship_type),
                properties=rel.properties or {},
                confidence=rel.confidence,
                source="database"
            )
            self.add_relationship(relationship)

        return self.graph

    def find_paths(self, source_id: str, target_id: str, max_depth: int = 3) -> List[List[str]]:
        """Find all paths between two nodes up to max_depth"""
        try:
            paths = list(nx.all_simple_paths(self.graph, source_id, target_id, cutoff=max_depth))
            return paths
        except nx.NetworkXNoPath:
            return []
        except Exception as e:
            logger.error(f"Error finding paths from {source_id} to {target_id}: {e}")
            return []

    def find_shortest_path(self, source_id: str, target_id: str) -> List[str]:
        """Find shortest path between two nodes"""
        try:
            path = nx.shortest_path(self.graph, source_id, target_id)
            return path
        except nx.NetworkXNoPath:
            return []
        except Exception as e:
            logger.error(f"Error finding shortest path from {source_id} to {target_id}: {e}")
            return []

    def get_connected_entities(self, entity_id: str, max_depth: int = 2) -> Dict[str, Any]:
        """Get all entities connected to a given entity"""
        try:
            # Get neighbors within max_depth
            neighbors = set()
            current_level = {entity_id}
            
            for depth in range(max_depth):
                next_level = set()
                for node in current_level:
                    if node in self.graph:
                        next_level.update(self.graph.neighbors(node))
                        next_level.update([n for n in self.graph if node in self.graph.neighbors(n)])
                neighbors.update(next_level)
                current_level = next_level

            # Build result
            result = {
                "nodes": [],
                "edges": [],
                "statistics": {
                    "total_nodes": len(neighbors) + 1,
                    "total_edges": 0,
                    "node_types": defaultdict(int),
                    "relationship_types": defaultdict(int)
                }
            }

            # Add nodes
            for node_id in neighbors:
                if node_id in self.graph:
                    node_data = self.graph.nodes[node_id]
                    result["nodes"].append({
                        "id": node_id,
                        "type": node_data.get("node_type", "Unknown"),
                        "properties": node_data.get("properties", {}),
                        "confidence": node_data.get("confidence", 1.0)
                    })
                    result["statistics"]["node_types"][node_data.get("node_type", "Unknown")] += 1

            # Add edges
            for u, v, data in self.graph.edges(data=True):
                if u in neighbors or v in neighbors:
                    result["edges"].append({
                        "source": u,
                        "target": v,
                        "type": data.get("relationship_type", "Unknown"),
                        "properties": {k: v for k, v in data.items() if k != "relationship_type"},
                        "confidence": data.get("confidence", 1.0)
                    })
                    result["statistics"]["relationship_types"][data.get("relationship_type", "Unknown")] += 1
                    result["statistics"]["total_edges"] += 1

            return result

        except Exception as e:
            logger.error(f"Error getting connected entities for {entity_id}: {e}")
            return {"nodes": [], "edges": [], "statistics": {}}

    def analyze_influence_network(self, member_id: int) -> Dict[str, Any]:
        """Analyze influence network for a specific member"""
        node_id = f"member_{member_id}"
        
        if node_id not in self.graph:
            return {"error": f"Member {member_id} not found in graph"}

        try:
            # Get in-degree and out-degree
            in_degree = self.graph.in_degree(node_id)
            out_degree = self.graph.out_degree(node_id)

            # Get influencers (nodes that influence this member)
            influencers = []
            for predecessor in self.graph.predecessors(node_id):
                edge_data = self.graph.get_edge_data(predecessor, node_id)
                if edge_data:
                    influencers.append({
                        "node_id": predecessor,
                        "node_data": self.graph.nodes[predecessor],
                        "relationships": edge_data
                    })

            # Get influenced (nodes this member influences)
            influenced = []
            for successor in self.graph.successors(node_id):
                edge_data = self.graph.get_edge_data(node_id, successor)
                if edge_data:
                    influenced.append({
                        "node_id": successor,
                        "node_data": self.graph.nodes[successor],
                        "relationships": edge_data
                    })

            # Calculate centrality measures
            try:
                # PageRank
                pagerank = nx.pagerank(self.graph)
                member_pagerank = pagerank.get(node_id, 0)

                # Betweenness centrality
                betweenness = nx.betweenness_centrality(self.graph)
                member_betweenness = betweenness.get(node_id, 0)

                # Closeness centrality
                closeness = nx.closeness_centrality(self.graph)
                member_closeness = closeness.get(node_id, 0)
            except:
                member_pagerank = member_betweenness = member_closeness = 0

            return {
                "member_id": member_id,
                "node_id": node_id,
                "in_degree": in_degree,
                "out_degree": out_degree,
                "influencers": influencers,
                "influenced": influenced,
                "centrality": {
                    "pagerank": member_pagerank,
                    "betweenness": member_betweenness,
                    "closeness": member_closeness
                },
                "influence_score": (in_degree + out_degree + member_pagerank * 100) / 3
            }

        except Exception as e:
            logger.error(f"Error analyzing influence network for member {member_id}: {e}")
            return {"error": str(e)}

    def detect_communities(self) -> List[List[str]]:
        """Detect communities in the graph using Louvain algorithm"""
        try:
            import community_louvain as community
            
            # Convert to undirected graph for community detection
            undirected_graph = self.graph.to_undirected()
            
            # Detect communities
            partition = community.best_partition(undirected_graph)
            
            # Group nodes by community
            communities = defaultdict(list)
            for node, community_id in partition.items():
                communities[community_id].append(node)
            
            return list(communities.values())
            
        except ImportError:
            logger.warning("python-louvain not available, using simple connected components")
            return list(nx.connected_components(self.graph.to_undirected()))
        except Exception as e:
            logger.error(f"Error detecting communities: {e}")
            return []

    def detect_anomalies(self) -> List[Dict[str, Any]]:
        """Detect anomalous patterns in the graph"""
        anomalies = []
        
        try:
            # 1. Unusually high-degree nodes
            degrees = dict(self.graph.degree())
            avg_degree = sum(degrees.values()) / len(degrees) if degrees else 0
            high_degree_threshold = avg_degree * 3
            
            for node_id, degree in degrees.items():
                if degree > high_degree_threshold:
                    anomalies.append({
                        "type": "HIGH_DEGREE_NODE",
                        "node_id": node_id,
                        "degree": degree,
                        "average_degree": avg_degree,
                        "severity": "high" if degree > high_degree_threshold * 2 else "medium"
                    })

            # 2. Suspicious transaction patterns
            transaction_nodes = [n for n, data in self.graph.nodes(data=True) 
                               if data.get("node_type") == NodeType.TRANSACTION.value]
            
            for tx_node in transaction_nodes:
                # Check for transactions with very high amounts
                tx_data = self.graph.nodes[tx_node]
                amount = tx_data.get("properties", {}).get("amount_estimated", 0)
                
                if amount and amount > 10000000:  # > $10M
                    anomalies.append({
                        "type": "HIGH_VALUE_TRANSACTION",
                        "node_id": tx_node,
                        "amount": amount,
                        "severity": "high"
                    })

            # 3. Circular relationships (potential money laundering)
            try:
                cycles = list(nx.simple_cycles(self.graph))
                for cycle in cycles:
                    if len(cycle) >= 3:  # Ignore self-loops and 2-cycles
                        anomalies.append({
                            "type": "CIRCULAR_RELATIONSHIP",
                            "cycle": cycle,
                            "length": len(cycle),
                            "severity": "medium" if len(cycle) < 5 else "high"
                        })
            except:
                pass  # Simple cycles detection may fail on large graphs

            # 4. Temporal anomalies
            temporal_nodes = [n for n, data in self.graph.nodes(data=True) 
                            if data.get("node_type") == NodeType.TEMPORAL.value]
            
            # Look for temporal nodes with unusual confidence scores
            for temp_node in temporal_nodes:
                temp_data = self.graph.nodes[temp_node]
                if temp_data.get("confidence", 1.0) < 0.5:
                    anomalies.append({
                        "type": "LOW_CONFIDENCE_TEMPORAL",
                        "node_id": temp_node,
                        "confidence": temp_data.get("confidence"),
                        "severity": "low"
                    })

        except Exception as e:
            logger.error(f"Error detecting anomalies: {e}")

        return anomalies

    def export_to_cytoscape(self) -> Dict[str, List[Dict]]:
        """Export graph for Cytoscape.js visualization"""
        elements = {
            "nodes": [],
            "edges": []
        }

        # Export nodes
        for node_id, data in self.graph.nodes(data=True):
            node_element = {
                "data": {
                    "id": node_id,
                    "label": data.get("properties", {}).get("name", node_id),
                    "type": data.get("node_type", "Unknown"),
                    "confidence": data.get("confidence", 1.0)
                }
            }
            
            # Add visual properties based on node type
            node_type = data.get("node_type", "Unknown")
            if node_type == NodeType.PERSON.value:
                node_element["data"]["color"] = "#2196F3"
            elif node_type == NodeType.ORGANIZATION.value:
                node_element["data"]["color"] = "#4CAF50"
            elif node_type == NodeType.FINANCIAL_INSTRUMENT.value:
                node_element["data"]["color"] = "#FF9800"
            elif node_type == NodeType.TRANSACTION.value:
                node_element["data"]["color"] = "#F44336"
            else:
                node_element["data"]["color"] = "#9E9E9E"

            elements["nodes"].append(node_element)

        # Export edges
        for source, target, data in self.graph.edges(data=True):
            edge_element = {
                "data": {
                    "source": source,
                    "target": target,
                    "type": data.get("relationship_type", "Unknown"),
                    "confidence": data.get("confidence", 1.0),
                    "label": data.get("relationship_type", "Unknown")
                }
            }

            # Add visual properties based on relationship type
            rel_type = data.get("relationship_type", "Unknown")
            if rel_type == RelationshipType.DONATED_TO.value:
                edge_element["data"]["color"] = "#E91E63"
                edge_element["data"]["style"] = "dashed"
            elif rel_type == RelationshipType.TRADED.value:
                edge_element["data"]["color"] = "#9C27B0"
                edge_element["data"]["style"] = "solid"
            elif rel_type == RelationshipType.OWNS.value:
                edge_element["data"]["color"] = "#00BCD4"
                edge_element["data"]["style"] = "dotted"
            else:
                edge_element["data"]["color"] = "#607D8B"
                edge_element["data"]["style"] = "solid"

            elements["edges"].append(edge_element)

        return elements

    def query_neo4j(self, cypher_query: str, parameters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Execute a Cypher query on Neo4j"""
        if not self.neo4j_enabled:
            raise Exception("Neo4j not available")
        
        try:
            with self.driver.session() as session:
                result = session.run(cypher_query, parameters or {})
                return [record.data() for record in result]
        except Exception as e:
            logger.error(f"Error executing Cypher query: {e}")
            return []

    def close(self):
        """Close the graph and Neo4j connection"""
        if self.neo4j_enabled and self.driver:
            self.driver.close()

    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive graph statistics"""
        try:
            num_nodes = self.graph.number_of_nodes()
            num_edges = self.graph.number_of_edges()
            
            # Node type distribution
            node_types = defaultdict(int)
            for _, data in self.graph.nodes(data=True):
                node_types[data.get("node_type", "Unknown")] += 1

            # Relationship type distribution
            rel_types = defaultdict(int)
            for _, _, data in self.graph.edges(data=True):
                rel_types[data.get("relationship_type", "Unknown")] += 1

            # Basic graph metrics
            try:
                avg_degree = sum(dict(self.graph.degree()).values()) / num_nodes if num_nodes > 0 else 0
                density = nx.density(self.graph)
                num_components = nx.number_weakly_connected_components(self.graph)
            except:
                avg_degree = density = num_components = 0

            return {
                "total_nodes": num_nodes,
                "total_edges": num_edges,
                "node_types": dict(node_types),
                "relationship_types": dict(rel_types),
                "average_degree": avg_degree,
                "density": density,
                "weakly_connected_components": num_components,
                "neo4j_enabled": self.neo4j_enabled
            }
        except Exception as e:
            logger.error(f"Error getting graph statistics: {e}")
            return {}

    def build_from_nlp_results(self, nlp_results: Dict[str, Any], source: str = "nlp") -> bool:
        """Build graph from NLP processing results"""
        try:
            # Add entities as nodes
            for entity in nlp_results.get("entities", []):
                node = GraphNode(
                    id=f"{entity.entity_type}_{entity.text.replace(' ', '_')}",
                    node_type=NodeType(entity.entity_type),
                    properties={
                        "text": entity.text,
                        "label": entity.label,
                        "normalized_value": entity.normalized_value,
                        "source": entity.metadata.get("source", source) if entity.metadata else source
                    },
                    confidence=entity.confidence,
                    source=source
                )
                self.add_node(node)

            # Add relationships
            for relationship in nlp_results.get("relationships", []):
                rel = GraphRelationship(
                    source_id=f"{relationship.source.entity_type}_{relationship.source.text.replace(' ', '_')}",
                    target_id=f"{relationship.target.entity_type}_{relationship.target.text.replace(' ', '_')}",
                    relationship_type=RelationshipType(relationship.relationship_type),
                    properties={
                        "context": relationship.context,
                        "sentence": relationship.sentence
                    },
                    confidence=relationship.confidence,
                    source=source
                )
                self.add_relationship(rel)

            # Add temporal events
            for event in nlp_results.get("temporal_events", []):
                event_node = GraphNode(
                    id=f"event_{event.event_type}_{event.date.isoformat() if event.date else 'unknown'}",
                    node_type=NodeType.EVENT,
                    properties={
                        "event_type": event.event_type,
                        "date": event.date.isoformat() if event.date else None,
                        "context": event.context
                    },
                    confidence=event.confidence,
                    source=source
                )
                self.add_node(event_node)

                # Connect entities to event
                for entity in event.entities:
                    rel = GraphRelationship(
                        source_id=f"{entity.entity_type}_{entity.text.replace(' ', '_')}",
                        target_id=event_node.id,
                        relationship_type=RelationshipType.TEMPORAL_ASSOCIATION,
                        properties={"event_type": event.event_type},
                        confidence=event.confidence,
                        source=source
                    )
                    self.add_relationship(rel)

            return True
        except Exception as e:
            logger.error(f"Error building graph from NLP results: {e}")
            return False