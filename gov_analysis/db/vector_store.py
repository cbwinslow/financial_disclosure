import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
from datetime import datetime
import hashlib
import os

from gov_analysis.config import settings


class VectorStore:
    def __init__(self, collection_name: str = "gov_analysis"):
        self.client = chromadb.PersistentClient(
            path=settings.vector_db_path, settings=Settings(anonymized_telemetry=False)
        )
        self.collection_name = collection_name
        self.collection = self.client.get_or_create_collection(
            name=collection_name, metadata={"description": "Government analysis data vectors"}
        )

    def add_document(
        self,
        document_id: str,
        text: str,
        metadata: Dict[str, Any],
        embedding: Optional[List[float]] = None,
    ) -> None:
        doc_hash = hashlib.md5(f"{document_id}_{text[:100]}".encode()).hexdigest()

        self.collection.upsert(
            ids=[doc_hash],
            documents=[text],
            metadatas=[
                {
                    **metadata,
                    "document_id": document_id,
                    "created_at": datetime.utcnow().isoformat(),
                }
            ],
        )

    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        ids = []
        docs = []
        metas = []

        for doc in documents:
            doc_id = doc.get("id", "")
            text = doc.get("text", "")
            metadata = doc.get("metadata", {})

            doc_hash = hashlib.md5(f"{doc_id}_{text[:100]}".encode()).hexdigest()

            ids.append(doc_hash)
            docs.append(text)
            metas.append(
                {**metadata, "document_id": doc_id, "created_at": datetime.utcnow().isoformat()}
            )

        if ids:
            self.collection.upsert(ids=ids, documents=docs, metadatas=metas)

    def search(
        self, query: str, n_results: int = 10, filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        results = self.collection.query(query_texts=[query], n_results=n_results, where=filters)

        documents = []
        if results.get("documents"):
            for i, doc in enumerate(results["documents"][0]):
                documents.append(
                    {
                        "text": doc,
                        "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
                        "distance": results["distances"][0][i]
                        if results.get("distances")
                        else None,
                    }
                )

        return documents

    def search_by_entity(
        self, entity_type: str, entity_id: int, n_results: int = 10
    ) -> List[Dict[str, Any]]:
        return self.search(
            query="",
            n_results=n_results,
            filters={"entity_type": entity_type, "entity_id": str(entity_id)},
        )

    def get_by_document_type(
        self, document_type: str, n_results: int = 100
    ) -> List[Dict[str, Any]]:
        return self.search(query="", n_results=n_results, filters={"document_type": document_type})

    def delete_by_document_id(self, document_id: str) -> None:
        results = self.collection.get(where={"document_id": document_id})
        if results.get("ids"):
            self.collection.delete(ids=results["ids"])

    def clear_collection(self) -> None:
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name, metadata={"description": "Government analysis data vectors"}
        )

    def get_collection_info(self) -> Dict[str, Any]:
        return {
            "name": self.collection_name,
            "count": self.collection.count(),
            "metadata": self.collection.metadata,
        }


class DocumentChunker:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_text(self, text: str) -> List[str]:
        chunks = []
        start = 0

        while start < len(text):
            end = start + self.chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            start = end - self.chunk_overlap

        return chunks

    def chunk_transaction(self, transaction_data: dict) -> List[Dict[str, Any]]:
        text = self._format_transaction(transaction_data)
        chunks = self.chunk_text(text)

        documents = []
        for i, chunk in enumerate(chunks):
            documents.append(
                {
                    "id": f"{transaction_data.get('id', 'unknown')}_chunk_{i}",
                    "text": chunk,
                    "metadata": {
                        "document_type": "stock_transaction",
                        "entity_type": "transaction",
                        "entity_id": transaction_data.get("id"),
                        "ticker": transaction_data.get("ticker"),
                        "member_id": transaction_data.get("member_id"),
                        "chunk_index": i,
                    },
                }
            )

        return documents

    def chunk_disclosure(self, disclosure_data: dict) -> List[Dict[str, Any]]:
        text = self._format_disclosure(disclosure_data)
        chunks = self.chunk_text(text)

        documents = []
        for i, chunk in enumerate(chunks):
            documents.append(
                {
                    "id": f"{disclosure_data.get('id', 'unknown')}_chunk_{i}",
                    "text": chunk,
                    "metadata": {
                        "document_type": "financial_disclosure",
                        "entity_type": "disclosure",
                        "entity_id": disclosure_data.get("id"),
                        "member_id": disclosure_data.get("member_id"),
                        "filing_year": disclosure_data.get("filing_year"),
                        "chunk_index": i,
                    },
                }
            )

        return documents

    def chunk_donation(self, donation_data: dict) -> List[Dict[str, Any]]:
        text = self._format_donation(donation_data)
        chunks = self.chunk_text(text)

        documents = []
        for i, chunk in enumerate(chunks):
            documents.append(
                {
                    "id": f"{donation_data.get('id', 'unknown')}_chunk_{i}",
                    "text": chunk,
                    "metadata": {
                        "document_type": "donation",
                        "entity_type": "donation",
                        "entity_id": donation_data.get("id"),
                        "member_id": donation_data.get("member_id"),
                        "amount": donation_data.get("amount"),
                        "chunk_index": i,
                    },
                }
            )

        return documents

    def _format_transaction(self, data: dict) -> str:
        return f"""
        Stock Transaction: {data.get("transaction_type", "").upper()}
        Ticker: {data.get("ticker", "")}
        Security: {data.get("security_name", "")}
        Date: {data.get("transaction_date", "")}
        Amount Range: ${data.get("amount_lower", "N/A")} - ${data.get("amount_upper", "N/A")}
        Owner: {data.get("owner", "")}
        Description: {data.get("asset_description", "")}
        """.strip()

    def _format_disclosure(self, data: dict) -> str:
        return f"""
        Financial Disclosure: {data.get("filing_type", "")}
        Year: {data.get("filing_year", "")}
        Filed: {data.get("filed_date", "")}
        Assets: {data.get("assets", [])}
        Transactions: {data.get("transactions", [])}
        """.strip()

    def _format_donation(self, data: dict) -> str:
        return f"""
        Campaign Donation
        Amount: ${data.get("amount", 0)}
        Donor: {data.get("donor_name", "")}
        Recipient: {data.get("recipient_name", "")}
        Date: {data.get("donation_date", "")}
        Type: {data.get("contribution_type", "")}
        Employer: {data.get("employer", "")}
        Occupation: {data.get("occupation", "")}
        Location: {data.get("city", "")}, {data.get("state", "")}
        """.strip()


class EmbeddingService:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = None

    def _get_model(self):
        if self.model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self.model = SentenceTransformer(self.model_name)
            except ImportError:
                print("sentence-transformers not installed. Using mock embeddings.")
                self.model = None
        return self.model

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        model = self._get_model()

        if model is None:
            return [[0.0] * 384 for _ in texts]

        embeddings = model.encode(texts, show_progress_bar=False)
        return embeddings.tolist()

    def embed_document(self, text: str) -> List[float]:
        return self.embed_texts([text])[0]
