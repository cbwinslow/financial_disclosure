"""
Enhanced NLP Processor for Financial and Government Data

This module provides advanced NLP capabilities specifically designed for
financial disclosures, government documents, and political finance analysis.
"""

import spacy
import re
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass
from datetime import datetime, date
import logging
from collections import defaultdict, Counter
import json

from gov_analysis.config import settings

logger = logging.getLogger(__name__)


@dataclass
class EnhancedEntity:
    text: str
    label: str
    start: int
    end: int
    confidence: float
    entity_type: str
    normalized_value: Optional[str] = None
    metadata: Dict[str, Any] = None


@dataclass
class Relationship:
    source: EnhancedEntity
    target: EnhancedEntity
    relationship_type: str
    confidence: float
    context: str
    sentence: str


@dataclass
class TemporalEvent:
    event_type: str
    entities: List[EnhancedEntity]
    date: Optional[date]
    confidence: float
    context: str


class FinancialDomainProcessor:
    """Enhanced NLP processor for financial and government documents"""
    
    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.spacy_model
        self.nlp = None
        self.financial_patterns = self._load_financial_patterns()
        self.political_patterns = self._load_political_patterns()
        self.temporal_patterns = self._load_temporal_patterns()

    def _load_financial_patterns(self) -> Dict[str, List[str]]:
        """Load financial domain-specific patterns"""
        return {
            "tickers": [
                r'\b[A-Z]{1,5}\b',  # Simple ticker patterns
                r'\b[A-Z]{1,5}\.\w+\b',  # Tickers with exchange
                r'\b[A-Z]{1,5}-\w+\b'  # Tickers with suffix
            ],
            "amounts": [
                r'\$\d+(?:,\d{3})*(?:\.\d{2})?',  # $1,000.00
                r'\d+(?:,\d{3})*(?:\.\d{2})?\s*(?:dollars|USD|usd)',  # 1,000 dollars
                r'(?:[Oo]ne|[Tt]wo|[Tt]hree|[Ff]our|[Ff]ive|[Ss]ix|[Ss]even|[Ee]ight|[Nn]ine|[Tt]en)\s+(?:thousand|hundred|million|billion)',  # Word amounts
                r'\b(?:[1-9]|[1-9]\d|100)\s*(?:percent|%)\b'  # Percentages
            ],
            "financial_instruments": [
                r'\b(?:stock|share|equity|security|bond|note|option|warrant|derivative)\b',
                r'\b(?:common|preferred|class\s+[A-Z])\s+(?:stock|share)\b',
                r'\b(?:call|put)\s+(?:option|warrant)\b'
            ],
            "companies": [
                r'\b(?:Inc\.?|Corp\.?|Ltd\.?|LLC|Co\.?|Company)\b',
                r'\b(?:Corporation|Incorporated|Limited|Partnership)\b'
            ]
        }

    def _load_political_patterns(self) -> Dict[str, List[str]]:
        """Load political domain-specific patterns"""
        return {
            "politicians": [
                r'\b(?:Senator|Representative|Congressman|Congresswoman|Rep\.|Sen\.)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b',
                r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Jr\.?|Sr\.?|III?|IV?)?\b',
                r'\b(?:the\s+)?(?:Senator|Representative|Congressman|Congresswoman)\s+from\s+[A-Z][a-z]+\b'
            ],
            "committees": [
                r'\b(?:Committee|Subcommittee)\s+on\s+[A-Z][a-zA-Z\s]+(?:Committee|Subcommittee)?\b',
                r'\b(?:House|Senate)\s+(?:Committee|Subcommittee)\s+(?:on\s+)?[A-Z][a-zA-Z\s]+\b',
                r'\b(?:Appropriations|Ways\s+and\s+Means|Finance|Judiciary|Energy\s+and\s+Commerce)\b'
            ],
            "legislation": [
                r'\b(?:H\.R\.|S\.|H\.J\.Res\.|S\.J\.Res\.|H\.Con\.Res\.|S\.Con\.Res\.|H\.Res\.|S\.Res\.)\s+\d+\b',
                r'\b(?:bill|resolution|amendment)\s+(?:to\s+)?[A-Z][a-zA-Z\s]+\b',
                r'\b(?:Public\s+Law|Private\s+Law)\s+\d+-\d+\b'
            ],
            "political_parties": [
                r'\b(?:Republican|Democrat|Independent|Green|Libertarian)\s+(?:Party)?\b',
                r'\b(?:GOP|R|D|I)\b'
            ]
        }

    def _load_temporal_patterns(self) -> Dict[str, List[str]]:
        """Load temporal expression patterns"""
        return {
            "dates": [
                r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}\b',
                r'\b\d{1,2}/\d{1,2}/\d{4}\b',
                r'\b\d{4}-\d{2}-\d{2}\b',
                r'\b(?:Q[1-4]|q[1-4])\s*\d{4}\b'
            ],
            "time_periods": [
                r'\b(?:fiscal\s+year|FY)\s+\d{4}\b',
                r'\b(?:calendar\s+year|CY)\s+\d{4}\b',
                r'\b(?:quarter|Q[1-4])\s+(?:\d{4})?\b',
                r'\b(?:month|week|day)\s+ending\s+[A-Z][a-z]+\s+\d{1,2},?\s+\d{4}\b'
            ]
        }

    def _load_model(self):
        """Load or download the spaCy model"""
        if self.nlp is None:
            try:
                self.nlp = spacy.load(self.model_name)
            except OSError:
                logger.info(f"Downloading spaCy model: {self.model_name}")
                import subprocess
                subprocess.run(["python", "-m", "spacy", "download", self.model_name])
                self.nlp = spacy.load(self.model_name)
        return self.nlp

    def process_document(self, text: str) -> Dict[str, Any]:
        """Process a document and extract all enhanced entities and relationships"""
        doc = self._load_model()(text)
        
        # Extract entities
        entities = self._extract_enhanced_entities(doc)
        
        # Extract relationships
        relationships = self._extract_relationships(doc, entities)
        
        # Extract temporal events
        temporal_events = self._extract_temporal_events(doc, entities)
        
        # Extract sentiment
        sentiment = self._analyze_sentiment(doc)
        
        # Extract key phrases
        key_phrases = self._extract_key_phrases(doc)
        
        return {
            "entities": entities,
            "relationships": relationships,
            "temporal_events": temporal_events,
            "sentiment": sentiment,
            "key_phrases": key_phrases,
            "metadata": {
                "document_length": len(text),
                "entity_count": len(entities),
                "relationship_count": len(relationships),
                "temporal_event_count": len(temporal_events)
            }
        }

    def _extract_enhanced_entities(self, doc) -> List[EnhancedEntity]:
        """Extract enhanced entities with domain-specific patterns"""
        entities = []
        
        # Standard spaCy entities
        for ent in doc.ents:
            entity = EnhancedEntity(
                text=ent.text,
                label=ent.label_,
                start=ent.start_char,
                end=ent.end_char,
                confidence=1.0,
                entity_type=self._classify_entity_type(ent.label_, ent.text),
                normalized_value=self._normalize_entity(ent.text, ent.label_),
                metadata={"source": "spacy"}
            )
            entities.append(entity)
        
        # Financial patterns
        for pattern_type, patterns in self.financial_patterns.items():
            for pattern in patterns:
                for match in re.finditer(pattern, doc.text, re.IGNORECASE):
                    # Check if this span already has an entity
                    if not any(e.start <= match.start() < e.end or e.start < match.end() <= e.end for e in entities):
                        entity = EnhancedEntity(
                            text=match.group(),
                            label=pattern_type.upper(),
                            start=match.start(),
                            end=match.end(),
                            confidence=0.8,
                            entity_type=self._classify_entity_type(pattern_type.upper(), match.group()),
                            normalized_value=self._normalize_entity(match.group(), pattern_type.upper()),
                            metadata={"source": "pattern", "pattern_type": pattern_type}
                        )
                        entities.append(entity)
        
        # Political patterns
        for pattern_type, patterns in self.political_patterns.items():
            for pattern in patterns:
                for match in re.finditer(pattern, doc.text, re.IGNORECASE):
                    if not any(e.start <= match.start() < e.end or e.start < match.end() <= e.end for e in entities):
                        entity = EnhancedEntity(
                            text=match.group(),
                            label=pattern_type.upper(),
                            start=match.start(),
                            end=match.end(),
                            confidence=0.7,
                            entity_type=self._classify_entity_type(pattern_type.upper(), match.group()),
                            normalized_value=self._normalize_entity(match.group(), pattern_type.upper()),
                            metadata={"source": "pattern", "pattern_type": pattern_type}
                        )
                        entities.append(entity)
        
        # Remove duplicates and sort by position
        entities = self._deduplicate_entities(entities)
        entities.sort(key=lambda x: x.start)
        
        return entities

    def _classify_entity_type(self, label: str, text: str) -> str:
        """Classify entity into our enhanced type system"""
        label_upper = label.upper()
        
        if label_upper in ['PERSON', 'POLITICIANS']:
            return 'PERSON'
        elif label_upper in ['ORG', 'COMPANIES', 'COMMITTEES']:
            return 'ORGANIZATION'
        elif label_upper in ['MONEY', 'AMOUNTS']:
            return 'FINANCIAL_INSTRUMENT'
        elif label_upper in ['GPE', 'LOC', 'FAC']:
            return 'LOCATION'
        elif label_upper in ['DATE', 'TIME', 'TEMPORAL']:
            return 'TEMPORAL'
        elif label_upper in ['EVENT', 'LEGISLATION']:
            return 'EVENT'
        elif label_upper in ['TICKERS', 'FINANCIAL_INSTRUMENTS']:
            return 'FINANCIAL_INSTRUMENT'
        elif label_upper in ['POLITICAL_PARTIES']:
            return 'POLITICAL_ENTITY'
        else:
            return 'OTHER'

    def _normalize_entity(self, text: str, label: str) -> Optional[str]:
        """Normalize entity text for consistency"""
        if label in ['PERSON', 'POLITICIANS']:
            # Normalize politician names
            return self._normalize_politician_name(text)
        elif label in ['ORG', 'COMPANIES']:
            # Normalize company names
            return self._normalize_company_name(text)
        elif label in ['MONEY', 'AMOUNTS']:
            # Normalize monetary values
            return self._normalize_monetary_value(text)
        elif label in ['DATE', 'TIME', 'TEMPORAL']:
            # Normalize dates
            return self._normalize_date(text)
        else:
            return text.strip()

    def _normalize_politician_name(self, name: str) -> str:
        """Normalize politician names"""
        # Remove titles and suffixes
        name = re.sub(r'\b(?:Senator|Representative|Congressman|Congresswoman|Rep\.|Sen\.)\s*', '', name, flags=re.IGNORECASE)
        name = re.sub(r'\s+(?:Jr\.?|Sr\.?|III?|IV?)\b', '', name, flags=re.IGNORECASE)
        return name.strip()

    def _normalize_company_name(self, name: str) -> str:
        """Normalize company names"""
        # Remove corporate suffixes
        name = re.sub(r'\s+(?:Inc\.?|Corp\.?|Ltd\.?|LLC|Co\.?|Company|Corporation|Incorporated|Limited|Partnership)\.?\b', '', name, flags=re.IGNORECASE)
        return name.strip()

    def _normalize_monetary_value(self, amount: str) -> str:
        """Normalize monetary values to USD"""
        amount = amount.replace('$', '').replace(',', '')
        
        # Handle word amounts
        word_to_num = {
            'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
            'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10
        }
        
        if any(word in amount.lower() for word in word_to_num.keys()):
            for word, num in word_to_num.items():
                amount = re.sub(rf'\b{word}\b', str(num), amount, flags=re.IGNORECASE)
        
        # Handle thousands, millions, billions
        multipliers = {
            'thousand': 1000, 'million': 1000000, 'billion': 1000000000
        }
        
        for word, multiplier in multipliers.items():
            if word in amount.lower():
                base_amount = re.search(r'\d+', amount)
                if base_amount:
                    return str(int(base_amount.group()) * multiplier)
        
        return amount

    def _normalize_date(self, date_str: str) -> str:
        """Normalize date strings"""
        try:
            # Try various date formats
            for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%B %d, %Y', '%b %d, %Y']:
                try:
                    dt = datetime.strptime(date_str, fmt)
                    return dt.strftime('%Y-%m-%d')
                except ValueError:
                    continue
        except:
            pass
        return date_str

    def _deduplicate_entities(self, entities: List[EnhancedEntity]) -> List[EnhancedEntity]:
        """Remove overlapping entities, keeping the most confident ones"""
        if not entities:
            return entities
        
        # Sort by confidence (descending) then by length (ascending)
        entities.sort(key=lambda x: (-x.confidence, x.end - x.start))
        
        result = []
        for entity in entities:
            # Check if this entity overlaps with any existing entity
            overlaps = False
            for existing in result:
                if (entity.start < existing.end and entity.end > existing.start):
                    overlaps = True
                    break
            
            if not overlaps:
                result.append(entity)
        
        return result

    def _extract_relationships(self, doc, entities: List[EnhancedEntity]) -> List[Relationship]:
        """Extract relationships between entities"""
        relationships = []
        
        # Extract relationships from dependency parsing
        for sent in doc.sents:
            sent_entities = [e for e in entities if sent.start_char <= e.start < sent.end_char]
            
            for i, source in enumerate(sent_entities):
                for j, target in enumerate(sent_entities[i+1:], i+1):
                    # Check for relationships in the sentence
                    relationship = self._find_relationship_in_sentence(source, target, sent)
                    if relationship:
                        relationships.append(relationship)
        
        # Extract relationships using pattern matching
        pattern_relationships = self._extract_pattern_relationships(doc.text, entities)
        relationships.extend(pattern_relationships)
        
        return relationships

    def _find_relationship_in_sentence(self, source: EnhancedEntity, target: EnhancedEntity, sent) -> Optional[Relationship]:
        """Find relationship between two entities in a sentence"""
        # Simple heuristic: if entities are close and have certain keywords between them
        sentence_text = sent.text
        
        # Find entities in sentence
        source_pos = sentence_text.find(source.text)
        target_pos = sentence_text.find(target.text)
        
        if source_pos == -1 or target_pos == -1:
            return None
        
        # Get text between entities
        if source_pos < target_pos:
            between_text = sentence_text[source_pos + len(source.text):target_pos]
            relationship_type = self._classify_relationship(between_text, source.entity_type, target.entity_type)
        else:
            between_text = sentence_text[target_pos + len(target.text):source_pos]
            relationship_type = self._classify_relationship(between_text, target.entity_type, source.entity_type)
        
        if relationship_type:
            return Relationship(
                source=source,
                target=target,
                relationship_type=relationship_type,
                confidence=0.6,
                context=between_text.strip(),
                sentence=sentence_text
            )
        
        return None

    def _classify_relationship(self, context: str, source_type: str, target_type: str) -> Optional[str]:
        """Classify relationship type based on context"""
        context_lower = context.lower()
        
        # Financial relationships
        if 'donated' in context_lower or 'contribution' in context_lower:
            return 'DONATED_TO'
        elif 'traded' in context_lower or 'bought' in context_lower or 'sold' in context_lower:
            return 'TRADED'
        elif 'owned' in context_lower or 'held' in context_lower:
            return 'OWNED'
        elif 'invested' in context_lower:
            return 'INVESTED_IN'
        
        # Political relationships
        elif 'sponsored' in context_lower or 'introduced' in context_lower:
            return 'SPONSORED'
        elif 'voted' in context_lower:
            return 'VOTED_ON'
        elif 'committee' in context_lower:
            return 'SERVES_ON'
        elif 'representing' in context_lower or 'from' in context_lower:
            return 'REPRESENTS'
        
        # General relationships
        elif 'affiliated' in context_lower or 'associated' in context_lower:
            return 'AFFILIATED_WITH'
        elif 'related' in context_lower or 'connected' in context_lower:
            return 'CONNECTED_TO'
        
        return None

    def _extract_pattern_relationships(self, text: str, entities: List[EnhancedEntity]) -> List[Relationship]:
        """Extract relationships using pattern matching"""
        relationships = []
        
        # Pattern: [Person] donated [Amount] to [Organization]
        donation_pattern = r'(\w+)\s+donated?\s+(\$?\d+(?:,\d{3})*(?:\.\d{2})?)\s+to\s+(\w+)'
        for match in re.finditer(donation_pattern, text, re.IGNORECASE):
            donor_name, amount, recipient_name = match.groups()
            
            donor = next((e for e in entities if e.text.lower() == donor_name.lower()), None)
            recipient = next((e for e in entities if e.text.lower() == recipient_name.lower()), None)
            amount_entity = next((e for e in entities if e.text == amount), None)
            
            if donor and recipient:
                relationships.append(Relationship(
                    source=donor,
                    target=recipient,
                    relationship_type='DONATED_TO',
                    confidence=0.9,
                    context=match.group(),
                    sentence=text
                ))
        
        return relationships

    def _extract_temporal_events(self, doc, entities: List[EnhancedEntity]) -> List[TemporalEvent]:
        """Extract temporal events and their associated entities"""
        temporal_events = []
        
        # Find temporal entities
        temporal_entities = [e for e in entities if e.entity_type == 'TEMPORAL']
        
        for temporal_entity in temporal_entities:
            # Find entities that are temporally related
            related_entities = []
            for entity in entities:
                if entity != temporal_entity:
                    # Simple proximity check
                    if abs(entity.start - temporal_entity.start) < 200:  # Within 200 characters
                        related_entities.append(entity)
            
            if related_entities:
                temporal_events.append(TemporalEvent(
                    event_type='TEMPORAL_ASSOCIATION',
                    entities=related_entities,
                    date=self._parse_date(temporal_entity.normalized_value),
                    confidence=0.7,
                    context=temporal_entity.text
                ))
        
        return temporal_events

    def _parse_date(self, date_str: Optional[str]) -> Optional[date]:
        """Parse date string to date object"""
        if not date_str:
            return None
        
        try:
            dt = datetime.strptime(date_str, '%Y-%m-%d')
            return dt.date()
        except ValueError:
            return None

    def _analyze_sentiment(self, doc) -> Dict[str, float]:
        """Analyze sentiment of the document"""
        # This is a basic implementation
        # In a real system, you'd use a more sophisticated sentiment analysis model
        
        text = doc.text.lower()
        
        positive_words = [
            'growth', 'increase', 'improve', 'success', 'profit', 'strong', 'positive',
            'expand', 'benefit', 'opportunity', 'win', 'gain', 'recover', 'stabilize',
            'favorable', 'optimistic', 'encouraging', 'progress', 'achievement'
        ]
        
        negative_words = [
            'decline', 'decrease', 'loss', 'problem', 'risk', 'challenge', 'difficult',
            'reduce', 'cut', 'layoff', 'bankrupt', 'fail', 'drop', 'worsen', 'concern',
            'negative', 'pessimistic', 'discouraging', 'setback', 'failure', 'crisis'
        ]
        
        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)
        total_words = len(text.split())
        
        if total_words == 0:
            return {"sentiment": 0.0, "positive": 0.0, "negative": 0.0, "neutral": 1.0}
        
        positive_score = positive_count / total_words
        negative_score = negative_count / total_words
        sentiment = positive_score - negative_score
        
        return {
            "sentiment": sentiment,
            "positive": positive_score,
            "negative": negative_score,
            "neutral": max(0.0, 1.0 - positive_score - negative_score)
        }

    def _extract_key_phrases(self, doc) -> List[str]:
        """Extract key phrases using noun chunks and named entities"""
        key_phrases = set()
        
        # Add named entities
        for ent in doc.ents:
            if ent.label_ in ['PERSON', 'ORG', 'GPE', 'EVENT']:
                key_phrases.add(ent.text)
        
        # Add noun chunks
        for chunk in doc.noun_chunks:
            if len(chunk.text.split()) >= 2:  # Only multi-word phrases
                key_phrases.add(chunk.text)
        
        # Filter and rank phrases
        filtered_phrases = []
        for phrase in key_phrases:
            phrase_lower = phrase.lower()
            # Skip common phrases
            if not any(word in phrase_lower for word in ['the', 'a', 'an', 'of', 'in', 'to', 'for']):
                filtered_phrases.append(phrase)
        
        # Sort by length (longer phrases first)
        filtered_phrases.sort(key=len, reverse=True)
        
        return filtered_phrases[:20]  # Return top 20

    def extract_financial_disclosure_entities(self, disclosure_text: str) -> Dict[str, List[EnhancedEntity]]:
        """Extract entities specifically from financial disclosure documents"""
        processed = self.process_document(disclosure_text)
        
        # Categorize entities by type
        categorized = {
            'politicians': [],
            'companies': [],
            'financial_instruments': [],
            'amounts': [],
            'dates': [],
            'relationships': processed['relationships'],
            'temporal_events': processed['temporal_events']
        }
        
        for entity in processed['entities']:
            if entity.entity_type == 'PERSON':
                categorized['politicians'].append(entity)
            elif entity.entity_type == 'ORGANIZATION':
                categorized['companies'].append(entity)
            elif entity.entity_type == 'FINANCIAL_INSTRUMENT':
                categorized['financial_instruments'].append(entity)
            elif entity.label in ['MONEY', 'AMOUNTS']:
                categorized['amounts'].append(entity)
            elif entity.entity_type == 'TEMPORAL':
                categorized['dates'].append(entity)
        
        return categorized

    def detect_potential_conflicts(self, disclosure_text: str) -> List[Dict[str, Any]]:
        """Detect potential conflicts of interest in disclosure text"""
        entities = self.extract_financial_disclosure_entities(disclosure_text)
        
        conflicts = []
        
        # Look for politician-company relationships
        for politician in entities['politicians']:
            for company in entities['companies']:
                # Check for temporal proximity
                politician_dates = [e for e in entities['dates'] if abs(e.start - politician.start) < 100]
                company_dates = [e for e in entities['dates'] if abs(e.start - company.start) < 100]
                
                overlapping_dates = set(politician_dates) & set(company_dates)
                
                if overlapping_dates:
                    conflicts.append({
                        'type': 'TEMPORAL_CONFLICT',
                        'politician': politician.text,
                        'company': company.text,
                        'dates': [d.text for d in overlapping_dates],
                        'confidence': 0.7,
                        'description': f'Potential conflict: {politician.text} and {company.text} mentioned in same time period'
                    })
        
        # Look for financial instrument relationships
        for politician in entities['politicians']:
            for instrument in entities['financial_instruments']:
                if abs(instrument.start - politician.start) < 50:  # Close proximity
                    conflicts.append({
                        'type': 'FINANCIAL_CONFLICT',
                        'politician': politician.text,
                        'instrument': instrument.text,
                        'confidence': 0.8,
                        'description': f'Potential conflict: {politician.text} mentioned near financial instrument {instrument.text}'
                    })
        
        return conflicts