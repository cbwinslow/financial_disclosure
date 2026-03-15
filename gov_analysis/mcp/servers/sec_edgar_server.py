"""
SEC EDGAR MCP Server

Analyzes SEC filings and insider trading reports from the EDGAR database.
Provides tools for extracting financial statements, tracking insider transactions,
and performing NLP analysis of SEC filings.
"""

import httpx
import asyncio
import xml.etree.ElementTree as ET
from typing import Optional, Dict, List, Any, Callable
from datetime import datetime, date, timedelta
from dataclasses import dataclass
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import re
import json

logger = logging.getLogger(__name__)


@dataclass
class CompanyInfo:
    cik: str
    name: str
    ticker: Optional[str]
    industry: str
    sector: str
    description: str
    website: Optional[str]


@dataclass
class FilingInfo:
    cik: str
    company_name: str
    form_type: str
    filing_date: date
    accession_number: str
    file_number: str
    film_number: str
    url: str
    primary_document: str
    items: List[str]


@dataclass
class InsiderTransaction:
    cik: str
    company_name: str
    insider_name: str
    insider_relationship: str
    transaction_date: date
    transaction_type: str
    securities_transacted: float
    price: float
    total_value: float
    shares_owned: float
    filing_date: date
    form_type: str
    url: str


@dataclass
class FinancialStatement:
    cik: str
    company_name: str
    filing_date: date
    form_type: str
    period_ended: date
    currency: str
    statements: Dict[str, Dict[str, float]]  # statement_type -> {item: value}


class APIError(Exception):
    """Base exception for SEC EDGAR API errors"""
    pass


class RateLimitError(APIError):
    """Rate limit exceeded"""
    pass


class NetworkError(APIError):
    """Network connectivity issue"""
    pass


