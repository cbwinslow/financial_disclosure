# Data Access Verification Guide

This guide explains how to verify that all data sources are accessible and functional in the GovAnalysis platform.

## Overview

The data access verification system ensures that:
- All MCP servers are accessible and responding
- API keys and authentication are working correctly
- File downloads and parsing are functional
- Data integrity and format validation is working
- Performance meets expected benchmarks

## Test Structure

### 1. **Comprehensive Test Suite** (`tests/test_data_source_access.py`)

A modular, compartmentalized test suite that includes:

#### **DataSourceTestSuite**
Tests individual MCP server connectivity and functionality:
- **GovInfo Server**: Government publications, bills, regulations
- **SEC EDGAR Server**: Company filings, insider transactions
- **Market Data Server**: Stock prices, market indicators
- **News Analysis Server**: Financial news, sentiment analysis
- **Bulk Data Server**: FEC campaign finance data downloads
- **Fraud Detection Server**: Pattern analysis capabilities
- **Unified Access**: Multi-server workflow coordination

#### **DataIntegrityTests**
Validates data formats and structure:
- **Bulk Data Format**: Validates FEC contribution record structure
- **API Response Format**: Ensures API responses follow expected schemas

#### **PerformanceTests**
Measures response times and download performance:
- **Bulk Download Performance**: Measures file download speeds
- **API Response Times**: Tests individual server response times

### 2. **Simple Test Runner** (`scripts/test_data_access.py`)

A standalone script for easy verification without complex test frameworks:
- Simple execution: `python scripts/test_data_access.py`
- Clear pass/fail reporting
- Detailed logging for troubleshooting
- Exit codes for automation integration

## Running the Tests

### Option 1: Simple Test Runner (Recommended)
```bash
# Navigate to project root
cd /path/to/financial_disclosure

# Run simple verification
python scripts/test_data_access.py
```

### Option 2: Full Test Suite
```bash
# Navigate to project root
cd /path/to/financial_disclosure

# Run with pytest (if available)
pytest tests/test_data_source_access.py -v

# Or run directly
python tests/test_data_source_access.py
```

### Option 3: Individual Test Components
```python
# Test specific data sources
from tests.test_data_source_access import DataSourceTestSuite

async def test_specific_source():
    suite = DataSourceTestSuite()
    await suite.setup()
    await suite.test_govinfo_access()  # Test just GovInfo
    await suite.cleanup()
```

## Test Coverage

### **API Connectivity Tests**
- ✅ **Authentication**: Verifies API keys and credentials
- ✅ **Rate Limiting**: Tests rate limit handling and retry logic
- ✅ **Error Handling**: Validates error response formats
- ✅ **Timeout Handling**: Tests timeout scenarios and recovery

### **File Download Tests**
- ✅ **FEC Bulk Data**: Downloads actual contribution files
- ✅ **File Parsing**: Validates CSV parsing and data extraction
- ✅ **Compression Handling**: Tests ZIP file extraction
- ✅ **Data Validation**: Ensures downloaded data meets format requirements

### **Data Processing Tests**
- ✅ **Entity Extraction**: Tests NLP pipeline functionality
- ✅ **Relationship Mapping**: Validates connection detection
- ✅ **Temporal Analysis**: Tests time-based data processing
- ✅ **Pattern Detection**: Validates anomaly detection algorithms

### **Multi-Server Workflow Tests**
- ✅ **Unified Access**: Tests coordinated multi-server operations
- ✅ **Dependency Management**: Validates server startup order
- ✅ **Error Propagation**: Tests error handling across server boundaries
- ✅ **Resource Management**: Validates context manager cleanup

## Expected Test Results

### **Successful Test Output**
```
===============================================================================
COMPREHENSIVE DATA SOURCE ACCESS TESTS
===============================================================================

GovInfo Server: SUCCESS - GovInfo server accessible
SEC EDGAR Server: SUCCESS - SEC EDGAR server accessible
Market Data Server: SUCCESS - Market Data server accessible
News Analysis Server: SUCCESS - News Analysis server accessible
Bulk Data Server: SUCCESS - FEC Bulk Data accessible
Fraud Detection Server: SUCCESS - Fraud Detection server accessible
Unified Access: SUCCESS - Unified data access working

SUMMARY:
  Total Tests: 7
  Successful: 7
  Failed: 0

🎉 ALL TESTS PASSED! All data sources are accessible.
✅ Original data access capabilities maintained
✅ MCP architecture working correctly
✅ File downloads and parsing functional
✅ API connectivity verified
```

