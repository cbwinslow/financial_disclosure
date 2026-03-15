import typer
from typing import Optional
from pathlib import Path
import asyncio

app = typer.Typer(help="GovAnalysis CLI - Congressional data analysis platform")


@app.command()
def init_db():
    """Initialize the database and run migrations"""
    from gov_analysis.db.database import init_db

    typer.echo("Initializing database...")
    init_db()
    typer.echo("Database initialized successfully!")


@app.command()
def sync_trades(
    days_back: int = typer.Option(90, help="Number of days to look back"),
    limit: int = typer.Option(100, help="Max trades to fetch"),
    ticker: Optional[str] = typer.Option(None, help="Filter by ticker symbol"),
    politician: Optional[str] = typer.Option(None, help="Filter by politician name"),
):
    """Sync stock trades from CapitolTrades"""
    from gov_analysis.db.database import SessionLocal
    from gov_analysis.mcp.clients import CapitolTradesClient
    from gov_analysis.ingestion.services import TransactionIngestionService, DataSourceService

    typer.echo(f"Fetching trades from CapitolTrades (last {days_back} days)...")

    async def run():
        async with CapitolTradesClient() as client:
            trades = await client.get_trades(
                days_back=days_back, limit=limit, ticker=ticker, politician=politician
            )

            db = SessionLocal()
            try:
                service = TransactionIngestionService(db)
                count = service.sync_trades(trades)

                source_service = DataSourceService(db)
                source_service.update_sync_status("capitol_trades", count)

                typer.echo(f"Synced {count} trades successfully!")
            finally:
                db.close()

    asyncio.run(run())


@app.command()
def sync_donations(
    limit: int = typer.Option(100, help="Max donations to fetch"),
    candidate_id: Optional[str] = typer.Option(None, help="Filter by candidate ID"),
    committee_id: Optional[str] = typer.Option(None, help="Filter by committee ID"),
):
    """Sync campaign donations from FEC"""
    from gov_analysis.db.database import SessionLocal
    from gov_analysis.mcp.clients import FECClient
    from gov_analysis.ingestion.services import DonationIngestionService, DataSourceService

    typer.echo(f"Fetching donations from FEC (max {limit})...")

    async def run():
        async with FECClient() as client:
            contributions = await client.get_contributions(
                limit=limit, candidate_id=candidate_id, committee_id=committee_id
            )

            db = SessionLocal()
            try:
                service = DonationIngestionService(db)
                count = service.sync_donations(contributions)

                source_service = DataSourceService(db)
                source_service.update_sync_status("fec_donations", count)

                typer.echo(f"Synced {count} donations successfully!")
            finally:
                db.close()

    asyncio.run(run())


@app.command()
def vectorize(
    entity_type: str = typer.Argument(..., help="Entity type: transaction, disclosure, donation"),
    batch_size: int = typer.Option(50, help="Batch size for processing"),
):
    """Vectorize data for semantic search"""
    from gov_analysis.db.database import SessionLocal
    from gov_analysis.db.vector_store import VectorStore, DocumentChunker
    from gov_analysis.models.transaction import StockTransaction
    from gov_analysis.models.disclosure import FinancialDisclosure
    from gov_analysis.models.donation import Donation

    typer.echo(f"Vectorizing {entity_type}...")

    db = SessionLocal()
    store = VectorStore()
    chunker = DocumentChunker()

    try:
        if entity_type == "transaction":
            items = db.query(StockTransaction).limit(batch_size).all()
            for item in items:
                data = {
                    "id": item.id,
                    "member_id": item.member_id,
                    "ticker": item.ticker,
                    "transaction_type": item.transaction_type.value
                    if item.transaction_type
                    else None,
                    "amount_estimated": float(item.amount_estimated)
                    if item.amount_estimated
                    else None,
                    "transaction_date": item.transaction_date.isoformat()
                    if item.transaction_date
                    else None,
                }
                docs = chunker.chunk_transaction(data)
                store.add_documents(docs)

        elif entity_type == "disclosure":
            items = db.query(FinancialDisclosure).limit(batch_size).all()
            for item in items:
                data = {
                    "id": item.id,
                    "member_id": item.member_id,
                    "filing_year": item.filing_year,
                    "filing_type": item.filing_type,
                    "raw_data": item.raw_data,
                }
                docs = chunker.chunk_disclosure(data)
                store.add_documents(docs)

        elif entity_type == "donation":
            items = db.query(Donation).limit(batch_size).all()
            for item in items:
                data = {
                    "id": item.id,
                    "member_id": item.member_id,
                    "amount": float(item.amount) if item.amount else None,
                    "donor_name": item.donor_name,
                    "recipient_name": item.recipient_name,
                    "donation_date": item.donation_date.isoformat() if item.donation_date else None,
                }
                docs = chunker.chunk_donation(data)
                store.add_documents(docs)

        typer.echo(f"Vectorized {len(items)} {entity_type} records!")
    finally:
        db.close()