class SECEDGARServer:
    """MCP Server for SEC EDGAR data analysis"""
    
    BASE_URL = "https://data.sec.gov"
    SUBMISSIONS_URL = "https://www.sec.gov/Archives/edgar/data"
    
    def __init__(self, progress_callback: Optional[Callable[[str], None]] = None):
        self.session: Optional[httpx.AsyncClient] = None
        self.progress_callback = progress_callback

    def _log(self, message: str):
        if self.progress_callback:
            self.progress_callback(message)
        logger.info(message)

    async def __aenter__(self):
        self.session = httpx.AsyncClient(
            base_url=self.BASE_URL, 
            timeout=60.0,  # Longer timeout for large filings
            headers={
                "User-Agent": "GovAnalysis/1.0",
                "Accept": "application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
            }
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((NetworkError, RateLimitError)),
        reraise=True,
    )
    async def _request_with_retry(self, method: str, url: str, **kwargs) -> httpx.Response:
        try:
            if not self.session:
                raise APIError("Session not initialized")

            response = await self.session.request(method, url, **kwargs)

            if response.status_code == 429:
                raise RateLimitError("Rate limit exceeded")

            response.raise_for_status()
            return response

        except httpx.TimeoutException as e:
            self._log(f"Timeout error: {e}")
            raise NetworkError(f"Request timeout: {e}")
        except httpx.ConnectError as e:
            self._log(f"Connection error: {e}")
            raise NetworkError(f"Connection failed: {e}")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                raise RateLimitError("Rate limit exceeded")
            raise APIError(f"HTTP error: {e}")

    async def get_company_info(self, ticker_or_cik: str) -> Optional[CompanyInfo]:
        """
        Get company information by ticker symbol or CIK
        
        Args:
            ticker_or_cik: Ticker symbol (e.g., "AAPL") or CIK (e.g., "0000320193")
        """
        try:
            # First try to get CIK from ticker
            if not ticker_or_cik.isdigit():
                cik = await self._get_cik_from_ticker(ticker_or_cik)
                if not cik:
                    return None
            else:
                cik = ticker_or_cik

            # Get company facts
            response = await self._request_with_retry("GET", f"/api/xbrl/companyfacts/CIK{cik}.json")
            data = response.json()
            
            company_data = data.get("entityName", "")
            facts = data.get("facts", {})
            
            # Extract industry info from facts
            industry = "Unknown"
            sector = "Unknown"
            description = ""
            
            if "dei" in facts:
                dei = facts["dei"]
                if "SicDescription" in dei:
                    industry = dei["SicDescription"].get("label", "Unknown")
                if "Sic" in dei:
                    sic_code = dei["Sic"].get("value", "")
                    sector = self._get_sector_from_sic(sic_code)
            
            # Get company description from business description
            if "us-gaap" in facts:
                gaap = facts["us-gaap"]
                if "BusinessDescription" in gaap:
                    description = gaap["BusinessDescription"].get("label", "")
            
            return CompanyInfo(
                cik=cik,
                name=company_data,
                ticker=ticker_or_cik if ticker_or_cik.isdigit() else None,
                industry=industry,
                sector=sector,
                description=description,
                website=None  # Would need additional API call
            )
            
        except Exception as e:
            self._log(f"Error getting company info: {e}")
            return None

    async def get_company_filings(
        self,
        ticker_or_cik: str,
        form_type: Optional[str] = None,
        limit: int = 100
    ) -> List[FilingInfo]:
        """
        Get company filings
        
        Args:
            ticker_or_cik: Ticker symbol or CIK
            form_type: Specific form type (e.g., "10-K", "10-Q", "4")
            limit: Number of filings to return
        """
        try:
            # Get CIK
            if not ticker_or_cik.isdigit():
                cik = await self._get_cik_from_ticker(ticker_or_cik)
                if not cik:
                    return []
            else:
                cik = ticker_or_cik

            # Get company submissions
            response = await self._request_with_retry("GET", f"/submissions/CIK{cik}.json")
            data = response.json()
            
            filings = []
            for filing in data.get("filings", {}).get("recent", []):
                if len(filings) >= limit:
                    break
                
                if form_type and filing.get("form") != form_type:
                    continue
                
                filings.append(FilingInfo(
                    cik=cik,
                    company_name=data.get("name", ""),
                    form_type=filing.get("form", ""),
                    filing_date=self._parse_date(filing.get("filingDate")),
                    accession_number=filing.get("accessionNumber", ""),
                    file_number=filing.get("fileNumber", ""),
                    film_number=filing.get("filmNumber", ""),
                    url=f"{self.SUBMISSIONS_URL}/{cik}/{filing.get('accessionNumber', '').replace('-', '')}/{filing.get('primaryDocument', '')}",
                    primary_document=filing.get("primaryDocument", ""),
                    items=filing.get("items", "").split(",") if filing.get("items") else []
                ))
            
            return filings
            
        except Exception as e:
            self._log(f"Error getting company filings: {e}")
            return []

    async def get_insider_transactions(
        self,
        ticker_or_cik: str,
        days_back: int = 365
    ) -> List[InsiderTransaction]:
        """
        Get insider transactions for a company
        
        Args:
            ticker_or_cik: Ticker symbol or CIK
            days_back: Number of days to look back
        """
        try:
            # Get CIK
            if not ticker_or_cik.isdigit():
                cik = await self._get_cik_from_ticker(ticker_or_cik)
                if not cik:
                    return []
            else:
                cik = ticker_or_cik

            # Get company submissions and filter for Form 4
            filings = await self.get_company_filings(cik, form_type="4", limit=1000)
            
            transactions = []
            cutoff_date = date.today() - timedelta(days=days_back)
            
            for filing in filings:
                if filing.filing_date < cutoff_date:
                    continue
                
                try:
                    # Parse the Form 4 XML
                    transaction_data = await self._parse_form_4(filing.url)
                    transactions.extend(transaction_data)
                except Exception as e:
                    self._log(f"Error parsing Form 4 {filing.accession_number}: {e}")
                    continue
            
            return transactions
            
        except Exception as e:
            self._log(f"Error getting insider transactions: {e}")
            return []

    async def get_financial_statements(
        self,
        ticker_or_cik: str,
        form_type: str = "10-K",
        years: int = 3
    ) -> List[FinancialStatement]:
        """
        Get financial statements from company filings
        
        Args:
            ticker_or_cik: Ticker symbol or CIK
            form_type: Form type (10-K or 10-Q)
            years: Number of years to retrieve
        """
        try:
            # Get CIK
            if not ticker_or_cik.isdigit():
                cik = await self._get_cik_from_ticker(ticker_or_cik)
                if not cik:
                    return []
            else:
                cik = ticker_or_cik

            # Get recent filings
            filings = await self.get_company_filings(cik, form_type=form_type, limit=years * 4)
            
            statements = []
            for filing in filings:
                try:
                    # Parse financial statements from XBRL
                    statement_data = await self._parse_financial_statements(filing)
                    if statement_data:
                        statements.append(statement_data)
                except Exception as e:
                    self._log(f"Error parsing financial statements from {filing.accession_number}: {e}")
                    continue
            
            return statements
            
        except Exception as e:
            self._log(f"Error getting financial statements: {e}")
            return []

    async def analyze_filing_sentiment(
        self,
        filing_url: str
    ) -> Dict[str, float]:
        """
        Analyze sentiment of a filing document
        
        Args:
            filing_url: URL to the filing document
        """
        try:
            # Download the filing
            response = await self._request_with_retry("GET", filing_url.replace(self.BASE_URL, ""))
            content = response.text
            
            # Basic sentiment analysis
            sentiment = self._analyze_text_sentiment(content)
            
            return sentiment
            
        except Exception as e:
            self._log(f"Error analyzing filing sentiment: {e}")
            return {"sentiment": 0.0, "positive": 0.0, "negative": 0.0, "neutral": 1.0}

    async def get_company_overview(self, ticker_or_cik: str) -> Dict[str, Any]:
        """
        Get comprehensive company overview
        
        Args:
            ticker_or_cik: Ticker symbol or CIK
        """
        try:
            company_info = await self.get_company_info(ticker_or_cik)
            if not company_info:
                return {}
            
            # Get recent filings
            recent_filings = await self.get_company_filings(ticker_or_cik, limit=10)
            
            # Get insider transactions (last 90 days)
            insider_transactions = await self.get_insider_transactions(ticker_or_cik, days_back=90)
            
            # Get recent financial statements
            financials = await self.get_financial_statements(ticker_or_cik, years=1)
            
            return {
                "company_info": company_info,
                "recent_filings": recent_filings,
                "insider_transactions": insider_transactions,
                "financial_statements": financials,
                "summary": {
                    "total_recent_filings": len(recent_filings),
                    "total_insider_transactions": len(insider_transactions),
                    "total_financial_statements": len(financials)
                }
            }
            
        except Exception as e:
            self._log(f"Error getting company overview: {e}")
            return {}

    async def _get_cik_from_ticker(self, ticker: str) -> Optional[str]:
        """Get CIK from ticker symbol"""
        try:
            response = await self._request_with_retry("GET", "/submissions/CIK.json")
            data = response.json()
            
            for entry in data.get("data", []):
                if entry.get("ticker", "").upper() == ticker.upper():
                    return entry.get("cik_str", "")
            
            return None
        except Exception as e:
            self._log(f"Error getting CIK from ticker: {e}")
            return None

    async def _parse_form_4(self, url: str) -> List[InsiderTransaction]:
        """Parse Form 4 XML for insider transactions"""
        try:
            response = await self._request_with_retry("GET", url.replace(self.BASE_URL, ""))
            content = response.text
            
            # Parse XML
            root = ET.fromstring(content)
            
            transactions = []
            
            # Extract transaction information
            for transaction in root.findall(".//nonDerivativeTransaction"):
                try:
                    transaction_date = self._parse_date_from_xml(transaction, ".//transactionDate/value")
                    transaction_type = self._get_text_from_xml(transaction, ".//transactionCoding/transactionCode")
                    securities = float(self._get_text_from_xml(transaction, ".//transactionAmounts/transactionShares/value") or 0)
                    price = float(self._get_text_from_xml(transaction, ".//transactionAmounts/transactionPricePerShare/value") or 0)
                    
                    if transaction_date and securities > 0:
                        transactions.append(InsiderTransaction(
                            cik="",
                            company_name="",
                            insider_name="",
                            insider_relationship="",
                            transaction_date=transaction_date,
                            transaction_type=transaction_type,
                            securities_transacted=securities,
                            price=price,
                            total_value=securities * price,
                            shares_owned=0.0,
                            filing_date=date.today(),
                            form_type="4",
                            url=url
                        ))
                except Exception:
                    continue
            
            return transactions
            
        except Exception as e:
            self._log(f"Error parsing Form 4: {e}")
            return []

    async def _parse_financial_statements(self, filing: FilingInfo) -> Optional[FinancialStatement]:
        """Parse financial statements from XBRL filing"""
        try:
            # This is a simplified parser - real implementation would be more complex
            # For now, return a placeholder
            return FinancialStatement(
                cik=filing.cik,
                company_name=filing.company_name,
                filing_date=filing.filing_date,
                form_type=filing.form_type,
                period_ended=filing.filing_date,
                currency="USD",
                statements={}
            )
        except Exception as e:
            self._log(f"Error parsing financial statements: {e}")
            return None

    def _analyze_text_sentiment(self, text: str) -> Dict[str, float]:
        """Basic sentiment analysis using keyword matching"""
        text = text.lower()
        
        positive_words = [
            "growth", "increase", "improve", "success", "profit", "strong", "positive", 
            "expand", "benefit", "opportunity", "win", "gain", "recover", "stabilize"
        ]
        
        negative_words = [
            "decline", "decrease", "loss", "problem", "risk", "challenge", "difficult", 
            "reduce", "cut", "layoff", "bankrupt", "fail", "drop", "worsen", "concern"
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

    def _get_sector_from_sic(self, sic_code: str) -> str:
        """Map SIC code to sector"""
        if not sic_code:
            return "Unknown"
        
        # Simplified mapping - real implementation would be more comprehensive
        sic_prefix = sic_code[:2]
        
        sector_mapping = {
            "01": "Agriculture", "10": "Mining", "15": "Construction", "20": "Manufacturing",
            "35": "Manufacturing", "40": "Transportation", "45": "Transportation", 
            "50": "Wholesale", "55": "Retail", "60": "Finance", "70": "Services",
            "75": "Services", "80": "Healthcare", "82": "Education", "86": "Services"
        }
        
        return sector_mapping.get(sic_prefix, "Other")

    def _parse_date_from_xml(self, element, xpath: str) -> Optional[date]:
        """Parse date from XML element"""
        try:
            date_str = self._get_text_from_xml(element, xpath)
            if date_str:
                return datetime.strptime(date_str, "%Y-%m-%d").date()
            return None
        except:
            return None

    def _get_text_from_xml(self, element, xpath: str) -> Optional[str]:
        """Get text from XML element using XPath"""
        try:
            result = element.find(xpath)
            return result.text if result is not None else None
        except:
            return None

    def _parse_date(self, date_str: Optional[str]) -> Optional[date]:
        """Parse date string to date object"""
        if not date_str:
            return None
        try:
            return datetime.fromisoformat(date_str.replace("Z", "+00:00")).date()
        except (ValueError, AttributeError):
            return None

    async def get_market_cap_changes(
        self,
        ticker_or_cik: str,
        days_back: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Get market cap changes based on insider transactions
        
        Args:
            ticker_or_cik: Ticker symbol or CIK
            days_back: Number of days to analyze
        """
        try:
            insider_transactions = await self.get_insider_transactions(ticker_or_cik, days_back)
            
            # Group transactions by date
            daily_changes = {}
            for transaction in insider_transactions:
                date_key = transaction.transaction_date.isoformat()
                if date_key not in daily_changes:
                    daily_changes[date_key] = {
                        "date": date_key,
                        "total_value": 0.0,
                        "transaction_count": 0,
                        "buy_value": 0.0,
                        "sell_value": 0.0
                    }
                
                daily_changes[date_key]["total_value"] += transaction.total_value
                daily_changes[date_key]["transaction_count"] += 1
                
                if transaction.transaction_type.lower() in ["p", "purchase"]:
                    daily_changes[date_key]["buy_value"] += transaction.total_value
                else:
                    daily_changes[date_key]["sell_value"] += transaction.total_value
            
            return list(daily_changes.values())
            
        except Exception as e:
            self._log(f"Error getting market cap changes: {e}")
            return []

    async def detect_insider_patterns(
        self,
        ticker_or_cik: str,
        days_back: int = 90
    ) -> Dict[str, Any]:
        """
        Detect patterns in insider trading that might indicate non-public information
        
        Args:
            ticker_or_cik: Ticker symbol or CIK
            days_back: Number of days to analyze
        """
        try:
            insider_transactions = await self.get_insider_transactions(ticker_or_cik, days_back)
            
            if not insider_transactions:
                return {"patterns": [], "risk_score": 0.0}
            
            # Analyze patterns
            patterns = []
            
            # 1. Unusual volume
            total_value = sum(t.total_value for t in insider_transactions)
            avg_daily_value = total_value / days_back if days_back > 0 else 0
            
            if avg_daily_value > 1000000:  # More than $1M average daily
                patterns.append({
                    "type": "high_volume_trading",
                    "description": f"High insider trading volume: ${avg_daily_value:,.2f} average daily",
                    "severity": "medium"
                })
            
            # 2. Concentration of transactions
            transaction_dates = [t.transaction_date for t in insider_transactions]
            unique_dates = len(set(transaction_dates))
            concentration_ratio = unique_dates / len(insider_transactions) if insider_transactions else 0
            
            if concentration_ratio < 0.3:  # High concentration
                patterns.append({
                    "type": "transaction_concentration",
                    "description": f"High concentration of transactions on few dates",
                    "severity": "medium"
                })
            
            # 3. Timing analysis (would need market data integration)
            # This is a placeholder for more sophisticated analysis
            
            # Calculate risk score
            risk_score = min(len(patterns) * 0.3, 1.0)
            
            return {
                "patterns": patterns,
                "risk_score": risk_score,
                "total_transactions": len(insider_transactions),
                "total_value": total_value
            }
            
        except Exception as e:
            self._log(f"Error detecting insider patterns: {e}")
            return {"patterns": [], "risk_score": 0.0}