### **Failed Test Output**
```
GovInfo Server: FAILED - GovInfo server access failed
SEC EDGAR Server: SUCCESS - SEC EDGAR server accessible
...

SUMMARY:
  Total Tests: 7
  Successful: 5
  Failed: 2

⚠️  Some tests failed. Check the detailed output above.
This may indicate:
  • Network connectivity issues
  • API key/authentication problems
  • Rate limiting or service availability
  • Configuration issues
```

## Troubleshooting

### **Common Issues and Solutions**

#### **1. Network Connectivity Issues**
```bash
# Check internet connectivity
ping api.govinfo.gov
ping data.sec.gov
ping api.polygon.io

# Check firewall settings
# Ensure outbound connections are allowed
```

#### **2. API Key Authentication Problems**
```bash
# Verify API keys are set in environment
echo $FEC_API_KEY
echo $POLYGON_API_KEY
echo $NEWS_API_KEY

# Check .env file exists and has correct values
cat .env
```

#### **3. Rate Limiting Issues**
```python
# Tests include built-in rate limiting handling
# If still hitting limits, consider:
# 1. Adding delays between requests
# 2. Using cached data for testing
# 3. Contacting API providers for higher limits
```

#### **4. Configuration Issues**
```bash
# Check configuration files
ls -la gov_analysis/config/
cat gov_analysis/config.py

# Verify MCP server configurations
ls -la gov_analysis/mcp/servers/
```

### **Debug Mode**

Enable detailed logging for troubleshooting:
```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Or set environment variable
export LOG_LEVEL=DEBUG
```

### **Individual Server Testing**

Test specific servers in isolation:
```python
from gov_analysis.mcp.manager import mcp_manager

async def test_individual_server():
    async with mcp_manager.server_context("govinfo") as govinfo:
        # Test specific functionality
        results = await govinfo.search_govinfo("test", collection="BILLS")
        print(f"Results: {len(results.get('results', []))}")
```

## Performance Benchmarks

### **Expected Performance Metrics**

#### **API Response Times**
- **GovInfo Server**: < 2 seconds
- **SEC EDGAR Server**: < 3 seconds
- **Market Data Server**: < 1 second
- **News Analysis Server**: < 2 seconds

#### **File Download Performance**
- **FEC Bulk Data**: 1000 records in < 30 seconds
- **ZIP File Extraction**: < 5 seconds
- **CSV Parsing**: 1000 records in < 10 seconds

#### **Multi-Server Workflows**
- **Unified Company Analysis**: < 10 seconds
- **Cross-Server Data Correlation**: < 15 seconds

### **Performance Testing**

Run performance tests specifically:
```python
from tests.test_data_source_access import PerformanceTests

async def run_performance_tests():
    perf_tests = PerformanceTests()
    results = await perf_tests.run_performance_tests()
    print(f"Performance results: {results}")
```

## Integration with CI/CD

### **GitHub Actions Example**
```yaml
name: Data Access Verification
on: [push, pull_request]

jobs:
  test-data-access:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.10
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run data access tests
        run: python scripts/test_data_access.py
        env:
          FEC_API_KEY: ${{ secrets.FEC_API_KEY }}
          POLYGON_API_KEY: ${{ secrets.POLYGON_API_KEY }}
          NEWS_API_KEY: ${{ secrets.NEWS_API_KEY }}
```

### **Docker Integration**
```dockerfile
# Add to Dockerfile
COPY scripts/test_data_access.py /app/scripts/
COPY tests/test_data_source_access.py /app/tests/

# Test in container
RUN python scripts/test_data_access.py
```

## Maintenance and Updates

### **Regular Verification Schedule**
- **Daily**: Automated CI/CD verification
- **Weekly**: Manual verification of all data sources
- **Monthly**: Performance benchmarking and optimization
- **Quarterly**: API key rotation and security review

### **Adding New Data Sources**
1. **Create new test method** in `DataSourceTestSuite`
2. **Add to test runner** in `run_all_tests()`
3. **Update documentation** with new test coverage
4. **Add performance benchmarks** for new source
5. **Update troubleshooting guide** with source-specific issues

### **Updating Test Parameters**
- **API endpoints**: Update if providers change URLs
- **Rate limits**: Adjust based on provider limits
- **Data formats**: Update validation for format changes
- **Performance targets**: Adjust based on infrastructure changes

## Conclusion

This comprehensive data access verification system ensures that:
- All original data access capabilities are maintained
- The new MCP architecture is working correctly
- File downloads and parsing are functional
- API connectivity is verified across all sources
- Performance meets expected benchmarks

The modular, compartmentalized design makes it easy to:
- Test individual components in isolation
- Add new data sources as they become available
- Troubleshoot specific issues quickly
- Integrate with automated testing and deployment pipelines