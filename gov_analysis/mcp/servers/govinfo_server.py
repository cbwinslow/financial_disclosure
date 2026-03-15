"""
GovInfo MCP Server

Extracts data from govinfo.gov including bills, regulations, and congressional records.
Provides tools for searching government publications and extracting structured information.
"""

import httpx
import asyncio
from typing import Optional, Dict, List, Any, Callable
from datetime import datetime, date
from dataclasses import dataclass
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from gov_analysis.config import settings

logger = logging.getLogger(__name__)


@dataclass
class BillInfo:
    bill_number: str
    title: str
    sponsor: str
    sponsor_party: str
    sponsor_state: str
    introduced_date: date
    status: str
    committees: List[str]
    related_bills: List[str]
    summary: str
    url: str


@dataclass
class RegulationInfo:
    title: str
    docket_number: str
    agency: str
    publication_date: date
    effective_date: Optional[date]
    summary: str
    url: str


@dataclass
class CongressionalRecord:
    title: str
    chamber: str
    date: date
    speaker: str
    content: str
    url: str


class APIError(Exception):
    """Base exception for GovInfo API errors"""
    pass


class RateLimitError(APIError):
    """Rate limit exceeded"""
    pass


class NetworkError(APIError):
    """Network connectivity issue"""
    pass


