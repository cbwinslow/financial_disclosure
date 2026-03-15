"""
Fraud Detection MCP Server

Advanced pattern analysis and anomaly detection for identifying potential
fraud, insider trading, and political malfeasance in financial disclosure data.
"""

import asyncio
from typing import Optional, Dict, List, Any, Callable
from datetime import datetime, date, timedelta
from dataclasses import dataclass
import logging
from collections import defaultdict, Counter
import statistics
import math

from gov_analysis.config import settings
from gov_analysis.nlp.enhanced_processor import FinancialDomainProcessor
from gov_analysis.graph.enhanced_knowledge import EnhancedKnowledgeGraph

logger = logging.getLogger(__name__)


@dataclass
class FraudIndicator:
    indicator_type: str
    severity: str  # "low", "medium", "high", "critical"
    confidence: float
    description: str
    evidence: List[Dict[str, Any]]
    timestamp: datetime


@dataclass
class RiskAssessment:
    entity_id: str
    entity_type: str
    risk_score: float  # 0.0 to 1.0
    risk_level: str  # "low", "medium", "high", "critical"
    indicators: List[FraudIndicator]
    recommendations: List[str]


@dataclass
class InsiderTradingAlert:
    politician_id: str
    politician_name: str
    stock_ticker: str
    trade_date: date
    trade_type: str
    trade_amount: float
    suspicious_score: float
    reasons: List[str]
    timing_analysis: Dict[str, Any]


