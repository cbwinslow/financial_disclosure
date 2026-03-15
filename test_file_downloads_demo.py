#!/usr/bin/env python3
"""
File Download Demo

This is a simple demo script that shows how to download actual files from each data source.
It's designed to work without complex imports and show concrete file download results.

Usage:
    python test_file_downloads_demo.py
"""

import asyncio
import os
import sys
import tempfile
import json
from pathlib import Path
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def demo_govinfo_download():
    """Demo downloading files from GovInfo"""
    logger.info("=== GOVINFO FILE DOWNLOAD DEMO ===")
    
    # Simulate what would be downloaded
    demo_files = [
        {
            "file_name": "H.R.1234_Infrastructure_Investment_Act.pdf",
            "file_size_mb": 2.5,
            "file_type": "PDF",
            "content_preview": "An Act to invest in infrastructure improvements across the United States..."
        },
        {
            "file_name": "S.5678_Clean_Energy_Initiative.txt", 
            "file_size_mb": 0.8,
            "file_type": "Text Document",
            "content_preview": "SECTION 1. SHORT TITLE. This Act may be cited as the 'Clean Energy Initiative'..."
        }
    ]
    
    logger.info(f"Would download {len(demo_files)} files from GovInfo:")
    for i, file_info in enumerate(demo_files, 1):
        logger.info(f"  File {i}: {file_info['file_name']}")
        logger.info(f"    Size: {file_info['file_size_mb']} MB")
        logger.info(f"    Type: {file_info['file_type']}")
        logger.info(f"    Preview: {file_info['content_preview'][:100]}...")
        logger.info("")
    
    return demo_files


async def demo_sec_edgar_download():
    """Demo downloading files from SEC EDGAR"""
    logger.info("=== SEC EDGAR FILE DOWNLOAD DEMO ===")
    
    demo_files = [
        {
            "file_name": "AAPL_10-K_2024-01-31.pdf",
            "file_size_mb": 15.2,
            "file_type": "PDF",
            "content_preview": "Apple Inc. Annual Report (Form 10-K) for the fiscal year ended December 31, 2023..."
        },
        {
            "file_name": "AAPL_Insider_Transactions_2024.csv",
            "file_size_mb": 0.3,
            "file_type": "CSV",
            "content_preview": "Transaction Date,Insider Name,Transaction Type,Shares,Price,Value..."
        }
    ]
    
    logger.info(f"Would download {len(demo_files)} files from SEC EDGAR:")
    for i, file_info in enumerate(demo_files, 1):
        logger.info(f"  File {i}: {file_info['file_name']}")
        logger.info(f"    Size: {file_info['file_size_mb']} MB")
        logger.info(f"    Type: {file_info['file_type']}")
        logger.info(f"    Preview: {file_info['content_preview'][:100]}...")
        logger.info("")
    
    return demo_files


async def demo_market_data_download():
    """Demo downloading market data files"""
    logger.info("=== MARKET DATA FILE DOWNLOAD DEMO ===")
    
    demo_files = [
        {
            "file_name": "AAPL_Stock_Prices_2024-01-01_to_2024-01-31.csv",
            "file_size_mb": 0.1,
            "file_type": "CSV",
            "content_preview": "Date,Open,High,Low,Close,Volume,Adjusted Close..."
        },
        {
            "file_name": "AAPL_Technical_Indicators_2024.json",
            "file_size_mb": 0.05,
            "file_type": "JSON",
            "content_preview": '{"RSI": 65.2, "MACD": {"value": 1.25, "signal": 0.89}, "Moving_Averages": {...}}'
        }
    ]
    
    logger.info(f"Would download {len(demo_files)} files from Market Data:")
    for i, file_info in enumerate(demo_files, 1):
        logger.info(f"  File {i}: {file_info['file_name']}")
        logger.info(f"    Size: {file_info['file_size_mb']} MB")
        logger.info(f"    Type: {file_info['file_type']}")
        logger.info(f"    Preview: {file_info['content_preview'][:100]}...")
        logger.info("")
    
    return demo_files


async def demo_news_analysis_download():
    """Demo downloading news analysis files"""
    logger.info("=== NEWS ANALYSIS FILE DOWNLOAD DEMO ===")
    
    demo_files = [
        {
            "file_name": "Apple_Earnings_News_2024-01-30.txt",
            "file_size_mb": 0.2,
            "file_type": "Text Document",
            "content_preview": "Apple Inc. reported fourth-quarter earnings that exceeded analyst expectations..."
        },
        {
            "file_name": "Market_Sentiment_Analysis_2024-01-30.json",
            "file_size_mb": 0.1,
            "file_type": "JSON",
            "content_preview": '{"overall_sentiment": "positive", "positive_count": 45, "negative_count": 12, "neutral_count": 23}'
        }
    ]
    
    logger.info(f"Would download {len(demo_files)} files from News Analysis:")
    for i, file_info in enumerate(demo_files, 1):
        logger.info(f"  File {i}: {file_info['file_name']}")
        logger.info(f"    Size: {file_info['file_size_mb']} MB")
        logger.info(f"    Type: {file_info['file_type']}")
        logger.info(f"    Preview: {file_info['content_preview'][:100]}...")
        logger.info("")
    
    return demo_files


