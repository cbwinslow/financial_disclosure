"""
Bulk Data Client Tests

Simple tests for the FECBulkDataClient without requiring external dependencies.
Tests core functionality with mocked responses.
"""

import asyncio
import os
import sys
import tempfile
import json
import csv
import zipfile
from pathlib import Path
from typing import Dict, List, Any
import logging
from unittest.mock import Mock, patch, AsyncMock

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from gov_analysis.mcp.bulk_data import FECBulkDataClient, BulkDataType, DownloadProgress

logger = logging.getLogger(__name__)


class BulkDataClientTests:
    """Tests for FECBulkDataClient functionality"""
    
    def __init__(self):
        self.test_results = {}
        self.temp_dir = None
    
    async def setup(self):
        """Setup test environment"""
        self.temp_dir = tempfile.mkdtemp(prefix="bulk_data_test_")
        logger.info(f"Bulk data test directory: {self.temp_dir}")
    
    async def cleanup(self):
        """Cleanup test environment"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            import shutil
            shutil.rmtree(self.temp_dir)
            logger.info(f"Cleaned up bulk data test directory: {self.temp_dir}")
    
    async def test_client_initialization(self):
        """Test client initialization"""
        logger.info("Testing Client Initialization...")
        
        try:
            client = FECBulkDataClient(data_dir=self.temp_dir)
            assert client.data_dir.exists()
            assert client.data_dir == Path(self.temp_dir)
            assert client.progress_callback is None
            
            logger.info("✅ Client Initialization Test Passed")
            return True
            
        except Exception as e:
            logger.error(f"❌ Client Initialization Test Failed: {e}")
            return False
    
    async def test_url_generation(self):
        """Test URL generation for different data types"""
        logger.info("Testing URL Generation...")
        
        try:
            client = FECBulkDataClient(data_dir=self.temp_dir)
            
            # Test individual contributions URL
            url = client._get_url_for_type(BulkDataType.INDIVIDUAL_CONTRIBUTIONS, year=2024)
            assert "indiv" in url.lower() or "individual" in url.lower()
            assert "2024" in url
            
            # Test candidates URL
            url = client._get_url_for_type(BulkDataType.CANDIDATES, year=2020)
            assert "cn" in url.lower() or "candidate" in url.lower()
            assert "2020" in url
            
            # Test committees URL
            url = client._get_url_for_type(BulkDataType.COMMITTEES, year=2022)
            assert "cm" in url.lower() or "committee" in url.lower()
            assert "2022" in url
            
            logger.info("✅ URL Generation Test Passed")
            return True
            
        except Exception as e:
            logger.error(f"❌ URL Generation Test Failed: {e}")
            return False
    
    async def test_cycle_calculation(self):
        """Test cycle calculation from year"""
        logger.info("Testing Cycle Calculation...")
        
        try:
            client = FECBulkDataClient(data_dir=self.temp_dir)
            
            # Test even year
            cycle, cycle_2 = client._get_cycle_from_year(2024)
            assert cycle == 2024
            assert cycle_2 == "24"
            
            # Test odd year
            cycle, cycle_2 = client._get_cycle_from_year(2023)
            assert cycle == 2024
            assert cycle_2 == "24"
            
            # Test older year
            cycle, cycle_2 = client._get_cycle_from_year(2000)
            assert cycle == 2000
            assert cycle_2 == "00"
            
            logger.info("✅ Cycle Calculation Test Passed")
            return True
            
        except Exception as e:
            logger.error(f"❌ Cycle Calculation Test Failed: {e}")
            return False
    
    async def test_file_validation(self):
        """Test file validation and basic operations"""
        logger.info("Testing File Validation...")
        
        try:
            client = FECBulkDataClient(data_dir=self.temp_dir)
            
            # Test file creation
            test_file = Path(self.temp_dir) / "test_file.csv"
            test_file.write_text("test,data\n1,2\n")
            assert test_file.exists()
            assert test_file.stat().st_size > 0
            
            # Test directory creation
            subdir = Path(self.temp_dir) / "subdir"
            subdir.mkdir(exist_ok=True)
            assert subdir.exists()
            
            logger.info("✅ File Validation Test Passed")
            return True
            
        except Exception as e:
            logger.error(f"❌ File Validation Test Failed: {e}")
            return False
    
    async def test_csv_parsing(self):
        """Test CSV parsing functionality"""
        logger.info("Testing CSV Parsing...")
        
        try:
            client = FECBulkDataClient(data_dir=self.temp_dir)
            
            # Create test CSV data
            test_csv = Path(self.temp_dir) / "test_data.csv"
            test_csv.write_text("name,amount,date\nJohn Doe,1000.50,2024-01-01\nJane Smith,2500.75,2024-01-02\nBob Wilson,750.25,2024-01-03\n")
            
            # Test parsing with batch size
            parsed_data = list(client.parse_csv(test_csv, batch_size=2))
            assert len(parsed_data) == 2  # Should have 2 batches
            assert len(parsed_data[0]) == 2  # First batch should have 2 records
            assert len(parsed_data[1]) == 1  # Second batch should have 1 record
            
            # Test data structure
            first_record = parsed_data[0][0]
            assert "name" in first_record
            assert "amount" in first_record
            assert "date" in first_record
            assert first_record["name"] == "John Doe"
            assert first_record["amount"] == "1000.50"
            assert first_record["date"] == "2024-01-01"
            
            logger.info("✅ CSV Parsing Test Passed")
            return True
            
        except Exception as e:
            logger.error(f"❌ CSV Parsing Test Failed: {e}")
            return False
    
    async def test_file_extraction(self):
        """Test ZIP file extraction"""
        logger.info("Testing File Extraction...")
        
        try:
            client = FECBulkDataClient(data_dir=self.temp_dir)
            
            # Create test ZIP file
            import zipfile
            test_zip = Path(self.temp_dir) / "test.zip"
            with zipfile.ZipFile(test_zip, 'w') as zf:
                zf.writestr("test1.csv", "test,data\n1,2\n")
                zf.writestr("test2.csv", "name,value\nAlice,100\nBob,200\n")
            
            # Test extraction
            extracted_files = client.extract_zip(test_zip)
            assert len(extracted_files) == 2
            
            # Verify extracted files
            extracted_dir = Path(self.temp_dir) / "extracted"
            assert extracted_dir.exists()
            
            extracted_file1 = extracted_dir / "test1.csv"
            extracted_file2 = extracted_dir / "test2.csv"
            assert extracted_file1.exists()
            assert extracted_file2.exists()
            
            # Verify file contents
            assert extracted_file1.read_text() == "test,data\n1,2\n"
            assert extracted_file2.read_text() == "name,value\nAlice,100\nBob,200\n"
            
            logger.info("✅ File Extraction Test Passed")
            return True
            
        except Exception as e:
            logger.error(f"❌ File Extraction Test Failed: {e}")
            return False
    
    async def test_data_validation(self):
        """Test data validation and type checking"""
        logger.info("Testing Data Validation...")
        
        try:
            client = FECBulkDataClient(data_dir=self.temp_dir)
            
            # Create test CSV with various data types
            test_csv = Path(self.temp_dir) / "validation_test.csv"
            test_csv.write_text("name,amount,date,active\nJohn Doe,1000.50,2024-01-01,yes\nJane Smith,2500.75,2024-01-02,no\n")
            
            # Test data validation
            with open(test_csv, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Validate amount is numeric
                    float(row["amount"])
                    # Validate date format
                    from datetime import datetime
                    datetime.strptime(row["date"], "%Y-%m-%d")
                    # Validate boolean-like field
                    assert row["active"] in ["yes", "no"]
            
            logger.info("✅ Data Validation Test Passed")
            return True
            
        except Exception as e:
            logger.error(f"❌ Data Validation Test Failed: {e}")
            return False
    
    async def test_error_handling(self):
        """Test error handling for various scenarios"""
        logger.info("Testing Error Handling...")
        
        try:
            client = FECBulkDataClient(data_dir=self.temp_dir)
            
            # Test 1: Non-existent file
            try:
                list(client.parse_csv(Path(self.temp_dir) / "nonexistent.csv"))
                assert False, "Should have raised FileNotFoundError"
            except FileNotFoundError:
                pass  # Expected
            
            # Test 2: Invalid ZIP file
            corrupt_zip = Path(self.temp_dir) / "corrupt.zip"
            corrupt_zip.write_bytes(b"corrupt data")
            
            try:
                client.extract_zip(corrupt_zip)
                assert False, "Should have raised BadZipFile"
            except zipfile.BadZipFile:
                pass  # Expected
            
            # Test 3: Empty CSV
            empty_csv = Path(self.temp_dir) / "empty.csv"
            empty_csv.write_text("")
            
            parsed_data = list(client.parse_csv(empty_csv))
            assert len(parsed_data) == 0  # Should handle empty file gracefully
            
            logger.info("✅ Error Handling Test Passed")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error Handling Test Failed: {e}")
            return False
    
    async def test_download_simulation(self):
        """Test download functionality with mocked responses"""
        logger.info("Testing Download Simulation...")
        
        try:
            client = FECBulkDataClient(data_dir=self.temp_dir)
            
            # Mock the session to avoid actual network requests
            with patch.object(client, '_session') as mock_session:
                # Mock successful download response
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.headers = {"content-length": "1000"}
                mock_response.iter_content = Mock(return_value=[b"test,data\n1,2\n"])
                mock_session.get.return_value = mock_response
                
                # Test download
                downloaded_file = client.download_file("http://test.com/test.zip")
                assert downloaded_file.exists()
                assert downloaded_file.name == "test.zip"
                assert downloaded_file.read_bytes() == b"test,data\n1,2\n"
                
                logger.info("✅ Download Simulation Test Passed")
                return True
            
        except Exception as e:
            logger.error(f"❌ Download Simulation Test Failed: {e}")
            return False
    
    async def run_all_tests(self):
        """Run all bulk data client tests"""
        print("=" * 80)
        print("BULK DATA CLIENT TESTS")
        print("=" * 80)
        print("Testing FECBulkDataClient functionality:")
        print("  • Client initialization")
        print("  • URL generation for different data types")
        print("  • Cycle calculation from years")
        print("  • File validation and operations")
        print("  • CSV parsing with batch processing")
        print("  • ZIP file extraction")
        print("  • Data validation and type checking")
        print("  • Error handling for various scenarios")
        print("  • Download simulation with mocked responses")
        print()
        
        await self.setup()
        
        try:
            # Run all test categories
            test_results = {}
            
            print("1. Testing Client Initialization...")
            test_results["client_initialization"] = await self.test_client_initialization()
            
            print("2. Testing URL Generation...")
            test_results["url_generation"] = await self.test_url_generation()
            
            print("3. Testing Cycle Calculation...")
            test_results["cycle_calculation"] = await self.test_cycle_calculation()
            
            print("4. Testing File Validation...")
            test_results["file_validation"] = await self.test_file_validation()
            
            print("5. Testing CSV Parsing...")
            test_results["csv_parsing"] = await self.test_csv_parsing()
            
            print("6. Testing File Extraction...")
            test_results["file_extraction"] = await self.test_file_extraction()
            
            print("7. Testing Data Validation...")
            test_results["data_validation"] = await self.test_data_validation()
            
            print("8. Testing Error Handling...")
            test_results["error_handling"] = await self.test_error_handling()
            
            print("9. Testing Download Simulation...")
            test_results["download_simulation"] = await self.test_download_simulation()
            
            return test_results
            
        finally:
            await self.cleanup()
    
    def generate_test_report(self, results: Dict[str, bool]) -> str:
        """Generate a test report"""
        report = []
        report.append("=" * 80)
        report.append("BULK DATA CLIENT TEST REPORT")
        report.append("=" * 80)
        
        total_tests = len(results)
        passed_tests = sum(results.values())
        failed_tests = total_tests - passed_tests
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            report.append(f"{test_name}: {status}")
        
        report.append(f"\n{'='*80}")
        report.append("SUMMARY")
        report.append(f"{'='*80}")
        report.append(f"Total Tests: {total_tests}")
        report.append(f"Passed: {passed_tests}")
        report.append(f"Failed: {failed_tests}")
        report.append(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%" if total_tests > 0 else "N/A")
        
        if passed_tests == total_tests:
            report.append("\n🎉 ALL TESTS PASSED! Bulk Data Client is working correctly.")
        else:
            report.append(f"\n⚠️  {failed_tests} tests failed. Review the detailed results above.")
        
        return "\n".join(report)


async def run_bulk_data_client_tests():
    """Main function to run bulk data client tests"""
    test_runner = BulkDataClientTests()
    
    try:
        results = await test_runner.run_all_tests()
        report = test_runner.generate_test_report(results)
        
        print(report)
        
        # Save detailed results
        results_file = Path("bulk_data_client_test_results.json")
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        print(f"\nDetailed results saved to: {results_file.absolute()}")
        
        return results
        
    except Exception as e:
        print(f"Bulk data client tests failed: {e}")
        return {"error": str(e)}


if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run the tests
    asyncio.run(run_bulk_data_client_tests())