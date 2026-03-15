#!/usr/bin/env python3
"""
Focused debugging test for FEC bulk data client.
This test directly tests the URL generation and connectivity.
"""

import os
import sys
import logging
from pathlib import Path

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from gov_analysis.mcp.bulk_data import FECBulkDataClient, BulkDataType

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def debug_bulk_data_client():
    """Debug FEC bulk data client URL generation and connectivity."""
    print("=" * 80)
    print("DEBUGGING FEC BULK DATA CLIENT")
    print("=" * 80)
    
    client = FECBulkDataClient()
    
    # Test URL generation for different cycles
    print("\n1. Testing URL generation...")
    test_cycles = [2024, 2022, 2020, 2018, 2016]
    
    for cycle in test_cycles:
        try:
            url = client._get_url_for_type(BulkDataType.INDIVIDUAL_CONTRIBUTIONS, cycle=cycle)
            print(f"  Cycle {cycle}: {url}")
        except Exception as e:
            print(f"  Cycle {cycle}: ERROR - {e}")
    
    # Test connectivity to a specific URL
    print("\n2. Testing URL connectivity...")
    test_url = "https://www.fec.gov/files/bulk-downloads/2024/indiv242.zip"
    print(f"  Testing: {test_url}")
    
    try:
        import requests
        response = requests.head(test_url, timeout=10, allow_redirects=True)
        print(f"  Status: {response.status_code}")
        if response.status_code == 200:
            print(f"  Content-Length: {response.headers.get('content-length', 'Unknown')}")
        else:
            print(f"  Headers: {dict(response.headers)}")
    except Exception as e:
        print(f"  Error: {e}")
    
    # Test cycle detection with detailed logging
    print("\n3. Testing cycle detection with detailed logging...")
    try:
        cycles = await client.get_available_cycles(BulkDataType.INDIVIDUAL_CONTRIBUTIONS)
        print(f"  Available cycles: {cycles}")
    except Exception as e:
        print(f"  Error: {e}")
        import traceback
        traceback.print_exc()
    
    # Test download for a specific cycle
    print("\n4. Testing download for cycle 2024...")
    try:
        files = await client.download_cycle_data(BulkDataType.INDIVIDUAL_CONTRIBUTIONS, 2024)
        print(f"  Downloaded {len(files)} files:")
        for file_path in files:
            print(f"    {file_path}")
    except Exception as e:
        print(f"  Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import asyncio
    asyncio.run(debug_bulk_data_client())