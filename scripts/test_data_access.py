#!/usr/bin/env python3
"""
Simple Data Access Test Runner

This script provides a simple way to test all data source access capabilities
without requiring pytest or complex test frameworks. It's designed to be
executed directly to verify that all MCP servers and data sources are working.

Usage:
    python scripts/test_data_access.py
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from tests.test_data_source_access import run_comprehensive_data_tests


async def main():
    """Main test runner"""
    print("=" * 80)
    print("GOVANALYSIS DATA SOURCE ACCESS VERIFICATION")
    print("=" * 80)
    print()
    print("This script tests all data source access capabilities:")
    print("  • GovInfo Server (government publications)")
    print("  • SEC EDGAR Server (company filings)")
    print("  • Market Data Server (stock prices)")
    print("  • News Analysis Server (financial news)")
    print("  • Bulk Data Server (FEC campaign finance)")
    print("  • Fraud Detection Server (pattern analysis)")
    print("  • Unified Data Access (multi-server workflows)")
    print()
    print("Testing connectivity, authentication, and data retrieval...")
    print()
    
    try:
        # Run comprehensive tests
        results = await run_comprehensive_data_tests()
        
        # Display final summary
        print("=" * 80)
        print("FINAL TEST SUMMARY")
        print("=" * 80)
        
        summary = results.get("summary", {})
        total_tests = summary.get("total_tests", 0)
        successful_tests = summary.get("successful_tests", 0)
        failed_tests = summary.get("failed_tests", 0)
        
        print(f"Total Tests: {total_tests}")
        print(f"Successful: {successful_tests}")
        print(f"Failed: {failed_tests}")
        
        if failed_tests == 0:
            print()
            print("🎉 ALL TESTS PASSED! All data sources are accessible.")
            print("✅ Original data access capabilities maintained")
            print("✅ MCP architecture working correctly")
            print("✅ File downloads and parsing functional")
            print("✅ API connectivity verified")
        else:
            print()
            print("⚠️  Some tests failed. Check the detailed output above.")
            print("This may indicate:")
            print("  • Network connectivity issues")
            print("  • API key/authentication problems")
            print("  • Rate limiting or service availability")
            print("  • Configuration issues")
        
        print()
        print("Detailed results saved to: test_results.json")
        print("Run with verbose logging for more details:")
        print("  python scripts/test_data_access.py")
        
        return failed_tests == 0
        
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        print()
        print("This could indicate:")
        print("  • Missing dependencies")
        print("  • Configuration issues")
        print("  • Import errors")
        print()
        print("Check the error message above for details.")
        return False


if __name__ == "__main__":
    # Set up basic logging
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run the tests
    success = asyncio.run(main())
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)