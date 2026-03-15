"""
MCP Server Manager

Centralized management system for all MCP servers with unified data access patterns.
Provides a consistent interface for accessing all data sources through MCP protocol.
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List, Callable, AsyncContextManager
from contextlib import asynccontextmanager
from dataclasses import dataclass
from enum import Enum
import importlib
import sys
from pathlib import Path

from gov_analysis.config import settings

logger = logging.getLogger(__name__)


class ServerStatus(str, Enum):
    NOT_STARTED = "not_started"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class ServerInfo:
    name: str
    module_path: str
    class_name: str
    status: ServerStatus
    description: str
    dependencies: List[str]
    capabilities: List[str]


class MCPManager:
    """Centralized MCP server manager with unified data access"""
    
    def __init__(self):
        self.servers: Dict[str, Any] = {}
        self.server_info: Dict[str, ServerInfo] = {}
        self._setup_server_registry()
    
    def _setup_server_registry(self):
        """Register all available MCP servers"""
        self.server_info = {
            "govinfo": ServerInfo(
                name="govinfo",
                module_path="gov_analysis.mcp.servers.govinfo_server",
                class_name="GovInfoServer",
                status=ServerStatus.NOT_STARTED,
                description="Government publications and legislative data",
                dependencies=[],
                capabilities=[
                    "search_govinfo",
                    "get_bill_details", 
                    "get_regulation_details",
                    "get_congressional_record",
                    "analyze_bill_sponsorship",
                    "get_legislative_calendar"
                ]
            ),
            "sec_edgar": ServerInfo(
                name="sec_edgar",
                module_path="gov_analysis.mcp.servers.sec_edgar_server",
                class_name="SECEDGARServer",
                status=ServerStatus.NOT_STARTED,
                description="SEC filings and insider transaction data",
                dependencies=[],
                capabilities=[
                    "get_company_info",
                    "get_company_filings",
                    "get_insider_transactions",
                    "analyze_filing_sentiment",
                    "detect_insider_patterns"
                ]
            ),
            "market_data": ServerInfo(
                name="market_data",
                module_path="gov_analysis.mcp.servers.market_data_server",
                class_name="MarketDataServer",
                status=ServerStatus.NOT_STARTED,
                description="Real-time stock prices and market data",
                dependencies=[],
                capabilities=[
                    "get_stock_prices",
                    "get_market_news",
                    "calculate_indicators",
                    "get_sector_data",
                    "get_market_overview"
                ]
            ),
            "news_analysis": ServerInfo(
                name="news_analysis",
                module_path="gov_analysis.mcp.servers.news_analysis_server",
                class_name="NewsAnalysisServer",
                status=ServerStatus.NOT_STARTED,
                description="Financial news processing and sentiment analysis",
                dependencies=[],
                capabilities=[
                    "search_financial_news",
                    "analyze_news_sentiment",
                    "extract_entities_from_news",
                    "get_news_sentiment_trends",
                    "correlate_news_with_events"
                ]
            ),
            "fraud_detection": ServerInfo(
                name="fraud_detection",
                module_path="gov_analysis.mcp.servers.fraud_detection_server",
                class_name="FraudDetectionServer",
                status=ServerStatus.NOT_STARTED,
                description="Advanced fraud detection and pattern analysis",
                dependencies=["govinfo", "sec_edgar", "market_data", "news_analysis"],
                capabilities=[
                    "detect_insider_trading_patterns",
                    "detect_campaign_finance_anomalies",
                    "detect_financial_disclosure_inconsistencies",
                    "perform_comprehensive_risk_assessment",
                    "detect_systemic_risks"
                ]
            ),
        }
    
    async def start_server(self, server_name: str) -> bool:
        """Start a specific MCP server"""
        if server_name not in self.server_info:
            logger.error(f"Unknown server: {server_name}")
            return False
        
        server_info = self.server_info[server_name]
        
        if server_info.status == ServerStatus.RUNNING:
            logger.info(f"Server {server_name} already running")
            return True
        
        try:
            server_info.status = ServerStatus.STARTING
            logger.info(f"Starting server: {server_name}")
            
            # Check dependencies
            for dep in server_info.dependencies:
                if self.server_info[dep].status != ServerStatus.RUNNING:
                    logger.error(f"Dependency {dep} not running for server {server_name}")
                    server_info.status = ServerStatus.ERROR
                    return False
            
            # Import and instantiate server
            module = importlib.import_module(server_info.module_path)
            server_class = getattr(module, server_info.class_name)
            
            # Initialize server with optional database session
            if hasattr(server_class, '__init__'):
                try:
                    # Try to get database session from context
                    db_session = getattr(self, '_db_session', None)
                    if db_session:
                        server = server_class(db_session)
                    else:
                        server = server_class()
                except TypeError:
                    # Server doesn't require database session
                    server = server_class()
            
            self.servers[server_name] = server
            server_info.status = ServerStatus.RUNNING
            
            logger.info(f"Server {server_name} started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start server {server_name}: {e}")
            server_info.status = ServerStatus.ERROR
            return False
    
    async def stop_server(self, server_name: str) -> bool:
        """Stop a specific MCP server"""
        if server_name not in self.servers:
            logger.warning(f"Server {server_name} not running")
            return True
        
        try:
            server_info = self.server_info[server_name]
            server_info.status = ServerStatus.STOPPING
            
            server = self.servers[server_name]
            
            # Handle async context managers
            if hasattr(server, '__aexit__'):
                await server.__aexit__(None, None, None)
            elif hasattr(server, 'close'):
                if asyncio.iscoroutinefunction(server.close):
                    await server.close()
                else:
                    server.close()
            
            del self.servers[server_name]
            server_info.status = ServerStatus.STOPPED
            
            logger.info(f"Server {server_name} stopped successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop server {server_name}: {e}")
            return False
    
    async def start_all_servers(self) -> Dict[str, bool]:
        """Start all MCP servers in dependency order"""
        results = {}
        
        # Start servers in dependency order
        for server_name, server_info in self.server_info.items():
            # Check if all dependencies are running
            dependencies_met = all(
                self.server_info[dep].status == ServerStatus.RUNNING 
                for dep in server_info.dependencies
            )
            
            if dependencies_met:
                results[server_name] = await self.start_server(server_name)
            else:
                logger.warning(f"Skipping {server_name} due to unmet dependencies")
                results[server_name] = False
        
        return results
    
    async def stop_all_servers(self) -> Dict[str, bool]:
        """Stop all MCP servers"""
        results = {}
        
        # Stop servers in reverse dependency order
        for server_name in reversed(list(self.servers.keys())):
            results[server_name] = await self.stop_server(server_name)
        
        return results
    
    def get_server(self, server_name: str) -> Optional[Any]:
        """Get a running server instance"""
        return self.servers.get(server_name)
    
    def get_server_status(self, server_name: str) -> Optional[ServerStatus]:
        """Get server status"""
        if server_name in self.server_info:
            return self.server_info[server_name].status
        return None
    
    def list_servers(self) -> Dict[str, ServerInfo]:
        """List all registered servers"""
        return self.server_info.copy()
    
    def get_capabilities(self, server_name: str) -> List[str]:
        """Get capabilities of a server"""
        if server_name in self.server_info:
            return self.server_info[server_name].capabilities
        return []
    
    @asynccontextmanager
    async def server_context(self, server_name: str):
        """Context manager for single server"""
        try:
            await self.start_server(server_name)
            yield self.get_server(server_name)
        finally:
            await self.stop_server(server_name)
    
    @asynccontextmanager  
    async def multi_server_context(self, server_names: List[str]):
        """Context manager for multiple servers"""
        started_servers = []
        try:
            # Start all requested servers
            for server_name in server_names:
                if await self.start_server(server_name):
                    started_servers.append(server_name)
            
            # Yield server instances
            yield {name: self.get_server(name) for name in started_servers}
            
        finally:
            # Stop all started servers
            for server_name in started_servers:
                await self.stop_server(server_name)
    
    def set_database_session(self, db_session):
        """Set database session for servers that need it"""
        self._db_session = db_session
    
    def get_unified_data_access(self) -> "UnifiedDataAccess":
        """Get unified data access interface"""
        return UnifiedDataAccess(self)


class UnifiedDataAccess:
    """Unified interface for accessing all data sources through MCP servers"""
    
    def __init__(self, manager: MCPManager):
        self.manager = manager
    
    async def search_legislation(self, query: str, collection: str = "BILLS", days_back: int = 365):
        """Unified search for legislation across government sources"""
        async with self.manager.server_context("govinfo") as govinfo:
            return await govinfo.search_govinfo(
                query=query,
                collection=collection,
                start_date=None,  # Calculate based on days_back
                end_date=None,
                page=1,
                page_size=50
            )
    
    async def get_company_analysis(self, ticker: str, days_back: int = 90):
        """Unified company analysis combining SEC data and market data"""
        async with self.manager.multi_server_context(["sec_edgar", "market_data"]) as servers:
            sec_server = servers["sec_edgar"]
            market_server = servers["market_data"]
            
            # Get company information from SEC
            company_info = await sec_server.get_company_info(ticker)
            
            # Get market data
            stock_prices = await market_server.get_stock_prices(ticker, days_back=days_back)
            
            # Get insider transactions
            insider_transactions = await sec_server.get_insider_transactions(ticker, days_back=days_back)
            
            return {
                "company_info": company_info,
                "stock_prices": stock_prices,
                "insider_transactions": insider_transactions
            }
    
    async def analyze_politician_financial_activity(
        self, 
        politician_name: str, 
        politician_id: Optional[int] = None,
        analysis_period_days: int = 365
    ):
        """Comprehensive analysis of politician's financial activity"""
        servers_needed = ["govinfo", "sec_edgar", "fraud_detection"]
        
        async with self.manager.multi_server_context(servers_needed) as servers:
            govinfo = servers["govinfo"]
            sec_server = servers["sec_edgar"]
            fraud_detection = servers["fraud_detection"]
            
            results = {}
            
            # Analyze bill sponsorship
            if politician_name:
                sponsorship = await govinfo.analyze_bill_sponsorship(politician_name)
                results["bill_sponsorship"] = sponsorship
            
            # Perform comprehensive risk assessment
            if politician_id:
                risk_assessment = await fraud_detection.perform_comprehensive_risk_assessment(
                    politician_id, analysis_period_days
                )
                results["risk_assessment"] = risk_assessment
            
            return results
    
    async def detect_insider_trading_patterns(
        self,
        politician_id: int,
        stock_ticker: str,
        analysis_period_days: int = 90
    ):
        """Detect potential insider trading by correlating politician activity with stock movements"""
        servers_needed = ["sec_edgar", "market_data", "fraud_detection"]
        
        async with self.manager.multi_server_context(servers_needed) as servers:
            sec_server = servers["sec_edgar"]
            market_server = servers["market_data"]
            fraud_detection = servers["fraud_detection"]
            
            # Get insider transactions for the politician
            insider_alerts = await fraud_detection.detect_insider_trading_patterns(
                politician_id, analysis_period_days
            )
            
            # Get stock price data
            stock_data = await market_server.get_stock_prices(
                stock_ticker, days_back=analysis_period_days
            )
            
            # Get company filings
            company_filings = await sec_server.get_company_filings(stock_ticker, days_back=analysis_period_days)
            
            return {
                "insider_alerts": insider_alerts,
                "stock_data": stock_data,
                "company_filings": company_filings
            }
    
    async def comprehensive_campaign_finance_analysis(
        self,
        politician_id: int,
        analysis_period_days: int = 365
    ):
        """Comprehensive campaign finance analysis"""
        servers_needed = ["fraud_detection"]
        
        async with self.manager.multi_server_context(servers_needed) as servers:
            fraud_detection = servers["fraud_detection"]
            
            # Get campaign finance anomalies
            anomalies = await fraud_detection.detect_campaign_finance_anomalies(
                politician_id, analysis_period_days
            )
            
            return {
                "anomalies": anomalies
            }
    
    async def get_market_sentiment_analysis(
        self,
        ticker: str,
        days_back: int = 30
    ):
        """Get market sentiment from news and correlate with stock performance"""
        servers_needed = ["news_analysis", "market_data"]
        
        async with self.manager.multi_server_context(servers_needed) as servers:
            news_server = servers["news_analysis"]
            market_server = servers["market_data"]
            
            # Get news sentiment
            news_sentiment = await news_server.analyze_news_sentiment(ticker, days_back)
            
            # Get stock performance
            stock_performance = await market_server.get_stock_prices(ticker, days_back)
            
            return {
                "news_sentiment": news_sentiment,
                "stock_performance": stock_performance
            }
    
    async def systemic_risk_analysis(self, analysis_period_days: int = 365):
        """Analyze systemic risks across all politicians and financial data"""
        async with self.manager.server_context("fraud_detection") as fraud_detection:
            return await fraud_detection.detect_systemic_risks(analysis_period_days)


