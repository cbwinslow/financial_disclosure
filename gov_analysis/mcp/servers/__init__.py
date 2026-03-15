"""
Enhanced MCP Server Architecture for GovAnalysis Platform

This module contains the MCP servers for integrating additional data sources
and advanced analysis capabilities.
"""

from .govinfo_server import GovInfoServer
from .sec_edgar_server import SECEDGARServer
from .market_data_server import MarketDataServer
from .news_analysis_server import NewsAnalysisServer
from .fraud_detection_server import FraudDetectionServer

__all__ = [
    'GovInfoServer',
    'SECEDGARServer', 
    'MarketDataServer',
    'NewsAnalysisServer',
    'FraudDetectionServer'
]