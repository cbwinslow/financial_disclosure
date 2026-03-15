# MCP Server Usage Guide

This guide demonstrates how to access all data sources through the unified MCP server architecture.

## Quick Start

### 1. Start All MCP Servers

```python
from gov_analysis.mcp.manager import mcp_manager

# Start all servers with dependency management
results = await mcp_manager.start_all_servers()
print("Server startup results:", results)

# Check server status
for server_name, status in results.items():
    print(f"{server_name}: {'✓' if status else '✗'}")
```

### 2. Unified Data Access

```python
from gov_analysis.mcp.manager import mcp_manager

# Get unified data access interface
unified_access = mcp_manager.get_unified_data_access()

# Example: Comprehensive company analysis
company_analysis = await unified_access.get_company_analysis("AAPL", days_back=90)
print(f"Company info: {company_analysis['company_info']}")
print(f"Stock prices: {len(company_analysis['stock_prices'])} data points")
print(f"Insider transactions: {len(company_analysis['insider_transactions'])} transactions")
```

## Individual Server Usage

### GovInfo Server - Government Data

```python
from gov_analysis.mcp.manager import mcp_manager

# Single server context
async with mcp_manager.server_context("govinfo") as govinfo:
    # Search for bills
    results = await govinfo.search_govinfo("infrastructure", collection="BILLS")
    print(f"Found {len(results['results'])} bills")
    
    # Get bill details
    bill = await govinfo.get_bill_details("H.R. 1234")
    print(f"Bill: {bill.title}")
    
    # Analyze sponsorship patterns
    sponsorship = await govinfo.analyze_bill_sponsorship("Senator Smith")
    print(f"Total bills sponsored: {sponsorship['total_bills']}")
```

### SEC EDGAR Server - Financial Data

```python
async with mcp_manager.server_context("sec_edgar") as sec_server:
    # Get company information
    company = await sec_server.get_company_info("AAPL")
    print(f"Company: {company.name}")
    print(f"Industry: {company.industry}")
    
    # Get company filings
    filings = await sec_server.get_company_filings("AAPL", form_type="10-K")
    print(f"Found {len(filings)} 10-K filings")
    
    # Get insider transactions
    transactions = await sec_server.get_insider_transactions("AAPL", days_back=90)
    print(f"Found {len(transactions)} insider transactions")
```

### Market Data Server - Stock Prices

```python
async with mcp_manager.server_context("market_data") as market_server:
    # Get stock prices
    prices = await market_server.get_stock_prices("AAPL", days_back=30)
    print(f"Got {len(prices)} price data points")
    
    # Get market news
    news = await market_server.get_market_news("AAPL", days_back=7)
    print(f"Found {len(news)} news articles")
    
    # Calculate indicators
    indicators = await market_server.calculate_indicators("AAPL", period=14)
    print(f"RSI: {indicators['rsi']}")
```

### News Analysis Server - Sentiment

```python
async with mcp_manager.server_context("news_analysis") as news_server:
    # Search financial news
    news = await news_server.search_financial_news("Apple", days_back=7)
    print(f"Found {len(news)} news articles")
    
    # Analyze sentiment
    sentiment = await news_server.analyze_news_sentiment("AAPL", days_back=7)
    print(f"Sentiment score: {sentiment['overall_sentiment']}")
    
    # Extract entities
    entities = await news_server.extract_entities_from_news(news)
    print(f"Extracted {len(entities)} entities")
```

### Fraud Detection Server - Pattern Analysis

```python
async with mcp_manager.server_context("fraud_detection") as fraud_server:
    # Detect insider trading patterns
    alerts = await fraud_server.detect_insider_trading_patterns(123, days_back=90)
    print(f"Found {len(alerts)} potential insider trading alerts")
    
    # Perform risk assessment
    risk = await fraud_server.perform_comprehensive_risk_assessment(123, 365)
    print(f"Risk level: {risk.risk_level}")
    print(f"Risk score: {risk.risk_score}")
    
    # Detect systemic risks
    systemic = await fraud_server.detect_systemic_risks(365)
    print(f"High-risk politicians: {len(systemic['high_risk_politicians'])}")
```

### Bulk Data Server - Campaign Finance

```python
async with mcp_manager.server_context("bulk_data") as bulk_data:
    # Download campaign finance data
    files = await bulk_data.download_cycle_data("indiv", year=2024)
    print(f"Downloaded {len(files)} files")
    
    # Parse data in batches
    for batch in bulk_data.download_and_parse("indiv", year=2024, batch_size=1000):
        print(f"Processing batch of {len(batch)} contributions")
        # Process batch...
```

## Multi-Server Workflows

