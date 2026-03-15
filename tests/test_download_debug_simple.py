#!/usr/bin/env python3
"""
Simple download debugging test focused on the actual issues.
This test directly tests the core download functionality without MCP dependencies.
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

from gov_analysis.mcp.bulk_data import FECBulkDataClient, BulkDataType

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_bulk_data_client():
    """Test FEC bulk data client directly."""
    print("=" * 80)
    print("TESTING FEC BULK DATA CLIENT")
    print("=" * 80)
    
    try:
        # Initialize bulk data client
        client = FECBulkDataClient()
        print("✓ Successfully initialized FECBulkDataClient")
        
        # Test cycle detection
        print("\nTesting cycle detection...")
        try:
            cycles = await client.get_available_cycles(BulkDataType.INDIVIDUAL_CONTRIBUTIONS)
            print(f"✓ Available cycles: {cycles}")
            
            if not cycles:
                print("✗ No cycles available")
                return False
                
        except Exception as e:
            print(f"✗ Cycle detection failed: {e}")
            return False
        
        # Test download for current cycle
        print(f"\nTesting download for cycle {cycles[0]}...")
        try:
            files = await client.download_cycle_data(BulkDataType.INDIVIDUAL_CONTRIBUTIONS, cycles[0])
            print(f"✓ Downloaded {len(files)} files")
            
            for file_path in files:
                if os.path.exists(file_path):
                    size = os.path.getsize(file_path)
                    print(f"  - {file_path.name}: {size:,} bytes")
                else:
                    print(f"  - {file_path.name}: File not found")
                    
        except Exception as e:
            print(f"✗ Download failed: {e}")
            return False
            
        return True
        
    except Exception as e:
        print(f"✗ Bulk data client test failed: {e}")
        return False

def test_mcp_server_startup():
    """Test MCP server startup issues."""
    print("\n" + "=" * 80)
    print("TESTING MCP SERVER STARTUP")
    print("=" * 80)
    
    try:
        from gov_analysis.mcp.manager import MCPManager
        manager = MCPManager()
        
        # Test each server
        servers_to_test = [
            "govinfo",
            "sec_edgar", 
            "market_data",
            "news_analysis",
            "fraud_detection"
        ]
        
        results = {}
        
        for server_name in servers_to_test:
            print(f"\nTesting {server_name} server...")
            try:
                manager.start_server(server_name)
                print(f"✓ {server_name} server started successfully")
                results[server_name] = "SUCCESS"
                
                # Stop server
                manager.stop_server(server_name)
                
            except Exception as e:
                print(f"✗ {server_name} server failed: {e}")
                results[server_name] = f"FAILED: {str(e)}"
                
        return results
        
    except Exception as e:
        print(f"✗ MCP manager test failed: {e}")
        return {"error": str(e)}

def test_api_connectivity():
    """Test API connectivity for external services."""
    print("\n" + "=" * 80)
    print("TESTING API CONNECTIVITY")
    print("=" * 80)
    
    results = {}
    
    # Test FEC API
    print("\nTesting FEC API...")
    try:
        from gov_analysis.mcp.clients import FECClient
        import asyncio
        
        async def test_fec():
            async with FECClient() as client:
                candidates = await client.search_candidates(name="Biden", limit=5)
                return len(candidates)
        
        count = asyncio.run(test_fec())
        print(f"✓ FEC API working - found {count} candidates")
        results["fec_api"] = "SUCCESS"
        
    except Exception as e:
        print(f"✗ FEC API failed: {e}")
        results["fec_api"] = f"FAILED: {str(e)}"
    
    # Test CapitolTrades API
    print("\nTesting CapitolTrades API...")
    try:
        from gov_analysis.mcp.clients import CapitolTradesClient
        import asyncio
        
        async def test_capitol():
            async with CapitolTradesClient() as client:
                trades = await client.get_recent_trades(days_back=7, limit=5)
                return len(trades)
        
        count = asyncio.run(test_capitol())
        print(f"✓ CapitolTrades API working - found {count} trades")
        results["capitol_trades"] = "SUCCESS"
        
    except Exception as e:
        print(f"✗ CapitolTrades API failed: {e}")
        results["capitol_trades"] = f"FAILED: {str(e)}"
    
    return results

async def main():
    """Main test function."""
    print("COMPREHENSIVE DOWNLOAD DEBUGGING")
    print("Testing all download workflows to identify specific issues")
    print()
    
    # Test 1: Bulk Data Client
    bulk_success = await test_bulk_data_client()
    
    # Test 2: MCP Server Startup
    server_results = test_mcp_server_startup()
    
    # Test 3: API Connectivity
    api_results = test_api_connectivity()
    
    # Generate summary
    print("\n" + "=" * 80)
    print("DEBUGGING SUMMARY")
    print("=" * 80)
    
    print(f"\nBulk Data Client: {'✓ PASS' if bulk_success else '✗ FAIL'}")
    
    print("\nMCP Server Startup:")
    for server, result in server_results.items():
        status = "✓" if result == "SUCCESS" else "✗"
        print(f"  {status} {server}: {result}")
    
    print("\nAPI Connectivity:")
    for api, result in api_results.items():
        status = "✓" if result == "SUCCESS" else "✗"
        print(f"  {status} {api}: {result}")
    
    # Save detailed results
    results = {
        "timestamp": datetime.now().isoformat(),
        "bulk_data_client": bulk_success,
        "mcp_servers": server_results,
        "api_connectivity": api_results
    }
    
    with open("download_debug_results.json", 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\nDetailed results saved to: download_debug_results.json")
    
    # Identify critical issues
    print("\n" + "=" * 80)
    print("CRITICAL ISSUES IDENTIFIED")
    print("=" * 80)
    
    issues = []
    
    if not bulk_success:
        issues.append("FEC Bulk Data Client - Cannot download bulk data files")
    
    for server, result in server_results.items():
        if result != "SUCCESS" and not result.startswith("error"):
            issues.append(f"MCP Server {server} - Server startup failed: {result}")
    
    for api, result in api_results.items():
        if result != "SUCCESS":
            issues.append(f"API {api} - External API connectivity failed: {result}")
    
    if issues:
        for i, issue in enumerate(issues, 1):
            print(f"{i}. {issue}")
    else:
        print("✓ No critical issues identified - all systems working")
    
    return len(issues) == 0

if __name__ == "__main__":
    import asyncio
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