@app.command()
def build_graph():
    """Build knowledge graph from database"""
    from gov_analysis.db.database import SessionLocal
    from gov_analysis.nlp.processor import KnowledgeGraph
    from gov_analysis.db.vector_store import VectorStore

    typer.echo("Building knowledge graph...")

    db = SessionLocal()
    try:
        kg = KnowledgeGraph(db)
        graph = kg.build_from_db()

        typer.echo(
            f"Graph built with {graph.number_of_nodes()} nodes and {graph.number_of_edges()} edges"
        )

        cy = kg.export_to_cytoscape()

        output_path = Path("./data/knowledge_graph.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        import json

        with open(output_path, "w") as f:
            json.dump(cy, f, indent=2)

        typer.echo(f"Graph exported to {output_path}")
    finally:
        db.close()


@app.command()
def search(
    query: str,
    n_results: int = typer.Option(10, help="Number of results"),
    doc_type: Optional[str] = typer.Option(None, help="Filter by document type"),
):
    """Semantic search across vectorized data"""
    from gov_analysis.db.vector_store import VectorStore

    store = VectorStore()

    filters = None
    if doc_type:
        filters = {"document_type": doc_type}

    results = store.search(query, n_results=n_results, filters=filters)

    typer.echo(f"Found {len(results)} results:\n")
    for i, r in enumerate(results, 1):
        typer.echo(f"{i}. {r.get('metadata', {}).get('document_type', 'unknown')}")
        typer.echo(f"   {r.get('text', '')[:200]}...")
        typer.echo(f"   Distance: {r.get('distance')}")
        typer.echo()


@app.command()
def analyze_member(
    member_id: int,
    analysis_type: str = typer.Option("all", help="Analysis type: trades, donations, network, all"),
):
    """Analyze a specific member"""
    from gov_analysis.db.database import SessionLocal
    from gov_analysis.models.member import Member
    from gov_analysis.models.transaction import StockTransaction
    from gov_analysis.models.donation import Donation
    from gov_analysis.nlp.processor import KnowledgeGraph

    db = SessionLocal()
    try:
        member = db.query(Member).filter(Member.id == member_id).first()
        if not member:
            typer.echo(f"Member with ID {member_id} not found")
            return

        typer.echo(f"\n=== Analysis for {member.first_name} {member.last_name} ===")
        typer.echo(f"Party: {member.party.value if member.party else 'N/A'}")
        typer.echo(f"Chamber: {member.chamber.value if member.chamber else 'N/A'}")
        typer.echo(f"State: {member.state}")

        if analysis_type in ("trades", "all"):
            trades = (
                db.query(StockTransaction).filter(StockTransaction.member_id == member_id).all()
            )
            typer.echo(f"\n=== Stock Trades ({len(trades)}) ===")

            ticker_counts = {}
            for t in trades:
                if t.ticker:
                    ticker_counts[t.ticker] = ticker_counts.get(t.ticker, 0) + 1

            for ticker, count in sorted(ticker_counts.items(), key=lambda x: -x[1])[:10]:
                typer.echo(f"  {ticker}: {count} trades")

        if analysis_type in ("donations", "all"):
            donations = db.query(Donation).filter(Donation.member_id == member_id).all()
            typer.echo(f"\n=== Donations ({len(donations)}) ===")

            total = sum(float(d.amount or 0) for d in donations)
            typer.echo(f"  Total received: ${total:,.2f}")

            donor_employers = {}
            for d in donations:
                if d.employer:
                    donor_employers[d.employer] = donor_employers.get(d.employer, 0) + 1

            for employer, count in sorted(donor_employers.items(), key=lambda x: -x[1])[:5]:
                typer.echo(f"  {employer}: {count} donations")

        if analysis_type in ("network", "all"):
            kg = KnowledgeGraph(db)
            graph = kg.build_from_db()
            influence = kg.analyze_influence(member_id)

            typer.echo(f"\n=== Network Analysis ===")
            typer.echo(f"  Connections (in-degree): {influence['in_degree']}")
            typer.echo(f"  Active connections (out-degree): {influence['out_degree']}")

            if influence["influencers"]:
                typer.echo(f"  Top influencers:")
                for inf in influence["influencers"][:5]:
                    typer.echo(f"    - {inf.get('node')}")

    finally:
        db.close()


@app.command()
def register_sources():
    """Register data sources in database"""
    from gov_analysis.db.database import SessionLocal
    from gov_analysis.ingestion.services import DataSourceService

    db = SessionLocal()
    try:
        service = DataSourceService(db)

        service.register_source(
            source_name="capitol_trades",
            source_type="stock_trades",
            api_endpoint="https://www.capitoltrades.com/api",
            api_key_env_var=None,
            config={"free": True},
        )

        service.register_source(
            source_name="fec_donations",
            source_type="campaign_finance",
            api_endpoint="https://api.open.fec.gov/v1",
            api_key_env_var="FEC_API_KEY",
            config={"requires_key": True},
        )

        typer.echo("Data sources registered successfully!")
    finally:
        db.close()


@app.command()
def list_bulk_data_types():
    """List all available FEC bulk data types"""
    from gov_analysis.mcp.bulk_data import FECBulkDataClient, BulkDataType

    client = FECBulkDataClient()

    typer.echo("Available FEC Bulk Data Types:\n")

    for dtype in BulkDataType:
        info = client.get_file_info(dtype)
        if info:
            typer.echo(f"  {dtype.value}: {info.description}")
            typer.echo(f"    Cycle years: {info.cycle_years}")
            typer.echo()


@app.command()
def download_bulk_data(
    data_type: str = typer.Argument(..., help="Data type to download (cn, cm, indiv, pas2, etc.)"),
    year: int = typer.Option(2024, help="Election cycle year"),
    force: bool = typer.Option(False, help="Force re-download even if exists"),
):
    """Download FEC bulk data files"""
    from gov_analysis.mcp.bulk_data import FECBulkDataClient, BulkDataType

    data_type_map = {
        "cn": BulkDataType.CANDIDATES,
        "candidate": BulkDataType.CANDIDATES,
        "cm": BulkDataType.COMMITTEES,
        "committee": BulkDataType.COMMITTEES,
        "indiv": BulkDataType.INDIVIDUAL_CONTRIBUTIONS,
        "individual": BulkDataType.INDIVIDUAL_CONTRIBUTIONS,
        "pas2": BulkDataType.COMMITTEE_CONTRIBUTIONS,
        "committee_contributions": BulkDataType.COMMITTEE_CONTRIBUTIONS,
        "oppexp": BulkDataType.OPERATING_EXPENDITURES,
        "operating": BulkDataType.OPERATING_EXPENDITURES,
        "ie": BulkDataType.INDEPENDENT_EXPENDITURES,
        "independent": BulkDataType.INDEPENDENT_EXPENDITURES,
        "candidate_summary": BulkDataType.CANDIDATE_SUMMARY,
        "committee_summary": BulkDataType.COMMITTEE_SUMMARY,
        "ccl": BulkDataType.CANDIDATE_COMMITTEE_LINKAGES,
        "linkages": BulkDataType.CANDIDATE_COMMITTEE_LINKAGES,
        "webl": BulkDataType.HOUSE_SENATE_CAMPAIGNS,
        "house_senate": BulkDataType.HOUSE_SENATE_CAMPAIGNS,
    }

    bulk_type = data_type_map.get(data_type.lower())
    if not bulk_type:
        typer.echo(f"Unknown data type: {data_type}")
        typer.echo(
            "Available types: cn, cm, indiv, pas2, oppexp, ie, candidate_summary, committee_summary, ccl, webl"
        )
        raise typer.Exit(1)

    client = FECBulkDataClient()

    typer.echo(f"Downloading {bulk_type.value} for {year} cycle...")

    try:
        files = client.download_cycle_data(bulk_type, year=year, force=force)

        for f in files:
            size_mb = f.stat().st_size / (1024 * 1024)
            typer.echo(f"  Downloaded: {f.name} ({size_mb:.2f} MB)")

        typer.echo(f"\nDownloaded {len(files)} file(s) successfully!")

    except Exception as e:
        typer.echo(f"Error: {e}")
        raise typer.Exit(1)


@app.command()
def parse_bulk_csv(
    file_path: str = typer.Argument(..., help="Path to CSV file"),
    limit: int = typer.Option(100, help="Max records to show"),
    batch_size: int = typer.Option(1000, help="Batch size for processing"),
):
    """Parse and preview a bulk CSV file"""
    from gov_analysis.mcp.bulk_data import FECBulkDataClient

    client = FECBulkDataClient()

    path = Path(file_path)
    if not path.exists():
        typer.echo(f"File not found: {file_path}")
        raise typer.Exit(1)

    typer.echo(f"Parsing {path.name}...\n")

    count = 0
    for batch in client.parse_csv(path, batch_size=batch_size, max_records=limit):
        for record in batch:
            count += 1
            typer.echo(f"Record {count}:")
            for key, value in list(record.items())[:5]:
                typer.echo(f"  {key}: {value}")
            typer.echo("---")

            if count >= limit:
                break

        if count >= limit:
            break

    typer.echo(f"\nTotal records shown: {count}")


@app.command()
def list_downloaded_files():
    """List all downloaded bulk data files"""
    from gov_analysis.mcp.bulk_data import FECBulkDataClient

    client = FECBulkDataClient()
    files = client.list_downloaded_files()

    if not files:
        typer.echo("No files downloaded yet.")
        typer.echo("Use: python -m gov_analysis.cli download-bulk-data <type>")
        return

    typer.echo(f"Downloaded Files ({len(files)}):\n")

    for f in files:
        size_mb = f["size"] / (1024 * 1024)
        typer.echo(f"  {f['name']}")
        typer.echo(f"    Size: {size_mb:.2f} MB")
        typer.echo(f"    Modified: {f['modified']}")
        typer.echo()


@app.command()
def sync_bulk_donations(
    year: int = typer.Option(2024, help="Election cycle year"),
    batch_size: int = typer.Option(1000, help="Records per batch"),
    limit: int = typer.Option(10000, help="Max records to process"),
):
    """Download and ingest bulk individual contributions"""
    from gov_analysis.mcp.bulk_data import FECBulkDataClient, BulkDataType
    from gov_analysis.db.database import SessionLocal
    from gov_analysis.ingestion.services import DonationIngestionService

    typer.echo(f"Downloading and ingesting individual contributions for {year}...")

    client = FECBulkDataClient()

    total_inserted = 0
    db = SessionLocal()
    service = DonationIngestionService(db)

    try:
        for batch in client.download_and_parse(
            BulkDataType.INDIVIDUAL_CONTRIBUTIONS,
            year=year,
            batch_size=batch_size,
            max_records=limit,
        ):
            try:
                count = service.sync_donations(batch)
                total_inserted += count
                typer.echo(f"Inserted batch of {count} records (total: {total_inserted})")
            except Exception as e:
                typer.echo(f"Error inserting batch: {e}")
                continue

        typer.echo(f"\nTotal records inserted: {total_inserted}")

    finally:
        db.close()


@app.command()
def cleanup_bulk_data(keep_extracted: bool = typer.Option(False, help="Keep extracted files")):
    """Clean up downloaded bulk data files"""
    from gov_analysis.mcp.bulk_data import FECBulkDataClient

    client = FECBulkDataClient()

    files = client.list_downloaded_files()

    if not files:
        typer.echo("No files to clean up.")
        return

    typer.echo(f"Deleting {len(files)} file(s)...")
    client.cleanup(keep_extracted=keep_extracted)
    typer.echo("Cleanup complete!")


if __name__ == "__main__":
    app()