### 1. Insider Trading Detection

```python
async def detect_insider_trading(politician_id: int, stock_ticker: str):
    # Use multiple servers together
    async with mcp_manager.multi_server_context([
        "sec_edgar", "market_data", "fraud_detection"
    ]) as servers:
        sec_server = servers["sec_edgar"]
        market_server = servers["market_data"]
        fraud_detection = servers["fraud_detection"]
        
        # Get politician's trades
        insider_alerts = await fraud_detection.detect_insider_trading_patterns(
            politician_id, 90
        )
        
        # Get stock price data
        stock_data = await market_server.get_stock_prices(stock_ticker, days_back=90)
        
        # Get company filings
        company_filings = await sec_server.get_company_filings(stock_ticker, days_back=90)
        
        return {
            "insider_alerts": insider_alerts,
            "stock_correlation": correlate_trades_with_prices(insider_alerts, stock_data),
            "filing_timing": analyze_filing_timing(company_filings, insider_alerts)
        }
```

### 2. Comprehensive Politician Analysis

```python
async def comprehensive_politician_analysis(politician_id: int, politician_name: str):
    async with mcp_manager.multi_server_context([
        "govinfo", "sec_edgar", "fraud_detection", "market_data"
    ]) as servers:
        govinfo = servers["govinfo"]
        sec_server = servers["sec_edgar"]
        fraud_detection = servers["fraud_detection"]
        market_server = servers["market_data"]
        
        # Analyze legislative activity
        sponsorship = await govinfo.analyze_bill_sponsorship(politician_name)
        
        # Perform risk assessment
        risk_assessment = await fraud_detection.perform_comprehensive_risk_assessment(
            politician_id, 365
        )
        
        # Get financial correlations
        financial_data = await get_financial_correlations(politician_id, market_server)
        
        return {
            "legislative_activity": sponsorship,
            "risk_assessment": risk_assessment,
            "financial_correlations": financial_data,
            "overall_risk_score": calculate_overall_risk(sponsorship, risk_assessment, financial_data)
        }
```

### 3. Market Sentiment Analysis

```python
async def market_sentiment_analysis(ticker: str):
    async with mcp_manager.multi_server_context([
        "news_analysis", "market_data"
    ]) as servers:
        news_server = servers["news_analysis"]
        market_server = servers["market_data"]
        
        # Get news sentiment
        news_sentiment = await news_server.analyze_news_sentiment(ticker, days_back=30)
        
        # Get stock performance
        stock_performance = await market_server.get_stock_prices(ticker, days_back=30)
        
        # Correlate sentiment with performance
        correlation = correlate_sentiment_with_performance(
            news_sentiment, stock_performance
        )
        
        return {
            "news_sentiment": news_sentiment,
            "stock_performance": stock_performance,
            "sentiment_correlation": correlation
        }
```

## Unified Data Access Examples

### 1. Quick Government Data Search

```python
from gov_analysis.mcp.manager import search_government_data

# Search legislation
legislation = await search_government_data("infrastructure", "legislation")
print(f"Found {len(legislation.get('results', []))} bills")

# Search regulations
regulations = await search_government_data("environmental", "regulations")
print(f"Found {len(regulations.get('results', []))} regulations")
```

### 2. Quick Stock Analysis

```python
from gov_analysis.mcp.manager import analyze_stock_with_news

# Analyze stock with news sentiment
analysis = await analyze_stock_with_news("AAPL")
print(f"Stock data points: {len(analysis['stock_data'])}")
print(f"News sentiment: {analysis['news_sentiment']['overall_sentiment']}")
```

### 3. Quick Risk Assessment

```python
from gov_analysis.mcp.manager import politician_risk_check

# Quick risk check for a politician
risk = await politician_risk_check(123)
print(f"Risk level: {risk.risk_level}")
print(f"Risk score: {risk.risk_score}")
print(f"Recommendations: {risk.recommendations}")
```

## Advanced Usage Patterns

### 1. Batch Processing

```python
async def batch_politician_analysis(politician_ids: List[int]):
    """Analyze multiple politicians efficiently"""
    async with mcp_manager.multi_server_context([
        "fraud_detection", "govinfo"
    ]) as servers:
        fraud_detection = servers["fraud_detection"]
        govinfo = servers["govinfo"]
        
        results = {}
        
        # Process politicians in parallel
        tasks = []
        for politician_id in politician_ids:
            task = fraud_detection.perform_comprehensive_risk_assessment(
                politician_id, 365
            )
            tasks.append(task)
        
        # Wait for all tasks to complete
        risk_assessments = await asyncio.gather(*tasks)
        
        # Combine results
        for politician_id, risk in zip(politician_ids, risk_assessments):
            results[politician_id] = {
                "risk_level": risk.risk_level,
                "risk_score": risk.risk_score,
                "indicators": [i.indicator_type for i in risk.indicators]
            }
        
        return results
```

