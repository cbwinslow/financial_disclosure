#!/usr/bin/env python3
"""
Comprehensive download debugging test suite.
This test suite systematically tests each data source and provides detailed error analysis.
"""

import os
import sys
import json
import tempfile
import logging
from datetime import datetime
from pathlib import Path

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from gov_analysis.mcp.manager import MCPManager
from gov_analysis.mcp.bulk_data import FECBulkDataClient, BulkDataType
from gov_analysis.mcp.clients import (
    GovInfoClient, 
    SecEdgarClient, 
    MarketDataClient, 
    NewsAnalysisClient,
    FraudDetectionClient
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DownloadTestResult:
    def __init__(self, source_name):
        self.source_name = source_name
        self.status = "PENDING"
        self.message = ""
        self.error = None
        self.files_downloaded = 0
        self.data_size = 0
        self.detailed_errors = []
        
    def mark_success(self, message="", files=0, size=0):
        self.status = "SUCCESS"
        self.message = message
        self.files_downloaded = files
        self.data_size = size
        
    def mark_failed(self, error, message="", detailed_error=None):
        self.status = "FAILED"
        self.error = error
        self.message = message
        if detailed_error:
            self.detailed_errors.append(detailed_error)
            
    def mark_no_data(self, message=""):
        self.status = "NO_DATA"
        self.message = message

class ComprehensiveDownloadDebugger:
    def __init__(self):
        self.results = {}
        self.test_dir = None
        self.mcp_manager = None
        
    def setup_test_environment(self):
        """Setup test environment with temporary directory."""
        self.test_dir = tempfile.mkdtemp(prefix="gov_analysis_debug_")
        logger.info(f"Download test directory: {self.test_dir}")
        
        # Initialize MCP Manager
        self.mcp_manager = MCPManager()
        
    def cleanup_test_environment(self):
        """Clean up test environment."""
        if self.test_dir and os.path.exists(self.test_dir):
            import shutil
            shutil.rmtree(self.test_dir)
            logger.info(f"Cleaned up download test directory: {self.test_dir}")
            
    def test_bulk_data_download(self):
        """Test bulk data download with detailed error analysis."""
        result = DownloadTestResult("BULK_DATA")
        
        try:
            logger.info("Testing Bulk Data file downloads...")
            
            # Initialize bulk data client
            bulk_client = FECBulkDataClient()
            
            # Test cycle detection
            logger.info("Testing cycle detection...")
            try:
                cycles = bulk_client.get_available_cycles(BulkDataType.INDIVIDUAL_CONTRIBUTIONS)
                logger.info(f"Available cycles: {cycles}")
                
                if not cycles:
                    result.mark_no_data("No available cycles for bulk data download")
                    self.results["BULK_DATA"] = result
                    return
                    
            except Exception as e:
                result.mark_failed(
                    e, 
                    "Failed to get available cycles",
                    f"Cycle detection error: {str(e)}"
                )
                self.results["BULK_DATA"] = result
                return
            
            # Test download for each cycle
            total_files = 0
            total_size = 0
            
            for cycle in cycles[:2]:  # Test first 2 cycles only
                try:
                    logger.info(f"Testing download for cycle {cycle}...")
                    
                    # Create cycle-specific directory
                    cycle_dir = os.path.join(self.test_dir, f"bulk_data_{cycle}")
                    os.makedirs(cycle_dir, exist_ok=True)
                    
                    # Download data
                    files = bulk_client.download_cycle_data(cycle, cycle_dir, BulkDataType.INDIVIDUAL_CONTRIBUTIONS)
                    
                    if files:
                        total_files += len(files)
                        for file_path in files:
                            if os.path.exists(file_path):
                                total_size += os.path.getsize(file_path)
                                logger.info(f"Downloaded: {file_path} ({os.path.getsize(file_path)} bytes)")
                    else:
                        logger.warning(f"No files downloaded for cycle {cycle}")
                        
                except Exception as e:
                    result.detailed_errors.append(f"Cycle {cycle} download failed: {str(e)}")
                    logger.error(f"Cycle {cycle} download failed: {e}")
            
            if total_files > 0:
                result.mark_success(
                    f"Successfully downloaded {total_files} files, {total_size} bytes",
                    total_files,
                    total_size
                )
            else:
                result.mark_no_data("No files were downloaded")
                
        except Exception as e:
            result.mark_failed(e, "Bulk data download failed", f"General error: {str(e)}")
            
        self.results["BULK_DATA"] = result
        
    def test_govinfo_download(self):
        """Test GovInfo download with detailed error analysis."""
        result = DownloadTestResult("GOVINFO")
        
        try:
            logger.info("Testing GovInfo file downloads...")
            
            # Test server startup
            logger.info("Starting GovInfo server...")
            try:
                self.mcp_manager.start_server("govinfo")
                govinfo_client = GovInfoClient()
                logger.info("GovInfo server started successfully")
            except Exception as e:
                result.mark_failed(
                    e,
                    "GovInfo server startup failed",
                    f"Server startup error: {str(e)}"
                )
                self.results["GOVINFO"] = result
                return
            
            # Test search functionality
            try:
                logger.info("Testing GovInfo search...")
                search_results = govinfo_client.search_govinfo("financial disclosure", limit=5)
                logger.info(f"Search results: {len(search_results)} items found")
                
                if search_results:
                    result.mark_success(f"Found {len(search_results)} search results")
                else:
                    result.mark_no_data("No search results found")
                    
            except Exception as e:
                result.mark_failed(
                    e,
                    "GovInfo search failed",
                    f"Search error: {str(e)}"
                )
                
        except Exception as e:
            result.mark_failed(e, "GovInfo download test failed", f"General error: {str(e)}")
            
        self.results["GOVINFO"] = result
        
    def test_sec_edgar_download(self):
        """Test SEC EDGAR download with detailed error analysis."""
        result = DownloadTestResult("SEC_EDGAR")
        
        try:
            logger.info("Testing SEC EDGAR file downloads...")
            
            # Test server startup
            logger.info("Starting SEC EDGAR server...")
            try:
                self.mcp_manager.start_server("sec_edgar")
                sec_client = SecEdgarClient()
                logger.info("SEC EDGAR server started successfully")
            except Exception as e:
                result.mark_failed(
                    e,
                    "SEC EDGAR server startup failed",
                    f"Server startup error: {str(e)}"
                )
                self.results["SEC_EDGAR"] = result
                return
            
            # Test CIK lookup
            try:
                logger.info("Testing CIK lookup...")
                cik = sec_client.get_cik_from_ticker("AAPL")
                logger.info(f"CIK for AAPL: {cik}")
                
                if cik:
                    # Test filing search
                    logger.info("Testing filing search...")
                    filings = sec_client.search_filings(cik, "10-K", limit=3)
                    logger.info(f"Found {len(filings)} filings")
                    
                    if filings:
                        result.mark_success(f"Found {len(filings)} SEC filings")
                    else:
                        result.mark_no_data("No SEC filings found")
                else:
                    result.mark_no_data("Could not get CIK for AAPL")
                    
            except Exception as e:
                result.mark_failed(
                    e,
                    "SEC EDGAR operations failed",
                    f"CIK/filing error: {str(e)}"
                )
                
        except Exception as e:
            result.mark_failed(e, "SEC EDGAR download test failed", f"General error: {str(e)}")
            
        self.results["SEC_EDGAR"] = result
        
    def test_market_data_download(self):
        """Test Market Data download with detailed error analysis."""
        result = DownloadTestResult("MARKET_DATA")
        
        try:
            logger.info("Testing Market Data file downloads...")
            
            # Test server startup
            logger.info("Starting Market Data server...")
            try:
                self.mcp_manager.start_server("market_data")
                market_client = MarketDataClient()
                logger.info("Market Data server started successfully")
            except Exception as e:
                result.mark_failed(
                    e,
                    "Market Data server startup failed",
                    f"Server startup error: {str(e)}"
                )
                self.results["MARKET_DATA"] = result
                return
            
            # Test stock price retrieval
            try:
                logger.info("Testing stock price retrieval...")
                prices = market_client.get_stock_prices("AAPL", "2024-01-01", "2024-01-31")
                logger.info(f"Retrieved {len(prices)} price records")
                
                if prices:
                    result.mark_success(f"Retrieved {len(prices)} stock price records")
                else:
                    result.mark_no_data("No stock price data retrieved")
                    
            except Exception as e:
                result.mark_failed(
                    e,
                    "Market Data retrieval failed",
                    f"Price retrieval error: {str(e)}"
                )
                
        except Exception as e:
            result.mark_failed(e, "Market Data download test failed", f"General error: {str(e)}")
            
        self.results["MARKET_DATA"] = result
        
    def test_news_analysis_download(self):
        """Test News Analysis download with detailed error analysis."""
        result = DownloadTestResult("NEWS_ANALYSIS")
        
        try:
            logger.info("Testing News Analysis file downloads...")
            
            # Test server startup
            logger.info("Starting News Analysis server...")
            try:
                self.mcp_manager.start_server("news_analysis")
                news_client = NewsAnalysisClient()
                logger.info("News Analysis server started successfully")
            except Exception as e:
                result.mark_failed(
                    e,
                    "News Analysis server startup failed",
                    f"Server startup error: {str(e)}"
                )
                self.results["NEWS_ANALYSIS"] = result
                return
            
            # Test news search
            try:
                logger.info("Testing financial news search...")
                news = news_client.search_financial_news("Apple Inc", limit=5)
                logger.info(f"Found {len(news)} news articles")
                
                if news:
                    result.mark_success(f"Found {len(news)} financial news articles")
                else:
                    result.mark_no_data("No financial news found")
                    
            except Exception as e:
                result.mark_failed(
                    e,
                    "News Analysis search failed",
                    f"News search error: {str(e)}"
                )
                
        except Exception as e:
            result.mark_failed(e, "News Analysis download test failed", f"General error: {str(e)}")
            
        self.results["NEWS_ANALYSIS"] = result
        
    def test_fraud_detection_download(self):
        """Test Fraud Detection download with detailed error analysis."""
        result = DownloadTestResult("FRAUD_DETECTION")
        
        try:
            logger.info("Testing Fraud Detection file downloads...")
            
            # Test server startup
            logger.info("Starting Fraud Detection server...")
            try:
                self.mcp_manager.start_server("fraud_detection")
                fraud_client = FraudDetectionClient()
                logger.info("Fraud Detection server started successfully")
            except Exception as e:
                result.mark_failed(
                    e,
                    "Fraud Detection server startup failed",
                    f"Server startup error: {str(e)}"
                )
                self.results["FRAUD_DETECTION"] = result
                return
            
            # Test capabilities
            try:
                logger.info("Testing fraud detection capabilities...")
                capabilities = fraud_client.get_capabilities()
                logger.info(f"Fraud detection capabilities: {capabilities}")
                
                if capabilities:
                    result.mark_success(f"Fraud detection capabilities: {capabilities}")
                else:
                    result.mark_no_data("No fraud detection capabilities available")
                    
            except Exception as e:
                result.mark_failed(
                    e,
                    "Fraud Detection capabilities check failed",
                    f"Capabilities error: {str(e)}"
                )
                
        except Exception as e:
            result.mark_failed(e, "Fraud Detection download test failed", f"General error: {str(e)}")
            
        self.results["FRAUD_DETECTION"] = result
        
    def run_all_tests(self):
        """Run all download tests."""
        logger.info("=" * 80)
        logger.info("COMPREHENSIVE DOWNLOAD DEBUGGING TESTS")
        logger.info("=" * 80)
        
        self.setup_test_environment()
        
        try:
            # Run tests in order
            self.test_bulk_data_download()
            self.test_govinfo_download()
            self.test_sec_edgar_download()
            self.test_market_data_download()
            self.test_news_analysis_download()
            self.test_fraud_detection_download()
            
        finally:
            self.cleanup_test_environment()
            
        # Generate detailed report
        self.generate_detailed_report()
        
    def generate_detailed_report(self):
        """Generate a detailed test report."""
        logger.info("=" * 80)
        logger.info("DETAILED DOWNLOAD DEBUGGING RESULTS")
        logger.info("=" * 80)
        
        successful_sources = 0
        total_files = 0
        total_size = 0
        
        for source_name, result in self.results.items():
            logger.info(f"\n{source_name}:")
            logger.info(f"  Status: {result.status}")
            logger.info(f"  Message: {result.message}")
            
            if result.files_downloaded > 0:
                logger.info(f"  Files Downloaded: {result.files_downloaded}")
                logger.info(f"  Data Size: {result.data_size} bytes")
                total_files += result.files_downloaded
                total_size += result.data_size
                
            if result.error:
                logger.info(f"  Error: {result.error}")
                
            if result.detailed_errors:
                logger.info("  Detailed Errors:")
                for error in result.detailed_errors:
                    logger.info(f"    - {error}")
                    
            if result.status == "SUCCESS":
                successful_sources += 1
                
        logger.info("=" * 80)
        logger.info("OVERALL SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Total Files Downloaded: {total_files}")
        logger.info(f"Total Data Size: {total_size} bytes")
        logger.info(f"Successful Data Sources: {successful_sources}/{len(self.results)}")
        
        # Save detailed results to JSON
        results_file = "comprehensive_download_debug_results.json"
        with open(results_file, 'w') as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "total_sources": len(self.results),
                "successful_sources": successful_sources,
                "total_files": total_files,
                "total_size_bytes": total_size,
                "results": {
                    name: {
                        "status": result.status,
                        "message": result.message,
                        "error": str(result.error) if result.error else None,
                        "files_downloaded": result.files_downloaded,
                        "data_size": result.data_size,
                        "detailed_errors": result.detailed_errors
                    }
                    for name, result in self.results.items()
                }
            }, f, indent=2)
            
        logger.info(f"Detailed results saved to: {results_file}")
        
        return successful_sources, total_files, total_size

def main():
    """Main function to run comprehensive download debugging."""
    debugger = ComprehensiveDownloadDebugger()
    debugger.run_all_tests()

if __name__ == "__main__":
    main()