import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from textual.widgets import (
    Header,
    Footer,
    Button,
    Input,
    Static,
    DataTable,
    Log,
    ProgressBar,
    Label,
)
from textual.binding import Binding
from textual import work

from gov_analysis.db.database import SessionLocal
from gov_analysis.mcp.clients import CapitolTradesClient, FECClient
from gov_analysis.ingestion.services import (
    TransactionIngestionService,
    DonationIngestionService,
    DataSourceService,
    MemberIngestionService,
)
from gov_analysis.models.member import Member
from gov_analysis.models.transaction import StockTransaction
from gov_analysis.models.donation import Donation
from gov_analysis.db.vector_store import VectorStore


class DataType(str, Enum):
    TRADES = "trades"
    DONATIONS = "donations"
    MEMBERS = "members"
    DISCLOSURES = "disclosures"


class GovAnalysisTUI(App):
    CSS = """
    Screen {
        layout: grid;
        grid-size: 1 2;
    }
    
    #header-bar {
        height: 3;
        background: $primary;
        color: white;
        align: center middle;
    }
    
    #main-container {
        layout: grid;
        grid-size: 2 1;
    }
    
    #left-panel {
        width: 35%;
        border: solid $primary;
    }
    
    #right-panel {
        width: 65%;
        border: solid $secondary;
    }
    
    #action-bar {
        height: 5;
        background: $surface;
        padding: 1;
    }
    
    #search-container {
        height: 3;
        padding: 1;
    }
    
    #data-table {
        height: 1fr;
    }
    
    #message-log {
        height: 12;
        border: solid $accent;
        background: $surface-darken-1;
    }
    
    .action-btn {
        margin: 0 2;
    }
    
    Button:hover {
        background: $accent;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit", show=True),
        Binding("r", "refresh_data", "Refresh", show=True),
        Binding("s", "focus_search", "Search", show=True),
        Binding("1", "show_trades", "Trades", show=True),
        Binding("2", "show_donations", "Donations", show=True),
        Binding("3", "show_members", "Members", show=True),
        Binding("f", "sync_fec", "FEC Sync", show=True),
        Binding("c", "sync_capitol", "Capitol Sync", show=True),
    ]

    def __init__(self):
        super().__init__()
        self.current_data_type: DataType = DataType.MEMBERS
        self.search_results: List[Dict[str, Any]] = []
        self.messages: List[str] = []
        self.progress_value: float = 0.0

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)

        with Container(id="header-bar"):
            yield Static("🏛️ GovAnalysis - Congressional Data Platform", id="title")

        with Horizontal(id="main-container"):
            with Vertical(id="left-panel"):
                with Container(id="action-bar"):
                    yield (Button("Sync CapitolTrades", id="btn_capitol", variant="primary"),)
                    yield (Button("Sync FEC Donations", id="btn_fec", variant="success"),)
                    yield (Button("Build Knowledge Graph", id="btn_graph", variant="warning"),)
                    yield Button("Vectorize Data", id="btn_vector", variant="primary")

                with Container(id="search-container"):
                    yield Input(
                        placeholder="Search members, trades, donations...", id="search_input"
                    )
                    yield Button("Search", id="btn_search", variant="primary")

                with ScrollableContainer(id="message-log"):
                    yield Log(id="system_log")

            with Vertical(id="right-panel"):
                yield DataTable(id="data_table")

        yield Footer()

    def on_mount(self) -> None:
        self.log_message("GovAnalysis TUI Started")
        self.log_message("Loading members data...")
        self.load_members()
        self.setup_table()

    def setup_table(self) -> None:
        table = self.query_one("#data_table", DataTable)
        table.clear_columns()

        if self.current_data_type == DataType.MEMBERS:
            table.add_columns("ID", "Name", "Party", "Chamber", "State", "In Office")
        elif self.current_data_type == DataType.TRADES:
            table.add_columns("ID", "Member", "Ticker", "Type", "Amount", "Date", "Filed")
        elif self.current_data_type == DataType.DONATIONS:
            table.add_columns("ID", "Donor", "Recipient", "Amount", "Date", "Employer", "State")
        elif self.current_data_type == DataType.DISCLOSURES:
            table.add_columns("ID", "Member", "Year", "Type", "Filed Date")

    def log_message(self, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        full_message = f"[{timestamp}] {message}"
        self.messages.append(full_message)

        log = self.query_one("#system_log", Log)
        log.write_line(full_message)

    def load_members(self) -> None:
        db = SessionLocal()
        try:
            members = db.query(Member).limit(100).all()
            self.display_members(members)
            self.log_message(f"Loaded {len(members)} members")
        except Exception as e:
            self.log_message(f"Error loading members: {e}")
        finally:
            db.close()

    def display_members(self, members: List[Member]) -> None:
        table = self.query_one("#data_table", DataTable)
        table.clear()

        for m in members:
            table.add_row(
                str(m.id),
                f"{m.first_name} {m.last_name}",
                m.party.value if m.party else "N/A",
                m.chamber.value if m.chamber else "N/A",
                m.state,
                "Yes" if m.in_office else "No",
            )

    def display_trades(self, trades: List[StockTransaction]) -> None:
        table = self.query_one("#data_table", DataTable)
        table.clear()

        for t in trades:
            amount_str = (
                f"${t.amount_lower:,.0f}-{t.amount_upper:,.0f}" if t.amount_lower else "N/A"
            )
            table.add_row(
                str(t.id),
                f"Member #{t.member_id}",
                t.ticker or "N/A",
                t.transaction_type.value if t.transaction_type else "N/A",
                amount_str,
                t.transaction_date.isoformat() if t.transaction_date else "N/A",
                t.filed_date.isoformat() if t.filed_date else "N/A",
            )

    def display_donations(self, donations: List[Donation]) -> None:
        table = self.query_one("#data_table", DataTable)
        table.clear()

        for d in donations:
            amount_str = f"${d.amount:,.2f}" if d.amount else "N/A"
            table.add_row(
                str(d.id),
                d.donor_name or "Anonymous",
                d.recipient_name or f"Member #{d.member_id}",
                amount_str,
                d.donation_date.isoformat() if d.donation_date else "N/A",
                d.employer or "N/A",
                d.state or "N/A",
            )

    def action_show_trades(self) -> None:
        self.current_data_type = DataType.TRADES
        self.log_message("Showing stock trades...")

        db = SessionLocal()
        try:
            trades = db.query(StockTransaction).limit(100).all()
            self.display_trades(trades)
            self.log_message(f"Loaded {len(trades)} trades")
        except Exception as e:
            self.log_message(f"Error: {e}")
        finally:
            db.close()

    def action_show_donations(self) -> None:
        self.current_data_type = DataType.DONATIONS
        self.log_message("Showing donations...")

        db = SessionLocal()
        try:
            donations = db.query(Donation).limit(100).all()
            self.display_donations(donations)
            self.log_message(f"Loaded {len(donations)} donations")
        except Exception as e:
            self.log_message(f"Error: {e}")
        finally:
            db.close()

    def action_show_members(self) -> None:
        self.current_data_type = DataType.MEMBERS
        self.log_message("Showing members...")
        self.load_members()

    @work(exclusive=True)
    async def action_sync_capitol(self) -> None:
        self.log_message("Starting CapitolTrades sync...")

        try:
            async with CapitolTradesClient() as client:
                self.log_message("Fetching trades from CapitolTrades...")
                trades = await client.get_trades(days_back=90, limit=50)

                db = SessionLocal()
                try:
                    service = TransactionIngestionService(db)
                    count = service.sync_trades(trades)
                    self.log_message(f"Synced {count} trades successfully!")
                finally:
                    db.close()
        except Exception as e:
            self.log_message(f"Error syncing CapitolTrades: {e}")

    @work(exclusive=True)
    async def action_sync_fec(self) -> None:
        self.log_message("Starting FEC donation sync...")

        try:
            async with FECClient() as client:
                self.log_message("Fetching donations from FEC...")
                contributions = await client.get_contributions(limit=50)

                db = SessionLocal()
                try:
                    service = DonationIngestionService(db)
                    count = service.sync_donations(contributions)
                    self.log_message(f"Synced {count} donations successfully!")
                finally:
                    db.close()
        except Exception as e:
            self.log_message(f"Error syncing FEC: {e}")

    def action_build_graph(self) -> None:
        self.log_message("Building knowledge graph...")

        try:
            from gov_analysis.nlp.processor import KnowledgeGraph

            db = SessionLocal()
            try:
                kg = KnowledgeGraph(db)
                graph = kg.build_from_db()

                self.log_message(
                    f"Graph built: {graph.number_of_nodes()} nodes, {graph.number_of_edges()} edges"
                )

                elements = kg.export_to_cytoscape()
                import json
                from pathlib import Path

                Path("./data").mkdir(exist_ok=True)
                with open("./data/knowledge_graph.json", "w") as f:
                    json.dump(elements, f, indent=2)

                self.log_message("Knowledge graph exported!")
            finally:
                db.close()
        except Exception as e:
            self.log_message(f"Error building graph: {e}")

    def action_vectorize(self) -> None:
        self.log_message("Vectorizing data...")

        try:
            from gov_analysis.db.vector_store import VectorStore, DocumentChunker

            db = SessionLocal()
            try:
                store = VectorStore()
                chunker = DocumentChunker()

                trades = db.query(StockTransaction).limit(50).all()
                for t in trades:
                    data = {
                        "id": t.id,
                        "member_id": t.member_id,
                        "ticker": t.ticker,
                        "transaction_type": t.transaction_type.value
                        if t.transaction_type
                        else None,
                        "transaction_date": t.transaction_date.isoformat()
                        if t.transaction_date
                        else None,
                    }
                    docs = chunker.chunk_transaction(data)
                    store.add_documents(docs)

                self.log_message(f"Vectorized {len(trades)} trades")
            finally:
                db.close()
        except Exception as e:
            self.log_message(f"Error vectorizing: {e}")

    def action_refresh_data(self) -> None:
        if self.current_data_type == DataType.MEMBERS:
            self.load_members()
        elif self.current_data_type == DataType.TRADES:
            self.action_show_trades()
        elif self.current_data_type == DataType.DONATIONS:
            self.action_show_donations()

    def action_focus_search(self) -> None:
        self.query_one("#search_input", Input).focus()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id

        if button_id == "btn_capitol":
            await self.action_sync_capitol()
        elif button_id == "btn_fec":
            await self.action_sync_fec()
        elif button_id == "btn_graph":
            self.action_build_graph()
        elif button_id == "btn_vector":
            self.action_vectorize()
        elif button_id == "btn_search":
            await self.perform_search()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "search_input":
            await self.perform_search()

    @work(exclusive=True)
    async def perform_search(self) -> None:
        search_input = self.query_one("#search_input", Input)
        query = search_input.value.strip()

        if not query:
            self.log_message("Please enter a search query")
            return

        self.log_message(f"Searching for: {query}")

        db = SessionLocal()
        try:
            store = VectorStore()
            results = store.search(query, n_results=10)

            if results:
                self.log_message(f"Found {len(results)} vector search results")

                table = self.query_one("#data_table", DataTable)
                table.clear()

                for r in results:
                    meta = r.get("metadata", {})
                    table.add_row(
                        meta.get("document_id", "N/A"),
                        meta.get("document_type", "N/A"),
                        meta.get("entity_type", "N/A"),
                        r.get("text", "")[:50] + "...",
                        f"{r.get('distance', 0):.3f}",
                    )
            else:
                self.log_message("No vector results, trying database search...")

                query_lower = query.lower()

                members = (
                    db.query(Member)
                    .filter(
                        Member.first_name.ilike(f"%{query_lower}%")
                        | Member.last_name.ilike(f"%{query_lower}%")
                    )
                    .limit(10)
                    .all()
                )

                if members:
                    self.display_members(members)
                    self.log_message(f"Found {len(members)} members")
                else:
                    self.log_message("No results found")
        except Exception as e:
            self.log_message(f"Search error: {e}")
        finally:
            db.close()


if __name__ == "__main__":
    app = GovAnalysisTUI()
    app.run()
