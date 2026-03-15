import spacy
from typing import List, Dict, Any, Optional, Set
from collections import defaultdict
from datetime import datetime
import networkx as nx

from gov_analysis.config import settings


class NLPProcessor:
    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.spacy_model
        self.nlp = None

    def _load_model(self):
        if self.nlp is None:
            try:
                self.nlp = spacy.load(self.model_name)
            except OSError:
                print(f"Downloading spacy model: {self.model_name}")
                import subprocess

                subprocess.run(["python", "-m", "spacy", "download", self.model_name])
                self.nlp = spacy.load(self.model_name)
        return self.nlp

    def process_text(self, text: str) -> spacy.tokens.Doc:
        nlp = self._load_model()
        return nlp(text)

    def extract_entities(self, text: str) -> List[Dict[str, str]]:
        doc = self.process_text(text)

        entities = []
        for ent in doc.ents:
            entities.append(
                {
                    "text": ent.text,
                    "label": ent.label_,
                    "start": ent.start_char,
                    "end": ent.end_char,
                }
            )

        return entities

    def extract_persons(self, text: str) -> List[str]:
        doc = self.process_text(text)
        persons = [ent.text for ent in doc.ents if ent.label_ == "PERSON"]
        return list(set(persons))

    def extract_organizations(self, text: str) -> List[str]:
        doc = self.process_text(text)
        orgs = [ent.text for ent in doc.ents if ent.label_ == "ORG"]
        return list(set(orgs))

    def extract_money(self, text: str) -> List[Dict[str, str]]:
        doc = self.process_text(text)
        money = []
        for ent in doc.ents:
            if ent.label_ == "MONEY":
                money.append({"text": ent.text, "start": ent.start_char, "end": ent.end_char})
        return money

    def extract_dates(self, text: str) -> List[Dict[str, str]]:
        doc = self.process_text(text)
        dates = []
        for ent in doc.ents:
            if ent.label_ in ("DATE", "TIME"):
                dates.append(
                    {
                        "text": ent.text,
                        "label": ent.label_,
                        "start": ent.start_char,
                        "end": ent.end_char,
                    }
                )
        return dates

    def get_sentiment(self, text: str) -> Dict[str, float]:
        doc = self.process_text(text)

        if doc.has_annotation("SENTIMENT"):
            return {"sentiment": doc.sentiment}

        positive_words = {
            "good",
            "great",
            "excellent",
            "positive",
            "profit",
            "gain",
            "increase",
            "growth",
        }
        negative_words = {"bad", "negative", "loss", "decline", "decrease", "drop", "sell"}

        words = set(token.text.lower() for token in doc)

        pos_count = len(words.intersection(positive_words))
        neg_count = len(words.intersection(negative_words))

        if pos_count + neg_count == 0:
            return {"sentiment": 0.0}

        sentiment = (pos_count - neg_count) / (pos_count + neg_count)
        return {"sentiment": sentiment}

    def get_keywords(self, text: str, top_n: int = 10) -> List[str]:
        doc = self.process_text(text)

        keywords = []
        for token in doc:
            if not token.is_stop and not token.is_punct and token.pos_ in ("NOUN", "PROPN", "VERB"):
                keywords.append((token.text, token.lemma_))

        from collections import Counter

        keyword_counts = Counter([k[1] for k in keywords])

        return [word for word, _ in keyword_counts.most_common(top_n)]

    def extract_relationships(self, text: str) -> List[Dict[str, Any]]:
        doc = self.process_text(text)
        relationships = []

        for sent in doc.sents:
            for token in sent:
                if token.dep_ in ("nsubj", "dobj", "pobj", "nmod"):
                    rel = {
                        "subject": token.head.text,
                        "relation": token.dep_,
                        "object": token.text,
                        "sentence": sent.text,
                    }
                    relationships.append(rel)

        return relationships


class EntityLinker:
    def __init__(self, db_session):
        self.db = db_session

    def link_person(self, name: str) -> Optional[int]:
        from gov_analysis.models.member import Member
        from sqlalchemy import or_

        parts = name.strip().split()
        if len(parts) >= 2:
            last_name = parts[-1]
            first_name = " ".join(parts[:-1])

            member = (
                self.db.query(Member)
                .filter(
                    or_(
                        Member.first_name.ilike(f"%{first_name}%"),
                        Member.nickname.ilike(f"%{first_name}%"),
                    ),
                    Member.last_name.ilike(f"%{last_name}%"),
                )
                .first()
            )

            if member:
                return member.id

        return None

    def link_ticker(self, ticker: str) -> Optional[str]:
        return ticker.upper() if ticker else None

    def link_organization(self, org_name: str) -> Optional[str]:
        return org_name.upper() if org_name else None