# Global MCP Manager instance
mcp_manager = MCPManager()


async def quick_start_servers(server_names: List[str]) -> Dict[str, Any]:
    """Quick start function for common use cases"""
    async with mcp_manager.multi_server_context(server_names) as servers:
        return servers


async def shutdown_all_servers():
    """Shutdown all running servers"""
    await mcp_manager.stop_all_servers()


# Convenience functions for common operations
async def search_government_data(query: str, data_type: str = "legislation"):
    """Quick search government data"""
    if data_type == "legislation":
        async with mcp_manager.server_context("govinfo") as govinfo:
            return await govinfo.search_govinfo(query, collection="BILLS")
    elif data_type == "regulations":
        async with mcp_manager.server_context("govinfo") as govinfo:
            return await govinfo.search_govinfo(query, collection="FR")


async def analyze_stock_with_news(ticker: str):
    """Quick stock and news analysis"""
    async with mcp_manager.multi_server_context(["market_data", "news_analysis"]) as servers:
        market_data = await servers["market_data"].get_stock_prices(ticker, days_back=30)
        news_sentiment = await servers["news_analysis"].analyze_news_sentiment(ticker, days_back=30)
        
        return {
            "stock_data": market_data,
            "news_sentiment": news_sentiment
        }


async def politician_risk_check(politician_id: int):
    """Quick risk assessment for a politician"""
    async with mcp_manager.server_context("fraud_detection") as fraud_detection:
        return await fraud_detection.perform_comprehensive_risk_assessment(politician_id, 365)


if __name__ == "__main__":
    # Example usage
    async def main():
        # Start all servers
        results = await mcp_manager.start_all_servers()
        print("Server startup results:", results)
        
        # Example: Search for legislation
        legislation = await search_government_data("infrastructure", "legislation")
        print(f"Found {len(legislation.get('results', []))} legislation items")
        
        # Example: Analyze stock with news
        analysis = await analyze_stock_with_news("AAPL")
        print(f"Stock analysis completed for AAPL")
        
        # Example: Politician risk check
        risk = await politician_risk_check(123)
        print(f"Risk assessment completed: {risk.risk_level}")
        
        # Shutdown
        await shutdown_all_servers()
    
    # Run the example
    asyncio.run(main())