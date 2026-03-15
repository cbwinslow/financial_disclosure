"""
Comprehensive Data Source Access Tests

Tests all MCP servers and data sources to verify:
- API connectivity and authentication
- File downloads and parsing
- Data extraction and processing
- Error handling and resilience

This test suite ensures we maintain our original data access capabilities
while following the new MCP architecture.
"""

import pytest
import asyncio
import tempfile
import os
from pathlib import Path
from typing import Dict, Any, List
import json
import logging

from gov_analysis.mcp.manager import mcp_manager
from gov_analysis.mcp.bulk_data import FECBulkDataClient
from gov_analysis.config import settings

logger = logging.getLogger(__name__)


class DataSourceTestSuite:
    """Modular test suite for all data sources"""
    
    def __init__(self):
        self.test_results = {}
        self.temp_dir = None
    
    async def setup(self):
        """Setup test environment"""
        self.temp_dir = tempfile.mkdtemp(prefix="gov_analysis_test_")
        logger.info(f"Test directory created: {self.temp_dir}")
    
    async def cleanup(self):
        """Cleanup test environment"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            import shutil
            shutil.rmtree(self.temp_dir)
            logger.info(f"Test directory cleaned up: {self.temp_dir}")
    
    async def test_govinfo_access(self):
        """Test GovInfo server access and data retrieval"""
        logger.info("Testing GovInfo server access...")
        
        try:
            async with mcp_manager.server_context("govinfo") as govinfo:
                # Test search functionality
                search_results = await govinfo.search_govinfo(
                    query="infrastructure",
                    collection="BILLS",
                    page=1,
                    page_size=5
                )
                
                assert "results" in search_results
                assert len(search_results["results"]) > 0
                
                # Test bill details (if we have results)
                if search_results["results"]:
                    first_bill = search_results["results"][0]
                    if "billNumber" in first_bill:
                        bill_details = await govinfo.get_bill_details(first_bill["billNumber"])
                        assert bill_details is not None
                
                self.test_results["govinfo"] = {
                    "status": "success",
                    "search_results": len(search_results["results"]),
                    "message": "GovInfo server accessible"
                }
                
        except Exception as e:
            logger.error(f"GovInfo test failed: {e}")
            self.test_results["govinfo"] = {
                "status": "failed",
                "error": str(e),
                "message": "GovInfo server access failed"
            }
    
    async def test_sec_edgar_access(self):
        """Test SEC EDGAR server access and data retrieval"""
        logger.info("Testing SEC EDGAR server access...")
        
        try:
            async with mcp_manager.server_context("sec_edgar") as sec_server:
                # Test company information retrieval
                company_info = await sec_server.get_company_info("AAPL")
                
                assert company_info is not None
                assert hasattr(company_info, 'name')
                assert hasattr(company_info, 'ticker')
                
                # Test company filings
                filings = await sec_server.get_company_filings("AAPL", form_type="10-K", limit=2)
                
                assert isinstance(filings, list)
                assert len(filings) > 0
                
                # Test insider transactions
                insider_transactions = await sec_server.get_insider_transactions("AAPL", limit=5)
                
                assert isinstance(insider_transactions, list)
                
                self.test_results["sec_edgar"] = {
                    "status": "success",
                    "company_info": company_info.name,
                    "filings_count": len(filings),
                    "insider_transactions_count": len(insider_transactions),
                    "message": "SEC EDGAR server accessible"
                }
                
        except Exception as e:
            logger.error(f"SEC EDGAR test failed: {e}")
            self.test_results["sec_edgar"] = {
                "status": "failed",
                "error": str(e),
                "message": "SEC EDGAR server access failed"
            }
    
    async def test_market_data_access(self):
        """Test Market Data server access and data retrieval"""
        logger.info("Testing Market Data server access...")
        
        try:
            async with mcp_manager.server_context("market_data") as market_server:
                # Test stock price retrieval
                stock_prices = await market_server.get_stock_prices("AAPL", days_back=5)
                
                assert isinstance(stock_prices, list)
                assert len(stock_prices) > 0
                
                # Test market news
                market_news = await market_server.get_market_news("AAPL", days_back=3)
                
                assert isinstance(market_news, list)
                
                # Test technical indicators
                indicators = await market_server.calculate_indicators("AAPL", period=14)
                
                assert isinstance(indicators, dict)
                assert "rsi" in indicators
                
                self.test_results["market_data"] = {
                    "status": "success",
                    "stock_prices_count": len(stock_prices),
                    "news_count": len(market_news),
                    "indicators": list(indicators.keys()),
                    "message": "Market Data server accessible"
                }
                
        except Exception as e:
            logger.error(f"Market Data test failed: {e}")
            self.test_results["market_data"] = {
                "status": "failed",
                "error": str(e),
                "message": "Market Data server access failed"
            }
    
    async def test_news_analysis_access(self):
        """Test News Analysis server access and data retrieval"""
        logger.info("Testing News Analysis server access...")
        
        try:
            async with mcp_manager.server_context("news_analysis") as news_server:
                # Test financial news search
                news = await news_server.search_financial_news("Apple", days_back=3)
                
                assert isinstance(news, list)
                
                # Test sentiment analysis
                if news:
                    sentiment = await news_server.analyze_news_sentiment("AAPL", days_back=3)
                    
                    assert isinstance(sentiment, dict)
                    assert "overall_sentiment" in sentiment
                    assert "positive_count" in sentiment
                    assert "negative_count" in sentiment
                
                # Test entity extraction
                if news:
                    entities = await news_server.extract_entities_from_news(news)
                    
                    assert isinstance(entities, list)
                
                self.test_results["news_analysis"] = {
                    "status": "success",
                    "news_count": len(news),
                    "message": "News Analysis server accessible"
                }
                
        except Exception as e:
            logger.error(f"News Analysis test failed: {e}")
            self.test_results["news_analysis"] = {
                "status": "failed",
                "error": str(e),
                "message": "News Analysis server access failed"
            }
    
    async def test_bulk_data_download(self):
        """Test FEC Bulk Data download and processing"""
        logger.info("Testing FEC Bulk Data download...")
        
        try:
            # Test bulk data client directly
            bulk_client = FECBulkDataClient()
            
            # Test available cycles
            cycles = await bulk_client.get_available_cycles()
            
            assert isinstance(cycles, list)
            assert len(cycles) > 0
            
            # Test file download (use most recent cycle)
            latest_cycle = max(cycles)
            
            # Download a small sample file
            files = await bulk_client.download_cycle_data(
                data_type="indiv",
                year=latest_cycle,
                max_records=100  # Limit to avoid large downloads in tests
            )
            
            assert isinstance(files, list)
            assert len(files) > 0
            
            # Test file parsing
            parsed_data = []
            for batch in bulk_client.download_and_parse(
                data_type="indiv", 
                year=latest_cycle, 
                max_records=50
            ):
                parsed_data.extend(batch)
                if len(parsed_data) >= 10:  # Limit parsed data for testing
                    break
            
            assert len(parsed_data) > 0
            
            self.test_results["bulk_data"] = {
                "status": "success",
                "available_cycles": len(cycles),
                "downloaded_files": len(files),
                "parsed_records": len(parsed_data),
                "latest_cycle": latest_cycle,
                "message": "FEC Bulk Data accessible"
            }
            
        except Exception as e:
            logger.error(f"Bulk Data test failed: {e}")
            self.test_results["bulk_data"] = {
                "status": "failed",
                "error": str(e),
                "message": "FEC Bulk Data access failed"
            }
    
    async def test_fraud_detection_access(self):
        """Test Fraud Detection server access"""
        logger.info("Testing Fraud Detection server access...")
        
        try:
            async with mcp_manager.server_context("fraud_detection") as fraud_server:
                # Test server capabilities
                capabilities = await fraud_server.get_capabilities()
                
                assert capabilities is not None
                assert hasattr(capabilities, 'tools')
                assert len(capabilities.tools) > 0
                
                # Test health check
                health = await fraud_server.health_check()
                
                assert health is not None
                assert hasattr(health, 'status')
                
                self.test_results["fraud_detection"] = {
                    "status": "success",
                    "tools_count": len(capabilities.tools),
                    "health_status": health.status,
                    "message": "Fraud Detection server accessible"
                }
                
        except Exception as e:
            logger.error(f"Fraud Detection test failed: {e}")
            self.test_results["fraud_detection"] = {
                "status": "failed",
                "error": str(e),
                "message": "Fraud Detection server access failed"
            }
    
    async def test_unified_access(self):
        """Test unified data access through MCP manager"""
        logger.info("Testing unified data access...")
        
        try:
            unified_access = mcp_manager.get_unified_data_access()
            
            # Test company analysis (requires multiple servers)
            company_analysis = await unified_access.get_company_analysis("AAPL", days_back=7)
            
            assert isinstance(company_analysis, dict)
            assert "company_info" in company_analysis
            assert "stock_prices" in company_analysis
            assert "insider_transactions" in company_analysis
            
            self.test_results["unified_access"] = {
                "status": "success",
                "analysis_components": list(company_analysis.keys()),
                "message": "Unified data access working"
            }
            
        except Exception as e:
            logger.error(f"Unified Access test failed: {e}")
            self.test_results["unified_access"] = {
                "status": "failed",
                "error": str(e),
                "message": "Unified data access failed"
            }
    
    async def run_all_tests(self):
        """Run all data source access tests"""
        logger.info("Starting comprehensive data source access tests...")
        
        await self.setup()
        
        try:
            # Run individual tests
            await self.test_govinfo_access()
            await self.test_sec_edgar_access()
            await self.test_market_data_access()
            await self.test_news_analysis_access()
            await self.test_bulk_data_download()
            await self.test_fraud_detection_access()
            await self.test_unified_access()
            
        finally:
            await self.cleanup()
        
        return self.test_results


class DataIntegrityTests:
    """Tests for data integrity and format validation"""
    
    def __init__(self):
        self.integrity_results = {}
    
    async def test_data_formats(self):
        """Test that downloaded data follows expected formats"""
        logger.info("Testing data format integrity...")
        
        try:
            # Test bulk data format
            bulk_client = FECBulkDataClient()
            cycles = await bulk_client.get_available_cycles()
            
            if cycles:
                latest_cycle = max(cycles)
                
                # Download and validate a few records
                sample_records = []
                for batch in bulk_client.download_and_parse(
                    data_type="indiv", 
                    year=latest_cycle, 
                    max_records=5
                ):
                    sample_records.extend(batch)
                    break
                
                if sample_records:
                    # Validate record structure
                    record = sample_records[0]
                    
                    required_fields = ['contributor_name', 'amount', 'date']
                    for field in required_fields:
                        assert field in record, f"Missing required field: {field}"
                    
                    # Validate data types
                    assert isinstance(record['amount'], (int, float)), "Amount should be numeric"
                    assert isinstance(record['date'], str), "Date should be string"
                    assert isinstance(record['contributor_name'], str), "Name should be string"
                    
                    self.integrity_results["bulk_data_format"] = {
                        "status": "success",
                        "sample_record_fields": list(record.keys()),
                        "message": "Bulk data format validation passed"
                    }
                else:
                    self.integrity_results["bulk_data_format"] = {
                        "status": "warning",
                        "message": "No sample records available for validation"
                    }
            
        except Exception as e:
            logger.error(f"Data format test failed: {e}")
            self.integrity_results["bulk_data_format"] = {
                "status": "failed",
                "error": str(e),
                "message": "Data format validation failed"
            }
    
    async def test_api_response_formats(self):
        """Test that API responses follow expected formats"""
        logger.info("Testing API response format integrity...")
        
        try:
            async with mcp_manager.server_context("sec_edgar") as sec_server:
                company_info = await sec_server.get_company_info("AAPL")
                
                # Validate company info structure
                assert hasattr(company_info, 'name'), "Company info missing name"
                assert hasattr(company_info, 'ticker'), "Company info missing ticker"
                assert hasattr(company_info, 'industry'), "Company info missing industry"
                
                self.integrity_results["api_response_format"] = {
                    "status": "success",
                    "company_name": company_info.name,
                    "ticker": company_info.ticker,
                    "message": "API response format validation passed"
                }
                
        except Exception as e:
            logger.error(f"API response format test failed: {e}")
            self.integrity_results["api_response_format"] = {
                "status": "failed",
                "error": str(e),
                "message": "API response format validation failed"
            }
    
    async def run_integrity_tests(self):
        """Run all data integrity tests"""
        await self.test_data_formats()
        await self.test_api_response_formats()
        
        return self.integrity_results


class PerformanceTests:
    """Tests for performance and scalability"""
    
    def __init__(self):
        self.performance_results = {}
    
    async def test_download_performance(self):
        """Test download performance for bulk data"""
        logger.info("Testing bulk data download performance...")
        
        try:
            import time
            
            bulk_client = FECBulkDataClient()
            cycles = await bulk_client.get_available_cycles()
            
            if cycles:
                latest_cycle = max(cycles)
                
                start_time = time.time()
                
                # Download a reasonable amount of data
                files = await bulk_client.download_cycle_data(
                    data_type="indiv",
                    year=latest_cycle,
                    max_records=1000
                )
                
                download_time = time.time() - start_time
                
                self.performance_results["bulk_download"] = {
                    "status": "success",
                    "files_downloaded": len(files),
                    "download_time_seconds": round(download_time, 2),
                    "message": f"Bulk download completed in {download_time:.2f} seconds"
                }
                
        except Exception as e:
            logger.error(f"Bulk download performance test failed: {e}")
            self.performance_results["bulk_download"] = {
                "status": "failed",
                "error": str(e),
                "message": "Bulk download performance test failed"
            }
    
    async def test_api_response_times(self):
        """Test API response times"""
        logger.info("Testing API response times...")
        
        try:
            import time
            
            response_times = {}
            
            # Test SEC EDGAR response time
            start_time = time.time()
            async with mcp_manager.server_context("sec_edgar") as sec_server:
                await sec_server.get_company_info("AAPL")
            sec_time = time.time() - start_time
            response_times["sec_edgar"] = round(sec_time, 3)
            
            # Test Market Data response time
            start_time = time.time()
            async with mcp_manager.server_context("market_data") as market_server:
                await market_server.get_stock_prices("AAPL", days_back=1)
            market_time = time.time() - start_time
            response_times["market_data"] = round(market_time, 3)
            
            self.performance_results["api_response_times"] = {
                "status": "success",
                "response_times": response_times,
                "message": "API response time test completed"
            }
            
        except Exception as e:
            logger.error(f"API response time test failed: {e}")
            self.performance_results["api_response_times"] = {
                "status": "failed",
                "error": str(e),
                "message": "API response time test failed"
            }
    
    async def run_performance_tests(self):
        """Run all performance tests"""
        await self.test_download_performance()
        await self.test_api_response_times()
        
        return self.performance_results


async def run_comprehensive_data_tests():
    """Run all comprehensive data source tests"""
    logger.info("=" * 60)
    logger.info("COMPREHENSIVE DATA SOURCE ACCESS TESTS")
    logger.info("=" * 60)
    
    # Initialize test suites
    data_tests = DataSourceTestSuite()
    integrity_tests = DataIntegrityTests()
    performance_tests = PerformanceTests()
    
    # Run all tests
    access_results = await data_tests.run_all_tests()
    integrity_results = await integrity_tests.run_integrity_tests()
    performance_results = await performance_tests.run_performance_tests()
    
    # Compile final results
    final_results = {
        "access_tests": access_results,
        "integrity_tests": integrity_results,
        "performance_tests": performance_results,
        "summary": {
            "total_tests": len(access_results) + len(integrity_results) + len(performance_results),
            "successful_tests": sum(1 for r in access_results.values() if r["status"] == "success") +
                              sum(1 for r in integrity_results.values() if r["status"] == "success") +
                              sum(1 for r in performance_results.values() if r["status"] == "success"),
            "failed_tests": sum(1 for r in access_results.values() if r["status"] == "failed") +
                           sum(1 for r in integrity_results.values() if r["status"] == "failed") +
                           sum(1 for r in performance_results.values() if r["status"] == "failed")
        }
    }
    
    # Log results
    logger.info("=" * 60)
    logger.info("TEST RESULTS SUMMARY")
    logger.info("=" * 60)
    
    for category, results in final_results.items():
        if category == "summary":
            continue
        
        logger.info(f"\n{category.upper()}:")
        for test_name, result in results.items():
            status = result["status"]
            message = result["message"]
            logger.info(f"  {test_name}: {status.upper()} - {message}")
    
    logger.info(f"\nSUMMARY:")
    logger.info(f"  Total Tests: {final_results['summary']['total_tests']}")
    logger.info(f"  Successful: {final_results['summary']['successful_tests']}")
    logger.info(f"  Failed: {final_results['summary']['failed_tests']}")
    
    # Save results to file
    results_file = Path("test_results.json")
    with open(results_file, 'w') as f:
        json.dump(final_results, f, indent=2, default=str)
    
    logger.info(f"\nDetailed results saved to: {results_file.absolute()}")
    
    return final_results


if __name__ == "__main__":
    # Run tests if executed directly
    asyncio.run(run_comprehensive_data_tests())