class RelationshipExtractor:
    def __init__(self, db_session):
        self.db = db_session
        self.nlp = NLPProcessor()

    def extract_transaction_relationships(self, transaction_data: dict) -> List[Dict[str, Any]]:
        relationships = []

        relationships.append(
            {
                "source_type": "member",
                "source_id": transaction_data.get("member_id"),
                "target_type": "stock",
                "target_id": transaction_data.get("ticker"),
                "relationship_type": "traded",
                "properties": {
                    "transaction_type": transaction_data.get("transaction_type"),
                    "amount": transaction_data.get("amount_estimated"),
                    "date": transaction_data.get("transaction_date"),
                },
            }
        )

        return relationships

    def extract_donation_relationships(self, donation_data: dict) -> List[Dict[str, Any]]:
        relationships = []

        if donation_data.get("member_id"):
            relationships.append(
                {
                    "source_type": "donor",
                    "source_id": donation_data.get("donor_id") or donation_data.get("donor_name"),
                    "target_type": "member",
                    "target_id": donation_data.get("member_id"),
                    "relationship_type": "donated_to",
                    "properties": {
                        "amount": donation_data.get("amount"),
                        "date": donation_data.get("donation_date"),
                    },
                }
            )

        if donation_data.get("committee_id"):
            relationships.append(
                {
                    "source_type": "member",
                    "source_id": donation_data.get("member_id"),
                    "target_type": "committee",
                    "target_id": donation_data.get("committee_id"),
                    "relationship_type": "received_donation_from",
                    "properties": {
                        "amount": donation_data.get("amount"),
                        "date": donation_data.get("donation_date"),
                    },
                }
            )

        return relationships

    def extract_disclosure_relationships(self, disclosure_data: dict) -> List[Dict[str, Any]]:
        relationships = []

        relationships.append(
            {
                "source_type": "member",
                "source_id": disclosure_data.get("member_id"),
                "target_type": "disclosure",
                "target_id": disclosure_data.get("id"),
                "relationship_type": "filed",
                "properties": {
                    "filing_year": disclosure_data.get("filing_year"),
                    "filing_type": disclosure_data.get("filing_type"),
                },
            }
        )

        return relationships

    def extract_industry_relationships(
        self, member_id: int, donors: List[dict]
    ) -> List[Dict[str, Any]]:
        relationships = []

        industry_map = {
            "technology": ["tech", "software", "computer", "internet", "data"],
            "finance": ["bank", "finance", "investment", "securities", "insurance"],
            "healthcare": ["health", "pharma", "medical", "hospital", "insurance"],
            "energy": ["energy", "oil", "gas", "renewable", "utility"],
            "defense": ["defense", "military", "aerospace", "contractor"],
        }

        for donor in donors:
            employer = donor.get("employer", "").lower()
            for industry, keywords in industry_map.items():
                if any(kw in employer for kw in keywords):
                    relationships.append(
                        {
                            "source_type": "member",
                            "source_id": member_id,
                            "target_type": "industry",
                            "target_id": industry,
                            "relationship_type": "receives_donations_from",
                            "properties": {
                                "donor_name": donor.get("donor_name"),
                                "amount": donor.get("amount"),
                            },
                            "confidence": 0.7,
                        }
                    )
                    break

        return relationships


