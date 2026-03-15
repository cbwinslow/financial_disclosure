"""
Market Data MCP Server

Provides real-time stock prices and market data from various sources.
Includes support for Alpha Vantage, Yahoo Finance, and other market data APIs.
"""

import httpx
import asyncio
from typing import Optional, Dict, List, Any, Callable
from datetime import datetime, date, timedelta
from dataclasses import dataclass
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from gov_analysis.config import settings

logger = logging.getLogger(__name__)


@dataclass
class StockPrice:
    symbol: str
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: int
    adjusted_close: Optional[float] = None


@dataclass
class MarketNews:
    title: str
    source: str
    published_date: datetime
    content: str
    url: str
    sentiment: Optional[float] = None


@dataclass
class TechnicalIndicator:
    symbol: str
    indicator_type: str
    values: List[Dict[str, Any]]
    timestamp: datetime


class APIError(Exception):
    """Base exception for Market Data API errors"""
    pass


class RateLimitError(APIError):
    """Rate limit exceeded"""
    pass


class NetworkError(APIError):
    """Network connectivity issue"""
    pass


class MarketDataServer:
    """MCP Server for market data and stock prices"""
    
    def __init__(self, progress_callback: Optional[Callable[[str], None]] = None):
        self.session: Optional[httpx.AsyncClient] = None
        self.progress_callback = progress_callback
        self.alpha_vantage_key = getattr(settings, 'alpha_vantage_key', None)
        self.polygon_key = getattr(settings, 'polygon_key', None)

    def _log(self, message: str):
        if self.progress_callback:
            self.progress_callback(message)
        logger.info(message)

    async def __aenter__(self):
        self.session = httpx.AsyncClient(
            timeout=30.0,
            headers={"User-Agent": "GovAnalysis/1.0"}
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

    async def get_stock_prices(
        self,
        symbol: str,
        days_back: int = 30,
        data_source: str = "alpha_vantage"
    ) -> List[StockPrice]:
        """
        Get historical stock prices for a symbol
        
        Args:
            symbol: Stock symbol (e.g., "AAPL", "MSFT")
            days_back: Number of days of historical data to retrieve
            data_source: Data source to use ("alpha_vantage", "yahoo", "polygon")
        """
        self._log(f"Getting stock prices for {symbol} from {data_source}")
        
        if data_source == "alpha_vantage":
            return await self._get_alpha_vantage_prices(symbol, days_back)
        elif data_source == "yahoo":
            return await self._get_yahoo_prices(symbol, days_back)
        elif data_source == "polygon":
            return await self._get_polygon_prices(symbol, days_back)
        else:
            raise APIError(f"Unsupported data source: {data_source}")

    async def _get_alpha_vantage_prices(self, symbol: str, days_back: int) -> List[StockPrice]:
        """Get prices from Alpha Vantage API"""
        if not self.alpha_vantage_key:
            raise APIError("Alpha Vantage API key not configured")
        
        url = "https://www.alphavantage.co/query"
        params = {
            "function": "TIME_SERIES_DAILY_ADJUSTED",
            "symbol": symbol,
            "outputsize": "compact" if days_back <= 100 else "full",
            "apikey": self.alpha_vantage_key
        }
        
        try:
            response = await self._request_with_retry("GET", url, params=params)
            data = response.json()
            
            if "Time Series (Daily)" not in data:
                raise APIError(f"No data found for symbol {symbol}")
            
            time_series = data["Time Series (Daily)"]
            prices = []
            
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days_back)
            
            for date_str, price_data in time_series.items():
                trade_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                
                if start_date <= trade_date <= end_date:
                    prices.append(StockPrice(
                        symbol=symbol,
                        date=trade_date,
                        open=float(price_data["1. open"]),
                        high=float(price_data["2. high"]),
                        low=float(price_data["3. low"]),
                        close=float(price_data["4. close"]),
                        volume=int(price_data["6. volume"]),
                        adjusted_close=float(price_data["5. adjusted close"])
                    ))
            
            # Sort by date
            prices.sort(key=lambda x: x.date)
            return prices
            
        except Exception as e:
            self._log(f"Error getting Alpha Vantage prices: {e}")
            return []

    async def _get_yahoo_prices(self, symbol: str, days_back: int) -> List[StockPrice]:
        """Get prices from Yahoo Finance (using yfinance library or web scraping)"""
        # This would require yfinance library or web scraping
        # For now, return empty list as placeholder
        self._log(f"Yahoo Finance integration not implemented yet for {symbol}")
        return []

    async def _get_polygon_prices(self, symbol: str, days_back: int) -> List[StockPrice]:
        """Get prices from Polygon.io API"""
        if not self.polygon_key:
            raise APIError("Polygon.io API key not configured")
        
        url = f"https://api.polygon.io/v2/aggs/ticker/{symbol}/range/1/day"
        params = {
            "adjusted": "true",
            "sort": "desc",
            "limit": days_back,
            "apiKey": self.polygon_key
        }
        
        try:
            response = await self._request_with_retry("GET", url, params=params)
            data = response.json()
            
            if data.get("status") != "OK":
                raise APIError(f"Polygon.io API error: {data.get('error', 'Unknown error')}")
            
            prices = []
            for result in data.get("results", []):
                prices.append(StockPrice(
                    symbol=symbol,
                    date=datetime.fromtimestamp(result["t"] / 1000).date(),
                    open=result["o"],
                    high=result["h"],
                    low=result["l"],
                    close=result["c"],
                    volume=result["v"]
                ))
            
            # Sort by date
            prices.sort(key=lambda x: x.date)
            return prices
            
        except Exception as e:
            self._log(f"Error getting Polygon.io prices: {e}")
            return []

    async def get_market_news(
        self,
        symbol: Optional[str] = None,
        query: Optional[str] = None,
        days_back: int = 7
    ) -> List[MarketNews]:
        """
        Get financial news related to a symbol or query
        
        Args:
            symbol: Stock symbol to get news for
            query: Custom search query
            days_back: Number of days of news to retrieve
        """
        if symbol:
            query = f"{symbol} stock"
        elif not query:
            query = "financial markets"
        
        self._log(f"Getting market news for: {query}")
        
        # Use NewsAPI or other news sources
        # This is a placeholder implementation
        return await self._get_newsapi_news(query, days_back)

    async def _get_newsapi_news(self, query: str, days_back: int) -> List[MarketNews]:
        """Get news from NewsAPI"""
        newsapi_key = getattr(settings, 'newsapi_key', None)
        if not newsapi_key:
            self._log("NewsAPI key not configured, returning empty news list")
            return []
        
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": query,
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": 50,
            "apiKey": newsapi_key
        }
        
        try:
            response = await self._request_with_retry("GET", url, params=params)
            data = response.json()
            
            news = []
            for article in data.get("articles", []):
                published_date = datetime.fromisoformat(article["publishedAt"].replace("Z", "+00:00"))
                
                # Filter by date
                if published_date.date() >= (datetime.now().date() - timedelta(days=days_back)):
                    news.append(MarketNews(
                        title=article["title"],
                        source=article["source"]["name"],
                        published_date=published_date,
                        content=article.get("description", ""),
                        url=article["url"]
                    ))
            
            return news
            
        except Exception as e:
            self._log(f"Error getting NewsAPI news: {e}")
            return []

    async def calculate_indicators(
        self,
        symbol: str,
        indicator_type: str,
        period: int = 14
    ) -> TechnicalIndicator:
        """
        Calculate technical indicators for a stock
        
        Args:
            symbol: Stock symbol
            indicator_type: Type of indicator ("SMA", "EMA", "RSI", "MACD")
            period: Period for the indicator calculation
        """
        self._log(f"Calculating {indicator_type} for {symbol} with period {period}")
        
        # Get historical prices first
        prices = await self.get_stock_prices(symbol, days_back=period * 3)
        
        if not prices:
            raise APIError(f"No price data available for {symbol}")
        
        values = []
        
        if indicator_type.upper() == "SMA":
            values = self._calculate_sma(prices, period)
        elif indicator_type.upper() == "EMA":
            values = self._calculate_ema(prices, period)
        elif indicator_type.upper() == "RSI":
            values = self._calculate_rsi(prices, period)
        elif indicator_type.upper() == "MACD":
            values = self._calculate_macd(prices)
        else:
            raise APIError(f"Unsupported indicator type: {indicator_type}")
        
        return TechnicalIndicator(
            symbol=symbol,
            indicator_type=indicator_type,
            values=values,
            timestamp=datetime.now()
        )

    def _calculate_sma(self, prices: List[StockPrice], period: int) -> List[Dict[str, Any]]:
        """Calculate Simple Moving Average"""
        if len(prices) < period:
            return []
        
        sma_values = []
        for i in range(period - 1, len(prices)):
            close_prices = [p.close for p in prices[i - period + 1:i + 1]]
            sma = sum(close_prices) / period
            sma_values.append({
                "date": prices[i].date.isoformat(),
                "value": round(sma, 2)
            })
        
        return sma_values

    def _calculate_ema(self, prices: List[StockPrice], period: int) -> List[Dict[str, Any]]:
        """Calculate Exponential Moving Average"""
        if len(prices) < period:
            return []
        
        ema_values = []
        multiplier = 2 / (period + 1)
        
        # Start with SMA as first EMA value
        initial_prices = [p.close for p in prices[:period]]
        ema = sum(initial_prices) / period
        ema_values.append({
            "date": prices[period - 1].date.isoformat(),
            "value": round(ema, 2)
        })
        
        # Calculate subsequent EMA values
        for i in range(period, len(prices)):
            ema = (prices[i].close * multiplier) + (ema * (1 - multiplier))
            ema_values.append({
                "date": prices[i].date.isoformat(),
                "value": round(ema, 2)
            })
        
        return ema_values

    def _calculate_rsi(self, prices: List[StockPrice], period: int) -> List[Dict[str, Any]]:
        """Calculate Relative Strength Index"""
        if len(prices) < period + 1:
            return []
        
        rsi_values = []
        
        for i in range(period, len(prices)):
            gains = []
            losses = []
            
            for j in range(i - period, i):
                price_change = prices[j + 1].close - prices[j].close
                if price_change > 0:
                    gains.append(price_change)
                else:
                    losses.append(abs(price_change))
            
            if not gains or not losses:
                rsi = 50.0  # Neutral
            else:
                avg_gain = sum(gains) / period
                avg_loss = sum(losses) / period
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))
            
            rsi_values.append({
                "date": prices[i].date.isoformat(),
                "value": round(rsi, 2)
            })
        
        return rsi_values

    def _calculate_macd(self, prices: List[StockPrice]) -> List[Dict[str, Any]]:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        if len(prices) < 26:
            return []
        
        macd_values = []
        
        # Calculate 12-day EMA and 26-day EMA
        ema_12 = self._calculate_ema(prices, 12)
        ema_26 = self._calculate_ema(prices, 26)
        
        # Find common dates
        dates_12 = {item["date"] for item in ema_12}
        dates_26 = {item["date"] for item in ema_26}
        common_dates = sorted(list(dates_12 & dates_26))
        
        for date_str in common_dates:
            ema12_val = next(item["value"] for item in ema_12 if item["date"] == date_str)
            ema26_val = next(item["value"] for item in ema_26 if item["date"] == date_str)
            macd = ema12_val - ema26_val
            
            macd_values.append({
                "date": date_str,
                "macd": round(macd, 2),
                "ema_12": round(ema12_val, 2),
                "ema_26": round(ema26_val, 2)
            })
        
        return macd_values

    async def get_sector_data(self, sector: str) -> Dict[str, Any]:
        """
        Get sector-specific market data
        
        Args:
            sector: Sector name (e.g., "technology", "healthcare")
        """
        self._log(f"Getting sector data for {sector}")
        
        # This would integrate with sector-specific APIs or ETF data
        # Placeholder implementation
        return {
            "sector": sector,
            "performance": {},
            "top_stocks": [],
            "last_updated": datetime.now().isoformat()
        }

    async def get_market_overview(self) -> Dict[str, Any]:
        """Get overall market overview and indices data"""
        self._log("Getting market overview")
        
        # Get major indices data (S&P 500, Dow Jones, Nasdaq)
        indices = ["^GSPC", "^DJI", "^IXIC"]
        overview = {
            "indices": {},
            "market_status": "open" if self._is_market_open() else "closed",
            "last_updated": datetime.now().isoformat()
        }
        
        for index in indices:
            try:
                prices = await self.get_stock_prices(index, days_back=1)
                if prices:
                    overview["indices"][index] = {
                        "current_price": prices[-1].close,
                        "change": prices[-1].close - prices[0].open if len(prices) > 1 else 0,
                        "change_percent": ((prices[-1].close - prices[0].open) / prices[0].open * 100) if len(prices) > 1 else 0
                    }
            except Exception as e:
                overview["indices"][index] = {"error": str(e)}
        
        return overview

    def _is_market_open(self) -> bool:
        """Check if the market is currently open"""
        now = datetime.now()
        # NYSE hours: 9:30 AM - 4:00 PM ET, Monday-Friday
        if now.weekday() >= 5:  # Weekend
            return False
        
        market_open = now.replace(hour=9, minute=30, second=0, microsecond=0)
        market_close = now.replace(hour=16, minute=0, second=0, microsecond=0)
        
        return market_open <= now <= market_close