"""
News Analysis MCP Server

Processes financial news and performs sentiment analysis using NLP techniques.
Integrates with news APIs and provides entity extraction and trend analysis.
"""

import httpx
import asyncio
from typing import Optional, Dict, List, Any, Callable
from datetime import datetime, date, timedelta
from dataclasses import dataclass
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from gov_analysis.config import settings
from gov_analysis.nlp.enhanced_processor import FinancialDomainProcessor

logger = logging.getLogger(__name__)


@dataclass
class NewsArticle:
    title: str
    source: str
    published_date: datetime
    content: str
    url: str
    sentiment_score: Optional[float] = None
    entities: Optional[List[Dict[str, Any]]] = None


@dataclass
class SentimentTrend:
    symbol: str
    time_period: str
    average_sentiment: float
    article_count: int
    trend_direction: str  # "positive", "negative", "neutral"
    confidence: float


@dataclass
class EntityExtraction:
    entity_type: str
    entity_value: str
    confidence: float
    context: str
    mentions: int


class APIError(Exception):
    """Base exception for News Analysis API errors"""
    pass


class RateLimitError(APIError):
    """Rate limit exceeded"""
    pass


class NetworkError(APIError):
    """Network connectivity issue"""
    pass


class NewsAnalysisServer:
    """MCP Server for financial news processing and sentiment analysis"""
    
    def __init__(self, progress_callback: Optional[Callable[[str], None]] = None):
        self.session: Optional[httpx.AsyncClient] = None
        self.progress_callback = progress_callback
        self.nlp_processor = FinancialDomainProcessor()
        self.newsapi_key = getattr(settings, 'newsapi_key', None)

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

    async def search_financial_news(
        self,
        query: str,
        days_back: int = 7,
        language: str = "en",
        country: str = "us"
    ) -> List[NewsArticle]:
        """
        Search for financial news articles
        
        Args:
            query: Search query (e.g., "Apple stock", "financial markets")
            days_back: Number of days to look back
            language: Language of news articles
            country: Country code for news source
        """
        self._log(f"Searching financial news for: {query}")
        
        if not self.newsapi_key:
            self._log("NewsAPI key not configured, returning empty results")
            return []
        
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": query,
            "language": language,
            "sortBy": "publishedAt",
            "pageSize": 100,
            "apiKey": self.newsapi_key
        }
        
        try:
            response = await self._request_with_retry("GET", url, params=params)
            data = response.json()
            
            articles = []
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days_back)
            
            for article in data.get("articles", []):
                published_date = datetime.fromisoformat(article["publishedAt"].replace("Z", "+00:00"))
                
                # Filter by date
                if start_date <= published_date.date() <= end_date:
                    news_article = NewsArticle(
                        title=article["title"],
                        source=article["source"]["name"],
                        published_date=published_date,
                        content=article.get("description", ""),
                        url=article["url"]
                    )
                    
                    # Perform sentiment analysis and entity extraction
                    await self._analyze_article(news_article)
                    articles.append(news_article)
            
            return articles
            
        except Exception as e:
            self._log(f"Error searching financial news: {e}")
            return []

    async def analyze_news_sentiment(
        self,
        symbol: str,
        days_back: int = 30
    ) -> Dict[str, Any]:
        """
        Analyze sentiment for news related to a specific symbol
        
        Args:
            symbol: Stock symbol to analyze
            days_back: Number of days to analyze
        """
        self._log(f"Analyzing news sentiment for {symbol}")
        
        # Search for news related to the symbol
        news = await self.search_financial_news(symbol, days_back)
        
        if not news:
            return {
                "symbol": symbol,
                "analysis_period": f"{days_back} days",
                "total_articles": 0,
                "average_sentiment": 0.0,
                "sentiment_distribution": {"positive": 0, "negative": 0, "neutral": 0},
                "trend": "neutral",
                "confidence": 0.0
            }
        
        # Calculate sentiment statistics
        sentiment_scores = [article.sentiment_score for article in news if article.sentiment_score is not None]
        
        if not sentiment_scores:
            return {
                "symbol": symbol,
                "analysis_period": f"{days_back} days",
                "total_articles": len(news),
                "average_sentiment": 0.0,
                "sentiment_distribution": {"positive": 0, "negative": 0, "neutral": 0},
                "trend": "neutral",
                "confidence": 0.0
            }
        
        avg_sentiment = sum(sentiment_scores) / len(sentiment_scores)
        positive_count = sum(1 for score in sentiment_scores if score > 0.1)
        negative_count = sum(1 for score in sentiment_scores if score < -0.1)
        neutral_count = len(sentiment_scores) - positive_count - negative_count
        
        # Determine trend direction
        if avg_sentiment > 0.1:
            trend = "positive"
        elif avg_sentiment < -0.1:
            trend = "negative"
        else:
            trend = "neutral"
        
        # Calculate confidence based on article count and sentiment variance
        confidence = min(1.0, len(news) / 10.0)  # Simple confidence metric
        
        return {
            "symbol": symbol,
            "analysis_period": f"{days_back} days",
            "total_articles": len(news),
            "average_sentiment": round(avg_sentiment, 3),
            "sentiment_distribution": {
                "positive": positive_count,
                "negative": negative_count,
                "neutral": neutral_count
            },
            "trend": trend,
            "confidence": round(confidence, 3)
        }

    async def extract_entities_from_news(
        self,
        news_articles: List[NewsArticle]
    ) -> List[EntityExtraction]:
        """
        Extract entities from a list of news articles
        
        Args:
            news_articles: List of news articles to process
        """
        self._log(f"Extracting entities from {len(news_articles)} news articles")
        
        all_entities = []
        
        for article in news_articles:
            if article.content and article.entities:
                for entity in article.entities:
                    entity_extraction = EntityExtraction(
                        entity_type=entity["type"],
                        entity_value=entity["value"],
                        confidence=entity["confidence"],
                        context=article.title,
                        mentions=1
                    )
                    all_entities.append(entity_extraction)
        
        # Group entities by type and value
        entity_groups = {}
        for entity in all_entities:
            key = f"{entity.entity_type}:{entity.entity_value}"
            if key in entity_groups:
                entity_groups[key].mentions += 1
            else:
                entity_groups[key] = entity
        
        return list(entity_groups.values())

    async def get_news_sentiment_trends(
        self,
        symbol: str,
        time_period: str = "daily",
        days_back: int = 30
    ) -> List[SentimentTrend]:
        """
        Get sentiment trends over time for a symbol
        
        Args:
            symbol: Stock symbol to analyze
            time_period: Time period for trends ("daily", "weekly", "monthly")
            days_back: Number of days to analyze
        """
        self._log(f"Getting sentiment trends for {symbol} over {time_period} period")
        
        # Get news for the symbol
        news = await self.search_financial_news(symbol, days_back)
        
        if not news:
            return []
        
        # Group articles by time period
        trends = []
        
        if time_period == "daily":
            date_groups = {}
            for article in news:
                date_key = article.published_date.date().isoformat()
                if date_key not in date_groups:
                    date_groups[date_key] = []
                date_groups[date_key].append(article)
            
            for date_str, articles in date_groups.items():
                sentiment_scores = [a.sentiment_score for a in articles if a.sentiment_score is not None]
                if sentiment_scores:
                    avg_sentiment = sum(sentiment_scores) / len(sentiment_scores)
                    trend_direction = "positive" if avg_sentiment > 0.1 else "negative" if avg_sentiment < -0.1 else "neutral"
                    confidence = min(1.0, len(articles) / 5.0)
                    
                    trends.append(SentimentTrend(
                        symbol=symbol,
                        time_period=date_str,
                        average_sentiment=round(avg_sentiment, 3),
                        article_count=len(articles),
                        trend_direction=trend_direction,
                        confidence=round(confidence, 3)
                    ))
        
        elif time_period == "weekly":
            # Group by week
            week_groups = {}
            for article in news:
                week_start = article.published_date.date() - timedelta(days=article.published_date.weekday())
                week_key = week_start.isoformat()
                if week_key not in week_groups:
                    week_groups[week_key] = []
                week_groups[week_key].append(article)
            
            for week_str, articles in week_groups.items():
                sentiment_scores = [a.sentiment_score for a in articles if a.sentiment_score is not None]
                if sentiment_scores:
                    avg_sentiment = sum(sentiment_scores) / len(sentiment_scores)
                    trend_direction = "positive" if avg_sentiment > 0.1 else "negative" if avg_sentiment < -0.1 else "neutral"
                    confidence = min(1.0, len(articles) / 10.0)
                    
                    trends.append(SentimentTrend(
                        symbol=symbol,
                        time_period=f"Week of {week_str}",
                        average_sentiment=round(avg_sentiment, 3),
                        article_count=len(articles),
                        trend_direction=trend_direction,
                        confidence=round(confidence, 3)
                    ))
        
        # Sort trends by time period
        trends.sort(key=lambda x: x.time_period)
        return trends

    async def correlate_news_with_events(
        self,
        symbol: str,
        event_dates: List[date],
        days_window: int = 7
    ) -> Dict[str, Any]:
        """
        Correlate news sentiment with specific events
        
        Args:
            symbol: Stock symbol to analyze
            event_dates: List of event dates to correlate with
            days_window: Number of days before/after event to analyze
        """
        self._log(f"Correlating news for {symbol} with {len(event_dates)} events")
        
        correlations = {}
        
        for event_date in event_dates:
            # Get news around the event date
            start_date = event_date - timedelta(days=days_window)
            end_date = event_date + timedelta(days=days_window)
            
            # Filter news articles by date range
            news = await self.search_financial_news(symbol, days_back=30)  # Get recent news
            event_news = [
                article for article in news
                if start_date <= article.published_date.date() <= end_date
            ]
            
            if event_news:
                sentiment_scores = [a.sentiment_score for a in event_news if a.sentiment_score is not None]
                if sentiment_scores:
                    avg_sentiment = sum(sentiment_scores) / len(sentiment_scores)
                    correlations[event_date.isoformat()] = {
                        "event_date": event_date.isoformat(),
                        "news_count": len(event_news),
                        "average_sentiment": round(avg_sentiment, 3),
                        "sentiment_change": "positive" if avg_sentiment > 0.1 else "negative" if avg_sentiment < -0.1 else "neutral"
                    }
                else:
                    correlations[event_date.isoformat()] = {
                        "event_date": event_date.isoformat(),
                        "news_count": len(event_news),
                        "average_sentiment": 0.0,
                        "sentiment_change": "neutral"
                    }
            else:
                correlations[event_date.isoformat()] = {
                    "event_date": event_date.isoformat(),
                    "news_count": 0,
                    "average_sentiment": 0.0,
                    "sentiment_change": "no_data"
                }
        
        return correlations

    async def _analyze_article(self, article: NewsArticle):
        """Perform NLP analysis on a single article"""
        try:
            # Perform sentiment analysis
            sentiment = await self.nlp_processor.analyze_sentiment(article.content)
            article.sentiment_score = sentiment.get("score", 0.0)
            
            # Extract entities
            entities = await self.nlp_processor.extract_entities(article.content)
            article.entities = entities
            
        except Exception as e:
            self._log(f"Error analyzing article {article.title}: {e}")
            article.sentiment_score = 0.0
            article.entities = []

    async def get_financial_news_summary(
        self,
        symbols: List[str],
        days_back: int = 7
    ) -> Dict[str, Any]:
        """
        Get a summary of financial news for multiple symbols
        
        Args:
            symbols: List of stock symbols to analyze
            days_back: Number of days to analyze
        """
        self._log(f"Getting financial news summary for {len(symbols)} symbols")
        
        summary = {
            "symbols": symbols,
            "analysis_period": f"{days_back} days",
            "total_articles": 0,
            "symbol_sentiments": {},
            "top_entities": [],
            "market_sentiment": "neutral"
        }
        
        all_entities = []
        total_sentiment = 0.0
        total_articles = 0
        
        for symbol in symbols:
            news = await self.search_financial_news(symbol, days_back)
            sentiment_analysis = await self.analyze_news_sentiment(symbol, days_back)
            
            summary["symbol_sentiments"][symbol] = sentiment_analysis
            summary["total_articles"] += sentiment_analysis["total_articles"]
            
            if sentiment_analysis["average_sentiment"] != 0.0:
                total_sentiment += sentiment_analysis["average_sentiment"]
                total_articles += 1
            
            # Extract entities from news
            if news:
                entities = await self.extract_entities_from_news(news)
                all_entities.extend(entities)
        
        # Calculate overall market sentiment
        if total_articles > 0:
            overall_sentiment = total_sentiment / total_articles
            summary["market_sentiment"] = "positive" if overall_sentiment > 0.1 else "negative" if overall_sentiment < -0.1 else "neutral"
        
        # Get top entities
        entity_counts = {}
        for entity in all_entities:
            key = f"{entity.entity_type}:{entity.entity_value}"
            if key in entity_counts:
                entity_counts[key]["count"] += entity.mentions
            else:
                entity_counts[key] = {
                    "type": entity.entity_type,
                    "value": entity.entity_value,
                    "count": entity.mentions
                }
        
        summary["top_entities"] = sorted(
            entity_counts.values(),
            key=lambda x: x["count"],
            reverse=True
        )[:10]
        
        return summary