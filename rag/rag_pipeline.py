"""SAGE Content Retrieval & Knowledge Base (RAG) Pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from architecture.interfaces import AgentInterface
from rag.ingestion import load_and_chunk_documents
from rag.retriever import Retriever


DEFAULT_DOCUMENTS_DIR = Path(__file__).parent / "documents"


class RAGPipeline(AgentInterface):
    """Indexes and retrieves chunked educational content for DSA and Python/ML."""

    def __init__(
        self,
        documents_dir: str | Path = DEFAULT_DOCUMENTS_DIR,
        retriever: Optional[Retriever] = None,
        auto_index: bool = True,
    ):
        self.documents_dir = Path(documents_dir)
        self.retriever = retriever or Retriever()
        if auto_index and self.retriever.count() == 0 and self.documents_dir.exists():
            self.index_documents(self.documents_dir)

    @property
    def name(self) -> str:
        return "rag"

    def index_documents(self, folder_path: str | Path = DEFAULT_DOCUMENTS_DIR) -> int:
        chunks = load_and_chunk_documents(folder_path)
        self.retriever.add_documents(chunks)
        return len(chunks)

    def retrieve_context(
        self,
        query: str,
        top_k: int = 3,
        concept_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        results = self.retriever.search(query, top_k=top_k, concept_id=concept_id)
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]

        context: List[Dict[str, Any]] = []
        for document, metadata in zip(docs, metas):
            context.append({
                "content": document,
                "source": metadata.get("source", "unknown"),
                "concept_id": metadata.get("concept_id", ""),
                "chunk_index": metadata.get("chunk_index", 0),
            })
        return context

    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Standard AgentInterface entrypoint accepting plan/query payloads."""
        query = input_data.get("query") or input_data.get("message")
        concept_id = input_data.get("concept_id")
        if not query:
            topics = input_data.get("topics") or []
            query = ", ".join(topics) if topics else (concept_id or "binary search")
        top_k = int(input_data.get("top_k", 3))
        items = self.retrieve_context(query=query, top_k=top_k, concept_id=concept_id)
        return {
            "content": [item["content"] for item in items],
            "resources": items,
            "backend": self.retriever.backend,
        }

    def process(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Orchestrator compatibility wrapper."""
        return self.run(request)