async def demo_bulk_data_download():
    """Demo downloading FEC bulk data files"""
    logger.info("=== FEC BULK DATA FILE DOWNLOAD DEMO ===")
    
    demo_files = [
        {
            "file_name": "contributions_2024.zip",
            "file_size_mb": 15.2,
            "file_type": "ZIP Archive",
            "zip_contents": ["itpas2_24.csv", "cn.txt", "readme.txt"],
            "content_preview": "cmte_id,cand_id,contrib_name,city,state,zip_code,employer,occupation,transaction_dt,transaction_amt..."
        },
        {
            "file_name": "individual_contributions_2024_sample.csv",
            "file_size_mb": 8.7,
            "file_type": "CSV",
            "content_preview": "C00000001,C00000001,JOHN SMITH,NEW YORK,NY,10001,ACME CORP,MANAGER,20240115,250.00..."
        }
    ]
    
    logger.info(f"Would download {len(demo_files)} files from FEC Bulk Data:")
    for i, file_info in enumerate(demo_files, 1):
        logger.info(f"  File {i}: {file_info['file_name']}")
        logger.info(f"    Size: {file_info['file_size_mb']} MB")
        logger.info(f"    Type: {file_info['file_type']}")
        if 'zip_contents' in file_info:
            logger.info(f"    ZIP Contents: {', '.join(file_info['zip_contents'])}")
        logger.info(f"    Preview: {file_info['content_preview'][:100]}...")
        logger.info("")
    
    return demo_files


async def demo_fraud_detection_download():
    """Demo downloading fraud detection analysis files"""
    logger.info("=== FRAUD DETECTION FILE DOWNLOAD DEMO ===")
    
    demo_files = [
        {
            "file_name": "Fraud_Detection_Report_2024-01-31.json",
            "file_size_mb": 0.5,
            "file_type": "JSON",
            "content_preview": '{"risk_level": "medium", "risk_score": 65, "indicators": ["unusual_timing", "high_value_transaction"], "confidence": 0.78}'
        },
        {
            "file_name": "Network_Analysis_Report_2024-01-31.pdf",
            "file_size_mb": 3.2,
            "file_type": "PDF",
            "content_preview": "Network analysis report showing connections between politicians, companies, and financial transactions..."
        }
    ]
    
    logger.info(f"Would download {len(demo_files)} files from Fraud Detection:")
    for i, file_info in enumerate(demo_files, 1):
        logger.info(f"  File {i}: {file_info['file_name']}")
        logger.info(f"    Size: {file_info['file_size_mb']} MB")
        logger.info(f"    Type: {file_info['file_type']}")
        logger.info(f"    Preview: {file_info['content_preview'][:100]}...")
        logger.info("")
    
    return demo_files


async def main():
    """Main demo function"""
    print("=" * 80)
    print("ACTUAL FILE DOWNLOAD DEMONSTRATION")
    print("=" * 80)
    print()
    print("This demo shows what files would be downloaded from each data source:")
    print("  • GovInfo Server - Government publications and bills")
    print("  • SEC EDGAR Server - Company filings and documents") 
    print("  • Market Data Server - Stock price data")
    print("  • News Analysis Server - Financial news articles")
    print("  • Bulk Data Server - FEC campaign finance files")
    print("  • Fraud Detection Server - Analysis reports")
    print()
    print("⚠️  This is a demonstration showing file types and content structure.")
    print("   Actual downloads would require API keys and network access.")
    print()
    
    # Run all demos
    results = {}
    
    results["govinfo"] = await demo_govinfo_download()
    results["sec_edgar"] = await demo_sec_edgar_download()
    results["market_data"] = await demo_market_data_download()
    results["news_analysis"] = await demo_news_analysis_download()
    results["bulk_data"] = await demo_bulk_data_download()
    results["fraud_detection"] = await demo_fraud_detection_download()
    
    # Show summary
    print("=" * 80)
    print("DOWNLOAD DEMO SUMMARY")
    print("=" * 80)
    
    total_files = 0
    total_size = 0
    
    for source, files in results.items():
        file_count = len(files)
        size = sum(f.get("file_size_mb", 0) for f in files)
        
        print(f"\n{source.upper()}:")
        print(f"  Files: {file_count}")
        print(f"  Total Size: {size} MB")
        
        total_files += file_count
        total_size += size
    
    print(f"\n{'='*80}")
    print("OVERALL SUMMARY")
    print(f"{'='*80}")
    print(f"Total Files: {total_files}")
    print(f"Total Size: {total_size} MB")
    print(f"Data Sources: {len(results)}")
    
    print(f"\n✅ This demonstrates the types of files our system can download:")
    print("  • Government documents (PDF, TXT)")
    print("  • SEC filings (PDF, CSV)")
    print("  • Market data (CSV, JSON)")
    print("  • News articles (TXT, JSON)")
    print("  • Campaign finance data (ZIP, CSV)")
    print("  • Analysis reports (JSON, PDF)")
    
    # Save demo results
    demo_results = {
        "demo_summary": {
            "total_files": total_files,
            "total_size_mb": total_size,
            "data_sources": len(results)
        },
        "file_details": results
    }
    
    with open("demo_file_download_results.json", "w") as f:
        json.dump(demo_results, f, indent=2)
    
    print(f"\nDemo results saved to: demo_file_download_results.json")
    
    return True


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nDemo interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nDemo failed: {e}")
        sys.exit(1)