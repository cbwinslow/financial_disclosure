#!/usr/bin/env python3
"""
Actual File Download Test Runner

This script runs tests that actually download files from each data source
and shows what files were downloaded, their sizes, and content previews.
This provides concrete proof that our data access capabilities are working.

Usage:
    python scripts/test_actual_downloads.py
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from tests.test_actual_file_downloads import run_actual_file_download_tests


async def main():
    """Main test runner for actual file downloads"""
    print("=" * 80)
    print("ACTUAL FILE DOWNLOAD VERIFICATION")
    print("=" * 80)
    print()
    print("This test downloads ACTUAL files from each data source:")
    print("  • GovInfo Server - Government publications and bills")
    print("  • SEC EDGAR Server - Company filings and documents")
    print("  • Market Data Server - Stock price data")
    print("  • News Analysis Server - Financial news articles")
    print("  • Bulk Data Server - FEC campaign finance files")
    print("  • Fraud Detection Server - Analysis reports")
    print()
    print("For each source, we will show:")
    print("  • File names and paths")
    print("  • File sizes")
    print("  • Content previews")
    print("  • Download status")
    print()
    print("⚠️  This test will download actual files to temporary directories.")
    print("   Files will be automatically cleaned up after the test.")
    print()
    
    input("Press Enter to start the file download tests...")
    
    try:
        # Run the actual file download tests
        results = await run_actual_file_download_tests()
        
        # Display final summary
        print("\n" + "=" * 80)
        print("FILE DOWNLOAD TEST SUMMARY")
        print("=" * 80)
        
        successful_sources = 0
        total_files = 0
        total_size = 0
        
        for source, result in results.items():
            if isinstance(result, dict) and "status" in result:
                status = result.get("status", "unknown")
                message = result.get("message", "No message")
                
                print(f"\n{source.upper()}:")
                print(f"  Status: {status.upper()}")
                print(f"  Message: {message}")
                
                if status == "success":
                    successful_sources += 1
                    files = result.get("files", [])
                    file_count = len(files)
                    total_files += file_count
                    
                    if source == "bulk_data":
                        size = result.get("total_size_mb", 0)
                        total_size += size
                        print(f"  Files: {file_count}")
                        print(f"  Total Size: {size} MB")
                    else:
                        print(f"  Files: {file_count}")
                
                elif status == "failed":
                    error = result.get("error", "Unknown error")
                    print(f"  Error: {error}")
        
        print(f"\n{'='*80}")
        print("OVERALL RESULTS")
        print(f"{'='*80}")
        print(f"Data Sources Tested: {len(results)}")
        print(f"Successful Downloads: {successful_sources}")
        print(f"Total Files Downloaded: {total_files}")
        print(f"Total Data Size: {total_size} MB")
        
        if successful_sources == len(results):
            print("\n🎉 ALL FILE DOWNLOADS SUCCESSFUL!")
            print("✅ All data sources are accessible and functional")
            print("✅ File downloads are working correctly")
            print("✅ Original data access capabilities maintained")
        else:
            print(f"\n⚠️  {len(results) - successful_sources} data source(s) had issues")
            print("Check the detailed output above for specific problems")
        
        print(f"\nDetailed results saved to: actual_file_download_results.json")
        
        return successful_sources == len(results)
        
    except Exception as e:
        print(f"\n❌ File download tests failed: {e}")
        print("\nThis could indicate:")
        print("  • Network connectivity issues")
        print("  • API key/authentication problems")
        print("  • Rate limiting or service availability")
        print("  • Configuration issues")
        print("  • Missing dependencies")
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