class GovInfoServer:
    """MCP Server for GovInfo.gov data extraction"""
    
    BASE_URL = "https://www.govinfo.gov/services"
    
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
            timeout=30.0, 
            headers={
                "User-Agent": "GovAnalysis/1.0",
                "Accept": "application/json"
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
            elif response.status_code == 423:
                raise RateLimitError("Daily limit exceeded")

            response.raise_for_status()
            return response

        except httpx.TimeoutException as e:
            self._log(f"Timeout error: {e}")
            raise NetworkError(f"Request timeout: {e}")
        except httpx.ConnectError as e:
            self._log(f"Connection error: {e}")
            raise NetworkError(f"Connection failed: {e}")
        except httpx.HTTPStatusError as e:
            if e.response.status_code in (429, 423):
                raise RateLimitError("Rate limit exceeded")
            raise APIError(f"HTTP error: {e}")

    async def search_govinfo(
        self,
        query: str,
        collection: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        page: int = 1,
        page_size: int = 25
    ) -> Dict[str, Any]:
        """
        Search government publications
        
        Args:
            query: Search query
            collection: Collection to search (BILLS, CREC, FR, etc.)
            start_date: Start date for search
            end_date: End date for search
            page: Page number
            page_size: Results per page
        """
        params = {
            "q": query,
            "page": page,
            "pageSize": page_size
        }
        
        if collection:
            params["collection"] = collection
        if start_date:
            params["startDate"] = start_date.isoformat()
        if end_date:
            params["endDate"] = end_date.isoformat()

        self._log(f"Searching GovInfo with query: {query}")

        try:
            response = await self._request_with_retry("GET", "/search", params=params)
            return response.json()
        except Exception as e:
            self._log(f"Error searching GovInfo: {e}")
            return {"results": [], "total": 0}

    async def get_bill_details(self, bill_number: str, congress: Optional[int] = None) -> Optional[BillInfo]:
        """
        Get detailed information about a specific bill
        
        Args:
            bill_number: Bill number (e.g., "H.R.1", "S.123")
            congress: Congress number (e.g., 118)
        """
        # Determine congress if not provided
        if not congress:
            congress = self._get_current_congress()
        
        # Construct bill ID
        bill_id = f"{congress}{bill_number.replace('.', '')}"
        
        try:
            # Search for the bill
            search_results = await self.search_govinfo(
                query=bill_number,
                collection="BILLS",
                page_size=1
            )
            
            if not search_results.get("results"):
                return None
            
            # Get detailed information
            bill_data = search_results["results"][0]
            
            # Extract committees and related bills
            committees = self._extract_committees(bill_data)
            related_bills = self._extract_related_bills(bill_data)
            
            return BillInfo(
                bill_number=bill_number,
                title=bill_data.get("title", ""),
                sponsor=bill_data.get("sponsor", ""),
                sponsor_party=bill_data.get("sponsorParty", ""),
                sponsor_state=bill_data.get("sponsorState", ""),
                introduced_date=self._parse_date(bill_data.get("introducedDate")),
                status=bill_data.get("status", ""),
                committees=committees,
                related_bills=related_bills,
                summary=bill_data.get("summary", ""),
                url=bill_data.get("url", "")
            )
            
        except Exception as e:
            self._log(f"Error getting bill details: {e}")
            return None

    async def get_regulation_details(self, docket_number: str) -> Optional[RegulationInfo]:
        """
        Get detailed information about a regulation
        
        Args:
            docket_number: Regulation docket number
        """
        try:
            search_results = await self.search_govinfo(
                query=docket_number,
                collection="FR",
                page_size=1
            )
            
            if not search_results.get("results"):
                return None
            
            reg_data = search_results["results"][0]
            
            return RegulationInfo(
                title=reg_data.get("title", ""),
                docket_number=docket_number,
                agency=reg_data.get("agency", ""),
                publication_date=self._parse_date(reg_data.get("publicationDate")),
                effective_date=self._parse_date(reg_data.get("effectiveDate")),
                summary=reg_data.get("summary", ""),
                url=reg_data.get("url", "")
            )
            
        except Exception as e:
            self._log(f"Error getting regulation details: {e}")
            return None

    async def get_congressional_record(
        self,
        date: date,
        chamber: Optional[str] = None,
        speaker: Optional[str] = None
    ) -> List[CongressionalRecord]:
        """
        Get congressional record entries for a specific date
        
        Args:
            date: Date to search
            chamber: Chamber (House, Senate)
            speaker: Speaker name
        """
        query = f"date:{date.isoformat()}"
        if chamber:
            query += f" chamber:{chamber}"
        if speaker:
            query += f" speaker:{speaker}"
        
        try:
            search_results = await self.search_govinfo(
                query=query,
                collection="CREC",
                page_size=50
            )
            
            records = []
            for item in search_results.get("results", []):
                records.append(CongressionalRecord(
                    title=item.get("title", ""),
                    chamber=item.get("chamber", ""),
                    date=date,
                    speaker=item.get("speaker", ""),
                    content=item.get("content", ""),
                    url=item.get("url", "")
                ))
            
            return records
            
        except Exception as e:
            self._log(f"Error getting congressional record: {e}")
            return []

    async def get_committee_hearings(
        self,
        committee: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        """
        Get committee hearings for a specific committee
        
        Args:
            committee: Committee name
            start_date: Start date
            end_date: End date
        """
        query = f"committee:{committee}"
        if start_date and end_date:
            query += f" date:[{start_date.isoformat()} TO {end_date.isoformat()}]"
        
        try:
            search_results = await self.search_govinfo(
                query=query,
                collection="CRPT",
                page_size=100
            )
            
            return search_results.get("results", [])
            
        except Exception as e:
            self._log(f"Error getting committee hearings: {e}")
            return []

    async def get_presidential_documents(
        self,
        document_type: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        """
        Get presidential documents (executive orders, proclamations)
        
        Args:
            document_type: Type of document (EO, PR)
            start_date: Start date
            end_date: End date
        """
        query = f"type:{document_type}"
        if start_date and end_date:
            query += f" date:[{start_date.isoformat()} TO {end_date.isoformat()}]"
        
        try:
            search_results = await self.search_govinfo(
                query=query,
                collection="CPD",
                page_size=100
            )
            
            return search_results.get("results", [])
            
        except Exception as e:
            self._log(f"Error getting presidential documents: {e}")
            return []

    def _get_current_congress(self) -> int:
        """Calculate current congress number based on year"""
        current_year = datetime.now().year
        # Congress numbers are based on 2-year cycles starting in odd years
        return ((current_year - 1789) // 2) + 1

    def _extract_committees(self, bill_data: Dict[str, Any]) -> List[str]:
        """Extract committee information from bill data"""
        committees = []
        # This would need to be adapted based on actual API response structure
        if "committees" in bill_data:
            for committee in bill_data["committees"]:
                committees.append(committee.get("name", ""))
        return committees

    def _extract_related_bills(self, bill_data: Dict[str, Any]) -> List[str]:
        """Extract related bills from bill data"""
        related = []
        if "relatedBills" in bill_data:
            for bill in bill_data["relatedBills"]:
                related.append(bill.get("billNumber", ""))
        return related

    def _parse_date(self, date_str: Optional[str]) -> Optional[date]:
        """Parse date string to date object"""
        if not date_str:
            return None
        try:
            return datetime.fromisoformat(date_str.replace("Z", "+00:00")).date()
        except (ValueError, AttributeError):
            return None

    async def analyze_bill_sponsorship(
        self,
        member_name: str,
        congress: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Analyze bill sponsorship patterns for a member
        
        Args:
            member_name: Member name
            congress: Congress number
        """
        if not congress:
            congress = self._get_current_congress()
        
        query = f"sponsor:{member_name}"
        
        try:
            search_results = await self.search_govinfo(
                query=query,
                collection="BILLS",
                page_size=1000  # Get all results
            )
            
            bills = search_results.get("results", [])
            
            # Analyze sponsorship patterns
            sponsorship_analysis = {
                "total_bills": len(bills),
                "by_status": {},
                "by_committee": {},
                "by_subject": {},
                "timeline": []
            }
            
            for bill in bills:
                # Count by status
                status = bill.get("status", "Unknown")
                sponsorship_analysis["by_status"][status] = sponsorship_analysis["by_status"].get(status, 0) + 1
                
                # Count by committee
                committees = self._extract_committees(bill)
                for committee in committees:
                    if committee:
                        sponsorship_analysis["by_committee"][committee] = sponsorship_analysis["by_committee"].get(committee, 0) + 1
                
                # Timeline
                intro_date = self._parse_date(bill.get("introducedDate"))
                if intro_date:
                    sponsorship_analysis["timeline"].append({
                        "bill": bill.get("billNumber", ""),
                        "date": intro_date.isoformat(),
                        "title": bill.get("title", "")
                    })
            
            # Sort timeline
            sponsorship_analysis["timeline"].sort(key=lambda x: x["date"])
            
            return sponsorship_analysis
            
        except Exception as e:
            self._log(f"Error analyzing bill sponsorship: {e}")
            return {}

    async def get_legislative_calendar(
        self,
        start_date: date,
        end_date: date
    ) -> List[Dict[str, Any]]:
        """
        Get legislative calendar events
        
        Args:
            start_date: Start date
            end_date: End date
        """
        query = f"date:[{start_date.isoformat()} TO {end_date.isoformat()}]"
        
        try:
            search_results = await self.search_govinfo(
                query=query,
                collection="BILLS",
                page_size=500
            )
            
            events = []
            for item in search_results.get("results", []):
                intro_date = self._parse_date(item.get("introducedDate"))
                if intro_date and start_date <= intro_date <= end_date:
                    events.append({
                        "date": intro_date.isoformat(),
                        "type": "Bill Introduced",
                        "title": item.get("title", ""),
                        "sponsor": item.get("sponsor", ""),
                        "bill_number": item.get("billNumber", ""),
                        "url": item.get("url", "")
                    })
            
            # Sort by date
            events.sort(key=lambda x: x["date"])
            
            return events
            
        except Exception as e:
            self._log(f"Error getting legislative calendar: {e}")
            return []