class KnowledgeGraph:
    def __init__(self, db_session):
        self.db = db_session
        self.graph = nx.MultiDiGraph()

    def build_from_db(self) -> nx.MultiDiGraph:
        from gov_analysis.models.member import Member
        from gov_analysis.models.transaction import StockTransaction
        from gov_analysis.models.donation import Donation
        from gov_analysis.models.relationship import EntityRelationship

        members = self.db.query(Member).all()
        for member in members:
            self.graph.add_node(
                f"member_{member.id}",
                entity_type="member",
                name=f"{member.first_name} {member.last_name}",
                party=member.party.value if member.party else None,
                chamber=member.chamber.value if member.chamber else None,
                state=member.state,
            )

        transactions = self.db.query(StockTransaction).all()
        for trans in transactions:
            self.graph.add_edge(
                f"member_{trans.member_id}",
                f"stock_{trans.ticker}",
                relationship="traded",
                transaction_type=trans.transaction_type.value if trans.transaction_type else None,
                amount=trans.amount_estimated,
                date=trans.transaction_date.isoformat() if trans.transaction_date else None,
            )

        donations = self.db.query(Donation).filter(Donation.member_id.isnot(None)).all()
        for don in donations:
            if don.member_id:
                self.graph.add_edge(
                    f"donor_{don.donor_name or 'unknown'}",
                    f"member_{don.member_id}",
                    relationship="donated_to",
                    amount=float(don.amount) if don.amount else 0,
                    date=don.donation_date.isoformat() if don.donation_date else None,
                )

        relationships = self.db.query(EntityRelationship).all()
        for rel in relationships:
            self.graph.add_edge(
                f"{rel.source_type}_{rel.source_id}",
                f"{rel.target_type}_{rel.target_id}",
                relationship=rel.relationship_type,
                confidence=rel.confidence,
                **(rel.properties or {}),
            )

        return self.graph

    def find_path(self, source_id: int, source_type: str, target_id: int, target_type: str) -> List:
        source_node = f"{source_type}_{source_id}"
        target_node = f"{target_type}_{target_id}"

        try:
            return nx.shortest_path(self.graph, source_node, target_node)
        except nx.NetworkXNoPath:
            return []

    def get_connected_entities(self, entity_id: int, entity_type: str, max_depth: int = 2) -> Dict:
        node = f"{entity_type}_{entity_id}"

        if node not in self.graph:
            return {"nodes": [], "edges": []}

        nodes = set()
        edges = []

        for depth in range(max_depth + 1):
            if depth == 0:
                nodes.add(node)
            else:
                for n in list(nodes):
                    neighbors = list(self.graph.neighbors(n))
                    for neighbor in neighbors:
                        nodes.add(neighbor)

        for u, v, data in self.graph.edges(data=True):
            if u in nodes and v in nodes:
                edges.append({"from": u, "to": v, **data})

        return {"nodes": [{"id": n, **self.graph.nodes[n]} for n in nodes], "edges": edges}

    def get_common_connections(
        self, entity_id_1: int, entity_type_1: str, entity_id_2: int, entity_type_2: str
    ) -> List:
        node1 = f"{entity_type_1}_{entity_id_1}"
        node2 = f"{entity_type_2}_{entity_id_2}"

        neighbors1 = set(self.graph.neighbors(node1))
        neighbors2 = set(self.graph.neighbors(node2))

        common = neighbors1.intersection(neighbors2)

        return [{"node": n, **self.graph.nodes[n]} for n in common]

    def analyze_influence(self, member_id: int) -> Dict:
        from collections import defaultdict

        node = f"member_{member_id}"

        if node not in self.graph:
            return {"in_degree": 0, "out_degree": 0, "influencers": [], "influenced": []}

        in_degree = self.graph.in_degree(node)
        out_degree = self.graph.out_degree(node)

        influencers = []
        for predecessor in self.graph.predecessors(node):
            edge_data = self.graph.get_edge_data(predecessor, node)
            influencers.append(
                {
                    "node": predecessor,
                    **self.graph.nodes[predecessor],
                    "relationship": edge_data.get("relationship") if edge_data else None,
                }
            )

        influenced = []
        for successor in self.graph.successors(node):
            edge_data = self.graph.get_edge_data(node, successor)
            influenced.append(
                {
                    "node": successor,
                    **self.graph.nodes[successor],
                    "relationship": edge_data.get("relationship") if edge_data else None,
                }
            )

        return {
            "in_degree": in_degree,
            "out_degree": out_degree,
            "influencers": influencers,
            "influenced": influenced,
        }

    def export_to_cytoscape(self) -> List[Dict]:
        elements = []

        for node, data in self.graph.nodes(data=True):
            elements.append({"data": {"id": node, **data}})

        for u, v, data in self.graph.edges(data=True):
            elements.append({"data": {"source": u, "target": v, **data}})

        return elements