### 2. Real-time Monitoring

```python
async def real_time_monitoring(politician_ids: List[int], check_interval_hours: int = 24):
    """Monitor politicians for suspicious activity"""
    while True:
        async with mcp_manager.server_context("fraud_detection") as fraud_detection:
            for politician_id in politician_ids:
                risk = await fraud_detection.perform_comprehensive_risk_assessment(
                    politician_id, 30  # Last 30 days
                )
                
                if risk.risk_level in ["high", "critical"]:
                    # Send alert
                    send_alert(politician_id, risk)
        
        # Wait before next check
        await asyncio.sleep(check_interval_hours * 3600)
```

### 3. Data Pipeline Integration

```python
async def data_pipeline_integration():
    """Integrate with existing data pipelines"""
    async with mcp_manager.multi_server_context([
        "bulk_data", "fraud_detection", "news_analysis"
    ]) as servers:
        bulk_data = servers["bulk_data"]
        fraud_detection = servers["fraud_detection"]
        news_server = servers["news_analysis"]
        
        # Download latest data
        campaign_data = []
        for batch in bulk_data.download_and_parse("indiv", year=2024, max_records=50000):
            campaign_data.extend(batch)
        
        # Process through fraud detection
        anomalies = []
        for batch in chunk_list(campaign_data, 1000):
            batch_anomalies = await fraud_detection._detect_unusual_donation_patterns(batch)
            anomalies.extend(batch_anomalies)
        
        # Get relevant news
        news = await news_server.search_financial_news("campaign finance", days_back=7)
        
        # Combine and store results
        results = {
            "campaign_data": campaign_data,
            "anomalies": anomalies,
            "news": news,
            "timestamp": datetime.now().isoformat()
        }
        
        # Store in database or send to downstream systems
        store_results(results)
```

## Error Handling and Best Practices

### 1. Error Handling

```python
async def robust_data_access():
    try:
        async with mcp_manager.server_context("sec_edgar") as sec_server:
            company_info = await sec_server.get_company_info("AAPL")
            return company_info
    except Exception as e:
        logger.error(f"Failed to get company info: {e}")
        # Fallback to cached data or alternative source
        return get_cached_company_info("AAPL")
```

### 2. Resource Management

```python
async def efficient_resource_usage():
    # Use context managers for automatic cleanup
    async with mcp_manager.multi_server_context(["sec_edgar", "market_data"]) as servers:
        # Process data efficiently
        sec_server = servers["sec_edgar"]
        market_server = servers["market_data"]
        
        # Use streaming for large datasets
        for batch in market_server.get_stock_prices_streaming("AAPL", batch_size=1000):
            process_batch(batch)
```

### 3. Performance Optimization

```python
async def optimized_data_access():
    # Start servers once and reuse
    await mcp_manager.start_all_servers()
    
    try:
        # Use parallel requests where possible
        tasks = [
            mcp_manager.get_server("sec_edgar").get_company_info("AAPL"),
            mcp_manager.get_server("market_data").get_stock_prices("AAPL", 30),
            mcp_manager.get_server("news_analysis").analyze_news_sentiment("AAPL", 7)
        ]
        
        company_info, stock_prices, sentiment = await asyncio.gather(*tasks)
        
        return {
            "company_info": company_info,
            "stock_prices": stock_prices,
            "sentiment": sentiment
        }
    finally:
        # Clean shutdown
        await mcp_manager.stop_all_servers()
```

## Server Status and Monitoring

### 1. Check Server Status

```python
# Get status of all servers
server_status = mcp_manager.list_servers()
for name, info in server_status.items():
    print(f"{name}: {info.status.value}")

# Check specific server
status = mcp_manager.get_server_status("sec_edgar")
print(f"SEC EDGAR server status: {status}")
```

### 2. Monitor Server Health

```python
async def monitor_server_health():
    """Monitor server health and restart if needed"""
    while True:
        for server_name, info in mcp_manager.list_servers().items():
            if info.status == ServerStatus.ERROR:
                logger.warning(f"Server {server_name} is in error state, restarting...")
                await mcp_manager.stop_server(server_name)
                await mcp_manager.start_server(server_name)
        
        await asyncio.sleep(300)  # Check every 5 minutes
```

This unified MCP server architecture provides a consistent, scalable way to access all data sources while maintaining the modular, OOP design you requested. The system handles dependencies automatically and provides both simple convenience functions and advanced multi-server workflows.