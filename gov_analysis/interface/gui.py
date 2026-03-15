import customtkinter as ctk
from tkinter import StringVar, ttk
import threading
import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any
import traceback

from gov_analysis.db.database import SessionLocal
from gov_analysis.mcp.clients import CapitolTradesClient, FECClient
from gov_analysis.ingestion.services import (
    TransactionIngestionService,
    DonationIngestionService,
    MemberIngestionService,
)
from gov_analysis.models.member import Member
from gov_analysis.models.transaction import StockTransaction
from gov_analysis.models.donation import Donation
from gov_analysis.db.vector_store import VectorStore
from gov_analysis.nlp.processor import KnowledgeGraph


class GovAnalysisGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("GovAnalysis - Congressional Data Platform")
        self.geometry("1200x800")

        self.current_view = "members"
        self.search_results = []

        self.setup_ui()
        self.log_message("GovAnalysis GUI Started")
        self.load_members()

    def setup_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        title_label = ctk.CTkLabel(
            self.sidebar, text="🏛️ GovAnalysis", font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack(pady=20)

        subtitle = ctk.CTkLabel(
            self.sidebar, text="Congressional Data Platform", font=ctk.CTkFont(size=12)
        )
        subtitle.pack(pady=(0, 20))

        self.create_sidebar_buttons()

        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)

        self.setup_main_area()

        self.message_frame = ctk.CTkFrame(self, height=150)
        self.message_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 10))
        self.message_frame.grid_propagate(False)

        self.setup_message_area()

    def create_sidebar_buttons(self):
        buttons = [
            ("👥 Members", self.show_members),
            ("📈 Stock Trades", self.show_trades),
            ("💰 Donations", self.show_donations),
            ("📄 Disclosures", self.show_disclosures),
        ]

        for text, command in buttons:
            btn = ctk.CTkButton(
                self.sidebar, text=text, command=command, height=40, font=ctk.CTkFont(size=14)
            )
            btn.pack(pady=5, padx=20, fill="x")

        separator = ctk.CTkFrame(self.sidebar, height=2, fg_color="gray30")
        separator.pack(pady=15, padx=20, fill="x")

        sync_buttons = [
            ("🔄 Sync CapitolTrades", self.sync_capitol_trades),
            ("🔄 Sync FEC Donations", self.sync_fec_donations),
            ("🧠 Build Knowledge Graph", self.build_knowledge_graph),
            ("📊 Vectorize Data", self.vectorize_data),
        ]

        for text, command in sync_buttons:
            btn = ctk.CTkButton(
                self.sidebar,
                text=text,
                command=command,
                height=40,
                font=ctk.CTkFont(size=14),
                fg_color="transparent",
                border_width=2,
            )
            btn.pack(pady=5, padx=20, fill="x")

    def setup_main_area(self):
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=1)

        search_frame = ctk.CTkFrame(self.main_frame)
        search_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        search_frame.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="Search members, trades, donations...",
            height=40,
            font=ctk.CTkFont(size=14),
        )
        self.search_entry.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="ew")
        self.search_entry.bind("<Return>", lambda e: self.perform_search())

        search_btn = ctk.CTkButton(
            search_frame, text="🔍 Search", command=self.perform_search, width=100, height=40
        )
        search_btn.grid(row=0, column=1, padx=(5, 10), pady=10)

        self.view_label = ctk.CTkLabel(
            self.main_frame, text="Members", font=ctk.CTkFont(size=18, weight="bold")
        )
        self.view_label.grid(row=0, column=0, sticky="w", padx=10, pady=(30, 0))

        self.data_frame = ctk.CTkFrame(self.main_frame)
        self.data_frame.grid(row=1, column=0, sticky="nsew")
        self.data_frame.grid_columnconfigure(0, weight=1)
        self.data_frame.grid_rowconfigure(0, weight=1)

        columns = ("ID", "Name", "Party", "Chamber", "State", "In Office")
        self.tree = ttk.Treeview(
            self.data_frame, columns=columns, show="headings", selectmode="browse"
        )

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100)

        self.tree.column("Name", width=200)

        scrollbar = ctk.CTkScrollbar(self.data_frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        scrollbar.grid(row=0, column=1, sticky="ns", pady=5)

        self.progress_bar = ctk.CTkProgressBar(self.main_frame, mode="indeterminate")
        self.progress_bar.set(0)
        self.progress_bar.grid(row=2, column=0, sticky="ew", padx=10, pady=5)

    def setup_message_area(self):
        self.message_text = ctk.CTkTextbox(
            self.message_frame, wrap="word", font=ctk.CTkFont(size=11)
        )
        self.message_text.pack(fill="both", expand=True, padx=10, pady=10)

    def log_message(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        full_message = f"[{timestamp}] {message}\n"
        self.message_text.insert("end", full_message)
        self.message_text.see("end")

    def show_progress(self, show: bool = True):
        if show:
            self.progress_bar.start()
        else:
            self.progress_bar.stop()
            self.progress_bar.set(0)

    def clear_tree(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

    def populate_tree(self, rows: List[tuple]):
        self.clear_tree()
        for row in rows:
            self.tree.insert("", "end", values=row)

    def load_members(self):
        self.current_view = "members"
        self.view_label.configure(text="Members")

        db = SessionLocal()
        try:
            members = db.query(Member).limit(100).all()

            rows = []
            for m in members:
                rows.append(
                    (
                        str(m.id),
                        f"{m.first_name} {m.last_name}",
                        m.party.value if m.party else "N/A",
                        m.chamber.value if m.chamber else "N/A",
                        m.state,
                        "Yes" if m.in_office else "No",
                    )
                )

            self.populate_tree(rows)
            self.log_message(f"Loaded {len(members)} members")
        except Exception as e:
            self.log_message(f"Error loading members: {e}")
            traceback.print_exc()
        finally:
            db.close()

    def show_members(self):
        self.load_members()

    def show_trades(self):
        self.current_view = "trades"
        self.view_label.configure(text="Stock Trades")

        db = SessionLocal()
        try:
            trades = db.query(StockTransaction).limit(100).all()

            rows = []
            for t in trades:
                amount_str = (
                    f"${t.amount_lower:,.0f}-{t.amount_upper:,.0f}" if t.amount_lower else "N/A"
                )
                rows.append(
                    (
                        str(t.id),
                        f"Member #{t.member_id}",
                        t.ticker or "N/A",
                        t.transaction_type.value if t.transaction_type else "N/A",
                        amount_str,
                        t.transaction_date.isoformat() if t.transaction_date else "N/A",
                        t.filed_date.isoformat() if t.filed_date else "N/A",
                    )
                )

            columns = ("ID", "Member", "Ticker", "Type", "Amount", "Date", "Filed")
            self.tree["columns"] = columns
            for col in columns:
                self.tree.heading(col, text=col)
                self.tree.column(col, width=100)

            self.populate_tree(rows)
            self.log_message(f"Loaded {len(trades)} trades")
        except Exception as e:
            self.log_message(f"Error: {e}")
        finally:
            db.close()

    def show_donations(self):
        self.current_view = "donations"
        self.view_label.configure(text="Campaign Donations")

        db = SessionLocal()
        try:
            donations = db.query(Donation).limit(100).all()

            rows = []
            for d in donations:
                amount_str = f"${d.amount:,.2f}" if d.amount else "N/A"
                rows.append(
                    (
                        str(d.id),
                        d.donor_name or "Anonymous",
                        d.recipient_name or f"Member #{d.member_id}",
                        amount_str,
                        d.donation_date.isoformat() if d.donation_date else "N/A",
                        d.employer or "N/A",
                        d.state or "N/A",
                    )
                )

            columns = ("ID", "Donor", "Recipient", "Amount", "Date", "Employer", "State")
            self.tree["columns"] = columns
            for col in columns:
                self.tree.heading(col, text=col)
                self.tree.column(col, width=100)

            self.populate_tree(rows)
            self.log_message(f"Loaded {len(donations)} donations")
        except Exception as e:
            self.log_message(f"Error: {e}")
        finally:
            db.close()

    def show_disclosures(self):
        self.current_view = "disclosures"
        self.view_label.configure(text="Financial Disclosures")
        self.log_message("Disclosure view - implement with full data model")

    def perform_search(self):
        query = self.search_entry.get().strip()

        if not query:
            self.log_message("Please enter a search query")
            return

        self.log_message(f"Searching for: {query}")
        self.show_progress(True)

        thread = threading.Thread(target=self._search_worker, args=(query,))
        thread.daemon = True
        thread.start()

    def _search_worker(self, query: str):
        try:
            store = VectorStore()
            results = store.search(query, n_results=10)

            if results:
                self.log_message(f"Found {len(results)} vector search results")

                rows = []
                for r in results:
                    meta = r.get("metadata", {})
                    rows.append(
                        (
                            meta.get("document_id", "N/A"),
                            meta.get("document_type", "N/A"),
                            meta.get("entity_type", "N/A"),
                            r.get("text", "")[:50] + "...",
                            f"{r.get('distance', 0):.3f}",
                        )
                    )

                columns = ("ID", "Type", "Entity", "Content", "Distance")
                self.tree["columns"] = columns
                for col in columns:
                    self.tree.heading(col, text=col)
                    self.tree.column(col, width=100)

                self.after(0, lambda: self.populate_tree(rows))
            else:
                self.log_message("No vector results, trying database search...")

                db = SessionLocal()
                try:
                    query_lower = query.lower()

                    if self.current_view == "members":
                        members = (
                            db.query(Member)
                            .filter(
                                Member.first_name.ilike(f"%{query_lower}%")
                                | Member.last_name.ilike(f"%{query_lower}%")
                            )
                            .limit(20)
                            .all()
                        )

                        rows = []
                        for m in members:
                            rows.append(
                                (
                                    str(m.id),
                                    f"{m.first_name} {m.last_name}",
                                    m.party.value if m.party else "N/A",
                                    m.chamber.value if m.chamber else "N/A",
                                    m.state,
                                    "Yes" if m.in_office else "No",
                                )
                            )

                        self.after(0, lambda: self.populate_tree(rows))
                        self.log_message(f"Found {len(members)} members")
                    else:
                        self.log_message("No results found")
                finally:
                    db.close()
        except Exception as e:
            self.log_message(f"Search error: {e}")
            traceback.print_exc()
        finally:
            self.after(0, lambda: self.show_progress(False))

    def sync_capitol_trades(self):
        self.log_message("Starting CapitolTrades sync...")
        self.show_progress(True)

        thread = threading.Thread(target=self._sync_capitol_worker)
        thread.daemon = True
        thread.start()

    def _sync_capitol_worker(self):
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            async def fetch_and_save():
                async with CapitolTradesClient() as client:
                    trades = await client.get_trades(days_back=90, limit=50)

                    db = SessionLocal()
                    try:
                        service = TransactionIngestionService(db)
                        count = service.sync_trades(trades)
                        self.after(
                            0, lambda: self.log_message(f"Synced {count} trades successfully!")
                        )
                        self.after(0, self.show_trades)
                    finally:
                        db.close()

            loop.run_until_complete(fetch_and_save())
            loop.close()
        except Exception as e:
            self.after(0, lambda: self.log_message(f"Error: {e}"))
            traceback.print_exc()
        finally:
            self.after(0, lambda: self.show_progress(False))

    def sync_fec_donations(self):
        self.log_message("Starting FEC donation sync...")
        self.show_progress(True)

        thread = threading.Thread(target=self._sync_fec_worker)
        thread.daemon = True
        thread.start()

    def _sync_fec_worker(self):
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            async def fetch_and_save():
                async with FECClient() as client:
                    contributions = await client.get_contributions(limit=50)

                    db = SessionLocal()
                    try:
                        service = DonationIngestionService(db)
                        count = service.sync_donations(contributions)
                        self.after(
                            0, lambda: self.log_message(f"Synced {count} donations successfully!")
                        )
                        self.after(0, self.show_donations)
                    finally:
                        db.close()

            loop.run_until_complete(fetch_and_save())
            loop.close()
        except Exception as e:
            self.after(0, lambda: self.log_message(f"Error: {e}"))
            traceback.print_exc()
        finally:
            self.after(0, lambda: self.show_progress(False))

    def build_knowledge_graph(self):
        self.log_message("Building knowledge graph...")
        self.show_progress(True)

        thread = threading.Thread(target=self._graph_worker)
        thread.daemon = True
        thread.start()

    def _graph_worker(self):
        try:
            db = SessionLocal()
            try:
                kg = KnowledgeGraph(db)
                graph = kg.build_from_db()

                self.after(
                    0,
                    lambda: self.log_message(
                        f"Graph built: {graph.number_of_nodes()} nodes, {graph.number_of_edges()} edges"
                    ),
                )

                elements = kg.export_to_cytoscape()
                import json
                from pathlib import Path

                Path("./data").mkdir(exist_ok=True)
                with open("./data/knowledge_graph.json", "w") as f:
                    json.dump(elements, f, indent=2)

                self.after(
                    0,
                    lambda: self.log_message(
                        "Knowledge graph exported to data/knowledge_graph.json"
                    ),
                )
            finally:
                db.close()
        except Exception as e:
            self.after(0, lambda: self.log_message(f"Error: {e}"))
            traceback.print_exc()
        finally:
            self.after(0, lambda: self.show_progress(False))

    def vectorize_data(self):
        self.log_message("Vectorizing data...")
        self.show_progress(True)

        thread = threading.Thread(target=self._vectorize_worker)
        thread.daemon = True
        thread.start()

    def _vectorize_worker(self):
        try:
            from gov_analysis.db.vector_store import VectorStore, DocumentChunker

            db = SessionLocal()
            try:
                store = VectorStore()
                chunker = DocumentChunker()

                trades = db.query(StockTransaction).limit(50).all()
                count = 0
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
                    count += 1

                self.after(0, lambda: self.log_message(f"Vectorized {count} trades"))
            finally:
                db.close()
        except Exception as e:
            self.after(0, lambda: self.log_message(f"Error: {e}"))
            traceback.print_exc()
        finally:
            self.after(0, lambda: self.show_progress(False))


def run_gui():
    app = GovAnalysisGUI()
    app.mainloop()


if __name__ == "__main__":
    run_gui()