class FraudDetectionServer:
    """MCP Server for advanced fraud detection and pattern analysis"""
    
    def __init__(self, db_session=None, progress_callback: Optional[Callable[[str], None]] = None):
        self.db = db_session
        self.progress_callback = progress_callback
        self.nlp_processor = FinancialDomainProcessor()
        self.knowledge_graph = EnhancedKnowledgeGraph(db_session)
        
        # Configuration
        self.config = {
            "insider_trading_threshold": 0.7,
            "anomaly_threshold": 2.5,  # Standard deviations
            "timing_window_days": 30,
            "high_value_threshold": 1000000,  # $1M
            "frequency_threshold": 10  # Transactions per month
        }

    def _log(self, message: str):
        if self.progress_callback:
            self.progress_callback(message)
        logger.info(message)

    async def detect_insider_trading_patterns(
        self,
        politician_id: int,
        days_back: int = 90
    ) -> List[InsiderTradingAlert]:
        """
        Detect potential insider trading patterns for a politician
        
        Args:
            politician_id: ID of the politician to analyze
            days_back: Number of days to look back
        """
        try:
            self._log(f"Analyzing insider trading patterns for politician {politician_id}")
            
            # Get politician's trades
            trades = await self._get_politician_trades(politician_id, days_back)
            
            alerts = []
            
            for trade in trades:
                # Analyze each trade for suspicious patterns
                alert = await self._analyze_trade_for_insider_trading(trade, politician_id)
                if alert:
                    alerts.append(alert)
            
            # Cross-reference with news and legislative activity
            alerts = await self._cross_reference_with_external_data(alerts, days_back)
            
            return alerts
            
        except Exception as e:
            self._log(f"Error detecting insider trading patterns: {e}")
            return []

    async def detect_campaign_finance_anomalies(
        self,
        politician_id: int,
        days_back: int = 365
    ) -> List[FraudIndicator]:
        """
        Detect anomalies in campaign finance data
        
        Args:
            politician_id: ID of the politician to analyze
            days_back: Number of days to look back
        """
        try:
            self._log(f"Analyzing campaign finance anomalies for politician {politician_id}")
            
            # Get donation data
            donations = await self._get_politician_donations(politician_id, days_back)
            
            indicators = []
            
            # 1. Unusual donation patterns
            indicators.extend(self._detect_unusual_donation_patterns(donations))
            
            # 2. Circular donation patterns
            indicators.extend(self._detect_circular_donations(donations))
            
            # 3. Donor clustering analysis
            indicators.extend(self._detect_donor_clustering(donations))
            
            # 4. Timing analysis relative to votes/legislation
            indicators.extend(await self._analyze_donation_timing(politician_id, donations))
            
            return indicators
            
        except Exception as e:
            self._log(f"Error detecting campaign finance anomalies: {e}")
            return []

    async def detect_financial_disclosure_inconsistencies(
        self,
        politician_id: int,
        years_back: int = 3
    ) -> List[FraudIndicator]:
        """
        Detect inconsistencies in financial disclosure reports
        
        Args:
            politician_id: ID of the politician to analyze
            years_back: Number of years to analyze
        """
        try:
            self._log(f"Analyzing financial disclosure inconsistencies for politician {politician_id}")
            
            # Get disclosure data
            disclosures = await self._get_politician_disclosures(politician_id, years_back)
            
            indicators = []
            
            # 1. Missing asset declarations
            indicators.extend(self._detect_missing_assets(disclosures))
            
            # 2. Inconsistent valuations
            indicators.extend(self._detect_valuation_inconsistencies(disclosures))
            
            # 3. Unusual transaction timing
            indicators.extend(self._detect_unusual_transaction_timing(disclosures))
            
            # 4. Cross-reference with known conflicts
            indicators.extend(await self._cross_reference_conflicts(politician_id, disclosures))
            
            return indicators
            
        except Exception as e:
            self._log(f"Error detecting financial disclosure inconsistencies: {e}")
            return []

    async def perform_comprehensive_risk_assessment(
        self,
        politician_id: int,
        analysis_period_days: int = 365
    ) -> RiskAssessment:
        """
        Perform comprehensive risk assessment for a politician
        
        Args:
            politician_id: ID of the politician to assess
            analysis_period_days: Number of days to analyze
        """
        try:
            self._log(f"Performing comprehensive risk assessment for politician {politician_id}")
            
            # Collect all indicators
            indicators = []
            
            # 1. Insider trading indicators
            insider_alerts = await self.detect_insider_trading_patterns(
                politician_id, analysis_period_days
            )
            for alert in insider_alerts:
                indicators.append(FraudIndicator(
                    indicator_type="INSIDER_TRADING",
                    severity="high" if alert.suspicious_score > 0.8 else "medium",
                    confidence=alert.suspicious_score,
                    description=f"Suspicious trade in {alert.stock_ticker}",
                    evidence=[{
                        "trade_date": alert.trade_date.isoformat(),
                        "trade_type": alert.trade_type,
                        "amount": alert.trade_amount,
                        "reasons": alert.reasons
                    }],
                    timestamp=datetime.now()
                ))
            
            # 2. Campaign finance anomalies
            campaign_indicators = await self.detect_campaign_finance_anomalies(
                politician_id, analysis_period_days
            )
            indicators.extend(campaign_indicators)
            
            # 3. Disclosure inconsistencies
            disclosure_indicators = await self.detect_financial_disclosure_inconsistencies(
                politician_id, analysis_period_days // 365
            )
            indicators.extend(disclosure_indicators)
            
            # 4. Network analysis indicators
            network_indicators = await self._analyze_network_risks(politician_id)
            indicators.extend(network_indicators)
            
            # Calculate overall risk score
            risk_score = self._calculate_risk_score(indicators)
            risk_level = self._determine_risk_level(risk_score)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(indicators, risk_level)
            
            return RiskAssessment(
                entity_id=str(politician_id),
                entity_type="politician",
                risk_score=risk_score,
                risk_level=risk_level,
                indicators=indicators,
                recommendations=recommendations
            )
            
        except Exception as e:
            self._log(f"Error performing risk assessment: {e}")
            return RiskAssessment(
                entity_id=str(politician_id),
                entity_type="politician",
                risk_score=0.0,
                risk_level="unknown",
                indicators=[],
                recommendations=["Unable to perform assessment due to error"]
            )

    async def detect_systemic_risks(self, analysis_period_days: int = 365) -> Dict[str, Any]:
        """
        Detect systemic risks across all politicians
        
        Args:
            analysis_period_days: Number of days to analyze
        """
        try:
            self._log("Analyzing systemic risks across all politicians")
            
            # Get all politicians
            politicians = await self._get_all_politicians()
            
            systemic_risks = {
                "high_risk_politicians": [],
                "industry_clusters": {},
                "timing_correlations": [],
                "network_risks": [],
                "summary": {}
            }
            
            # Analyze each politician
            high_risk_count = 0
            total_risk_score = 0
            
            for politician in politicians:
                assessment = await self.perform_comprehensive_risk_assessment(
                    politician.id, analysis_period_days
                )
                
                total_risk_score += assessment.risk_score
                
                if assessment.risk_level in ["high", "critical"]:
                    high_risk_count += 1
                    systemic_risks["high_risk_politicians"].append({
                        "politician_id": politician.id,
                        "name": f"{politician.first_name} {politician.last_name}",
                        "risk_score": assessment.risk_score,
                        "risk_level": assessment.risk_level,
                        "primary_indicators": [i.indicator_type for i in assessment.indicators[:3]]
                    })
            
            # Analyze industry clustering
            systemic_risks["industry_clusters"] = await self._analyze_industry_clustering()
            
            # Analyze timing correlations
            systemic_risks["timing_correlations"] = await self._analyze_timing_correlations(analysis_period_days)
            
            # Analyze network risks
            systemic_risks["network_risks"] = await self._analyze_systemic_network_risks()
            
            # Generate summary
            systemic_risks["summary"] = {
                "total_politicians": len(politicians),
                "high_risk_count": high_risk_count,
                "high_risk_percentage": (high_risk_count / len(politicians)) * 100 if politicians else 0,
                "average_risk_score": total_risk_score / len(politicians) if politicians else 0,
                "most_common_risks": self._get_most_common_risks(systemic_risks["high_risk_politicians"])
            }
            
            return systemic_risks
            
        except Exception as e:
            self._log(f"Error detecting systemic risks: {e}")
            return {"error": str(e)}

    def _calculate_risk_score(self, indicators: List[FraudIndicator]) -> float:
        """Calculate overall risk score from indicators"""
        if not indicators:
            return 0.0
        
        # Weight different indicator types
        weights = {
            "INSIDER_TRADING": 0.4,
            "CAMPAIGN_FINANCE": 0.3,
            "DISCLOSURE_INCONSISTENCY": 0.2,
            "NETWORK_RISK": 0.1
        }
        
        weighted_scores = []
        for indicator in indicators:
            base_score = indicator.confidence
            weight = weights.get(indicator.indicator_type, 0.1)
            weighted_scores.append(base_score * weight)
        
        # Use harmonic mean to avoid being dominated by single high scores
        if weighted_scores:
            return statistics.harmonic_mean(weighted_scores)
        return 0.0

    def _determine_risk_level(self, risk_score: float) -> str:
        """Determine risk level from score"""
        if risk_score >= 0.8:
            return "critical"
        elif risk_score >= 0.6:
            return "high"
        elif risk_score >= 0.4:
            return "medium"
        elif risk_score >= 0.2:
            return "low"
        else:
            return "minimal"

    def _generate_recommendations(self, indicators: List[FraudIndicator], risk_level: str) -> List[str]:
        """Generate recommendations based on indicators and risk level"""
        recommendations = []
        
        if risk_level in ["high", "critical"]:
            recommendations.append("Immediate investigation recommended")
            recommendations.append("Enhanced monitoring required")
            recommendations.append("Consider referral to appropriate authorities")
        
        # Specific recommendations based on indicator types
        indicator_types = [i.indicator_type for i in indicators]
        
        if "INSIDER_TRADING" in indicator_types:
            recommendations.append("Review stock trading compliance and blackout periods")
        
        if "CAMPAIGN_FINANCE" in indicator_types:
            recommendations.append("Audit campaign finance reporting and donor verification")
        
        if "DISCLOSURE_INCONSISTENCY" in indicator_types:
            recommendations.append("Require detailed asset verification and explanation")
        
        if "NETWORK_RISK" in indicator_types:
            recommendations.append("Investigate potential conflicts of interest through network analysis")
        
        if not recommendations:
            recommendations.append("Continue standard monitoring procedures")
        
        return recommendations

    # Helper methods for data retrieval (would integrate with existing models)
    async def _get_politician_trades(self, politician_id: int, days_back: int) -> List[Dict[str, Any]]:
        """Get politician's stock trades"""
        # This would integrate with your existing transaction models
        # Placeholder implementation
        return []

    async def _get_politician_donations(self, politician_id: int, days_back: int) -> List[Dict[str, Any]]:
        """Get politician's campaign donations"""
        # This would integrate with your existing donation models
        # Placeholder implementation
        return []

    async def _get_politician_disclosures(self, politician_id: int, years_back: int) -> List[Dict[str, Any]]:
        """Get politician's financial disclosures"""
        # This would integrate with your existing disclosure models
        # Placeholder implementation
        return []

    async def _get_all_politicians(self) -> List[Dict[str, Any]]:
        """Get all politicians in the database"""
        # This would integrate with your existing member models
        # Placeholder implementation
        return []

    # Analysis helper methods
    async def _analyze_trade_for_insider_trading(self, trade: Dict[str, Any], politician_id: int) -> Optional[InsiderTradingAlert]:
        """Analyze a single trade for insider trading indicators"""
        # Placeholder implementation
        return None

    async def _cross_reference_with_external_data(self, alerts: List[InsiderTradingAlert], days_back: int) -> List[InsiderTradingAlert]:
        """Cross-reference alerts with news and legislative data"""
        # Placeholder implementation
        return alerts

    def _detect_unusual_donation_patterns(self, donations: List[Dict[str, Any]]) -> List[FraudIndicator]:
        """Detect unusual patterns in donations"""
        indicators = []
        
        if not donations:
            return indicators
        
        # Analyze donation amounts
        amounts = [d.get("amount", 0) for d in donations if d.get("amount")]
        
        if amounts:
            mean_amount = statistics.mean(amounts)
            std_amount = statistics.stdev(amounts) if len(amounts) > 1 else 0
            
            # Detect unusually large donations
            for donation in donations:
                amount = donation.get("amount", 0)
                if amount > mean_amount + (3 * std_amount):
                    indicators.append(FraudIndicator(
                        indicator_type="UNUSUAL_DONATION_AMOUNT",
                        severity="medium",
                        confidence=0.8,
                        description=f"Donation amount ${amount:,.2f} significantly higher than average",
                        evidence=[donation],
                        timestamp=datetime.now()
                    ))
        
        return indicators

    def _detect_circular_donations(self, donations: List[Dict[str, Any]]) -> List[FraudIndicator]:
        """Detect potential circular donation patterns"""
        indicators = []
        
        # Group by donor
        donor_groups = defaultdict(list)
        for donation in donations:
            donor_id = donation.get("donor_id")
            if donor_id:
                donor_groups[donor_id].append(donation)
        
        # Look for suspicious patterns
        for donor_id, donor_donations in donor_groups.items():
            if len(donor_donations) > 5:  # Multiple donations from same donor
                total_amount = sum(d.get("amount", 0) for d in donor_donations)
                if total_amount > 50000:  # Large total amount
                    indicators.append(FraudIndicator(
                        indicator_type="CIRCULAR_DONATION_PATTERNS",
                        severity="high",
                        confidence=0.7,
                        description=f"Multiple large donations from single donor totaling ${total_amount:,.2f}",
                        evidence=donor_donations,
                        timestamp=datetime.now()
                    ))
        
        return indicators

    def _detect_donor_clustering(self, donations: List[Dict[str, Any]]) -> List[FraudIndicator]:
        """Detect clustering of donors from same industry/location"""
        indicators = []
        
        # Group by industry
        industry_groups = defaultdict(list)
        for donation in donations:
            industry = donation.get("industry", "Unknown")
            industry_groups[industry].append(donation)
        
        # Look for industry clustering
        for industry, industry_donations in industry_groups.items():
            if industry != "Unknown" and len(industry_donations) > 10:
                total_amount = sum(d.get("amount", 0) for d in industry_donations)
                if total_amount > 100000:
                    indicators.append(FraudIndicator(
                        indicator_type="INDUSTRY_CLUSTERING",
                        severity="medium",
                        confidence=0.6,
                        description=f"Significant donations from {industry} industry: ${total_amount:,.2f}",
                        evidence=industry_donations,
                        timestamp=datetime.now()
                    ))
        
        return indicators

    async def _analyze_donation_timing(self, politician_id: int, donations: List[Dict[str, Any]]) -> List[FraudIndicator]:
        """Analyze donation timing relative to political events"""
        indicators = []
        
        # This would correlate donation dates with voting records, legislation, etc.
        # Placeholder implementation
        return indicators

    def _detect_missing_assets(self, disclosures: List[Dict[str, Any]]) -> List[FraudIndicator]:
        """Detect potentially missing asset declarations"""
        indicators = []
        
        # Compare year-over-year disclosures for missing assets
        # Placeholder implementation
        return indicators

    def _detect_valuation_inconsistencies(self, disclosures: List[Dict[str, Any]]) -> List[FraudIndicator]:
        """Detect inconsistent asset valuations"""
        indicators = []
        
        # Look for large valuation changes without explanation
        # Placeholder implementation
        return indicators

    def _detect_unusual_transaction_timing(self, disclosures: List[Dict[str, Any]]) -> List[FraudIndicator]:
        """Detect unusual timing of financial transactions"""
        indicators = []
        
        # Look for transactions close to disclosure deadlines or political events
        # Placeholder implementation
        return indicators

    async def _cross_reference_conflicts(self, politician_id: int, disclosures: List[Dict[str, Any]]) -> List[FraudIndicator]:
        """Cross-reference disclosures with known conflicts"""
        indicators = []
        
        # Check against known industry connections, voting records, etc.
        # Placeholder implementation
        return indicators

    async def _analyze_network_risks(self, politician_id: int) -> List[FraudIndicator]:
        """Analyze network-based risks using knowledge graph"""
        indicators = []
        
        try:
            # Get connected entities
            connected = self.knowledge_graph.get_connected_entities(f"member_{politician_id}")
            
            # Analyze for high-risk connections
            for node in connected.get("nodes", []):
                if node.get("type") == "FinancialInstrument":
                    # Check for connections to high-risk industries
                    pass
            
            # Analyze community structure for risk clusters
            communities = self.knowledge_graph.detect_communities()
            
            # Look for politician in high-risk communities
            for community in communities:
                if f"member_{politician_id}" in community:
                    # Analyze community composition
                    pass
            
        except Exception as e:
            logger.error(f"Error analyzing network risks: {e}")
        
        return indicators

    async def _analyze_industry_clustering(self) -> Dict[str, Any]:
        """Analyze industry clustering across politicians"""
        # Placeholder implementation
        return {}

    async def _analyze_timing_correlations(self, days_back: int) -> List[Dict[str, Any]]:
        """Analyze timing correlations between trades, donations, and votes"""
        # Placeholder implementation
        return []

    async def _analyze_systemic_network_risks(self) -> List[Dict[str, Any]]:
        """Analyze systemic risks in the political network"""
        # Placeholder implementation
        return []

    def _get_most_common_risks(self, high_risk_politicians: List[Dict[str, Any]]) -> List[str]:
        """Get most common risk types among high-risk politicians"""
        risk_types = []
        for politician in high_risk_politicians:
            risk_types.extend(politician.get("primary_indicators", []))
        
        return [item for item, count in Counter(risk_types).most_common(5)]