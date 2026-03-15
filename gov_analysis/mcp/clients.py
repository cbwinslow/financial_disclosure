import httpx
import asyncio
from typing import Optional, Dict, Any, List, Callable
from datetime import datetime, date
from dataclasses import dataclass
import os
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

logger = logging.getLogger(__name__)


@dataclass
class PoliticianTrade:
    politician: str
    party: str
    chamber: str
    state: str
    ticker: str
    security_name: str
    transaction_type: str
    amount_lower: Optional[float]
    amount_upper: Optional[float]
    transaction_date: date
    filed_date: date
    owner: str
    url: str


class APIError(Exception):
    """Base exception for API errors"""

    pass


class RateLimitError(APIError):
    """Rate limit exceeded"""

    pass


class NetworkError(APIError):
    """Network connectivity issue"""

    pass


class CapitolTradesClient:
    BASE_URL = "https://www.capitoltrades.com"

    def __init__(self, progress_callback: Optional[Callable[[str], None]] = None):
        self.session: Optional[httpx.AsyncClient] = None
        self.progress_callback = progress_callback

    def _log(self, message: str):
        if self.progress_callback:
            self.progress_callback(message)
        logger.info(message)

    async def __aenter__(self):
        self.session = httpx.AsyncClient(
            base_url=self.BASE_URL, timeout=30.0, headers={"User-Agent": "GovAnalysis/1.0"}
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

    async def get_trades(
        self,
        politician: Optional[str] = None,
        ticker: Optional[str] = None,
        party: Optional[str] = None,
        chamber: Optional[str] = None,
        transaction_type: Optional[str] = None,
        state: Optional[str] = None,
        days_back: int = 90,
        limit: int = 100,
    ) -> List[PoliticianTrade]:
        params = {
            "pageSize": limit,
            "daysBack": days_back,
        }

        if politician:
            params["politician"] = politician
        if ticker:
            params["ticker"] = ticker
        if party:
            params["party"] = party
        if chamber:
            params["chamber"] = chamber
        if transaction_type:
            params["type"] = transaction_type
        if state:
            params["state"] = state

        self._log(f"Fetching trades with params: {params}")

        try:
            response = await self._request_with_retry("GET", "/api/trades", params=params)
            data = response.json()

            trades = []
            results = data.get("results", [])
            self._log(f"Received {len(results)} trades")

            for item in results:
                try:
                    trade = self._parse_trade(item)
                    trades.append(trade)
                except Exception as e:
                    self._log(f"Error parsing trade: {e}")
                    continue

            return trades

        except (RateLimitError, NetworkError, APIError) as e:
            self._log(f"Error fetching trades: {e}")
            return []
        except Exception as e:
            self._log(f"Unexpected error: {e}")
            return []

    def _parse_trade(self, item: dict) -> PoliticianTrade:
        politician_data = item.get("politician", {})

        return PoliticianTrade(
            politician=politician_data.get("name", ""),
            party=politician_data.get("party", ""),
            chamber=politician_data.get("chamber", ""),
            state=politician_data.get("state", ""),
            ticker=item.get("ticker", ""),
            security_name=item.get("securityName", ""),
            transaction_type=item.get("transactionType", ""),
            amount_lower=self._parse_amount(item.get("amountLower")),
            amount_upper=self._parse_amount(item.get("amountUpper")),
            transaction_date=self._parse_date(item.get("transactionDate")),
            filed_date=self._parse_date(item.get("filedDate")),
            owner=item.get("owner", ""),
            url=item.get("url", ""),
        )

    async def get_politician_trades(self, name: str, limit: int = 50) -> List[PoliticianTrade]:
        return await self.get_trades(politician=name, limit=limit)

    async def get_ticker_trades(self, ticker: str, limit: int = 50) -> List[PoliticianTrade]:
        return await self.get_trades(ticker=ticker, limit=limit)

    async def get_recent_trades(
        self, days_back: int = 30, limit: int = 100
    ) -> List[PoliticianTrade]:
        return await self.get_trades(days_back=days_back, limit=limit)

    async def get_top_traded_assets(
        self, days_back: int = 90, limit: int = 20, asset_type: str = "stocks"
    ) -> List[Dict[str, Any]]:
        params = {"daysBack": days_back, "pageSize": limit, "assetType": asset_type}

        try:
            response = await self._request_with_retry("GET", "/api/top-traded", params=params)
            data = response.json()
            return data.get("results", [])
        except Exception as e:
            self._log(f"Error fetching top traded: {e}")
            return []

    def _parse_amount(self, amount_str: Optional[str]) -> Optional[float]:
        if not amount_str:
            return None
        try:
            return float(amount_str.replace("$", "").replace(",", ""))
        except (ValueError, AttributeError):
            return None

    def _parse_date(self, date_str: Optional[str]) -> date:
        if not date_str:
            return date.today()
        try:
            return datetime.fromisoformat(date_str.replace("Z", "+00:00")).date()
        except (ValueError, AttributeError):
            return date.today()


class FECClient:
    BASE_URL = "https://api.open.fec.gov/v1"

    def __init__(
        self,
        api_key: Optional[str] = None,
        progress_callback: Optional[Callable[[str], None]] = None,
    ):
        self.api_key = api_key or os.getenv("FEC_API_KEY", "")
        self.session: Optional[httpx.AsyncClient] = None
        self.progress_callback = progress_callback

        if not self.api_key:
            logger.warning("FEC_API_KEY not set - many endpoints will fail")

    def _log(self, message: str):
        if self.progress_callback:
            self.progress_callback(message)
        logger.info(message)

    async def __aenter__(self):
        self.session = httpx.AsyncClient(
            base_url=self.BASE_URL, timeout=30.0, headers={"User-Agent": "GovAnalysis/1.0"}
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.aclose()

    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if not self.session:
            raise APIError("Session not initialized")

        params["api_key"] = self.api_key

        try:
            response = await self.session.get(endpoint, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 403:
                self._log("FEC API rate limit exceeded or invalid API key")
            raise APIError(f"HTTP error: {e}")
        except httpx.TimeoutException:
            raise NetworkError("Request timeout")
        except httpx.ConnectError:
            raise NetworkError("Connection failed")

    async def search_candidates(
        self,
        name: Optional[str] = None,
        state: Optional[str] = None,
        party: Optional[str] = None,
        office: Optional[str] = None,
        year: Optional[int] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        params = {"per_page": limit, "page": 1}

        if name:
            params["name"] = name
        if state:
            params["state"] = state
        if party:
            params["party"] = party
        if office:
            params["office"] = office
        if year:
            params["election_year"] = year

        self._log(f"Searching candidates with params: {params}")

        try:
            data = await self._make_request("/candidates/", params)
            return data.get("results", [])
        except Exception as e:
            self._log(f"Error searching candidates: {e}")
            return []

    async def get_candidate_details(self, candidate_id: str) -> Optional[Dict[str, Any]]:
        try:
            data = await self._make_request(f"/candidates/{candidate_id}/", {})
            return data
        except Exception as e:
            self._log(f"Error fetching candidate details: {e}")
            return None

    async def get_committee_finances(self, committee_id: str) -> Optional[Dict[str, Any]]:
        try:
            data = await self._make_request(f"/committee/{committee_id}/totals/", {})
            results = data.get("results", [])
            return results[0] if results else None
        except Exception as e:
            self._log(f"Error fetching committee finances: {e}")
            return None

    async def get_contributions(
        self,
        committee_id: Optional[str] = None,
        candidate_id: Optional[str] = None,
        contributor_state: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        params = {"per_page": limit, "page": 1}

        if committee_id:
            params["committee_id"] = committee_id
        if candidate_id:
            params["candidate_id"] = candidate_id
        if contributor_state:
            params["contributor_state"] = contributor_state

        self._log(f"Fetching contributions...")

        try:
            data = await self._make_request("/schedules/schedule_a/", params)
            results = data.get("results", [])
            self._log(f"Received {len(results)} contributions")
            return results
        except Exception as e:
            self._log(f"Error fetching contributions: {e}")
            return []

    async def get_disbursements(self, committee_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        params = {"committee_id": committee_id, "per_page": limit, "page": 1}

        try:
            data = await self._make_request("/schedules/schedule_b/", params)
            return data.get("results", [])
        except Exception as e:
            self._log(f"Error fetching disbursements: {e}")
            return []

    async def get_independent_expenditures(
        self,
        candidate_id: Optional[str] = None,
        committee_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        params = {"per_page": limit, "page": 1}

        if candidate_id:
            params["candidate_id"] = candidate_id
        if committee_id:
            params["committee_id"] = committee_id

        try:
            data = await self._make_request("/independent_expenditures/", params)
            return data.get("results", [])
        except Exception as e:
            self._log(f"Error fetching independent expenditures: {e}")
            return []
