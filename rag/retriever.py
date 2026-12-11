"""Vector & lexical retriever with ChromaDB support and zero-dependency TF-IDF fallback."""

from __future__ import annotations
import os
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import chromadb  # type: ignore
    _HAS_CHROMADB = True
except ImportError:
    chromadb = None  # type: ignore
    _HAS_CHROMADB = False

# sentence-transformers / PyTorch — optional, better embeddings but requires PyTorch DLLs
try:
    from sentence_transformers import SentenceTransformer  # type: ignore
    _HAS_SENTENCE_TRANSFORMERS = True
except (ImportError, OSError):
    SentenceTransformer = None  # type: ignore
    _HAS_SENTENCE_TRANSFORMERS = False

_HAS_VECTOR_DEPS = _HAS_CHROMADB  # ChromaDB alone is enough (uses onnxruntime embedder)


_TOKEN_RE = re.compile(r"[a-z0-9_]+")


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


class Retriever:
    """Retrieves educational chunks using ChromaDB or a built-in TF-IDF cosine store."""

    def __init__(
        self,
        persist_dir: str | Path = "rag/chroma_db",
        fallback_index_path: str | Path = "rag/local_index.json",
        use_vector_db: bool = True,
    ):
        self.backend = "local_tfidf"
        is_vercel = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))
        if is_vercel:
            self.fallback_index_path = Path("/tmp/sage_local_index.json")
            persist_dir = "/tmp/sage_chroma_db"
        else:
            self.fallback_index_path = Path(fallback_index_path)

        self._records: Dict[str, Dict[str, Any]] = {}

        if use_vector_db and _HAS_VECTOR_DEPS and not is_vercel:
            try:
                self.client = chromadb.PersistentClient(path=str(persist_dir))
                # Use sentence-transformers if PyTorch DLLs are available,
                # otherwise fall back to ChromaDB's built-in onnxruntime embedder.
                if _HAS_SENTENCE_TRANSFORMERS:
                    self.model = SentenceTransformer("all-MiniLM-L6-v2")
                    self._use_manual_embed = True
                else:
                    self.model = None
                    self._use_manual_embed = False
                self.collection = self.client.get_or_create_collection(
                    name="educational_content",
                    # When model is None, ChromaDB uses its default onnxruntime embedder
                    # (all-MiniLM-L6-v2 via chromadb.utils.embedding_functions)
                )
                self.backend = "chromadb"
            except Exception:
                self.backend = "local_tfidf"

        if self.backend == "local_tfidf" and self.fallback_index_path.exists():
            try:
                loaded = json.loads(self.fallback_index_path.read_text(encoding="utf-8"))
                self._records = {item["id"]: item for item in loaded}
            except Exception:
                self._records = {}

    def count(self) -> int:
        if self.backend == "chromadb":
            return self.collection.count()
        return len(self._records)

    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        if not documents:
            return

        if self.backend == "chromadb":
            ids = []
            contents = []
            metadatas = []
            embeddings = []
            for index, doc in enumerate(documents):
                doc_id = str(doc.get("id") or f"{doc.get('source', 'doc')}::chunk_{index}")
                ids.append(doc_id)
                contents.append(doc["content"])
                metadatas.append({
                    "source": doc.get("source", "unknown"),
                    "concept_id": doc.get("concept_id", ""),
                    "chunk_index": int(doc.get("chunk_index", index)),
                })
                if self._use_manual_embed:
                    embeddings.append(self.model.encode(doc["content"]).tolist())

            upsert_kwargs: Dict[str, Any] = {
                "ids": ids,
                "documents": contents,
                "metadatas": metadatas,
            }
            if self._use_manual_embed:
                upsert_kwargs["embeddings"] = embeddings
            self.collection.upsert(**upsert_kwargs)
            return

        for index, doc in enumerate(documents):
            doc_id = str(doc.get("id") or f"{doc.get('source', 'doc')}::chunk_{index}")
            self._records[doc_id] = {
                "id": doc_id,
                "content": doc["content"],
                "source": doc.get("source", "unknown"),
                "concept_id": doc.get("concept_id", ""),
                "chunk_index": int(doc.get("chunk_index", index)),
            }
        print("VERCEL:", os.getenv("VERCEL"))
        print("VERCEL_ENV:", os.getenv("VERCEL_ENV"))
        print("Fallback path:", self.fallback_index_path)
        self.fallback_index_path.parent.mkdir(parents=True, exist_ok=True)
        self.fallback_index_path.write_text(
            json.dumps(list(self._records.values()), indent=2),
            encoding="utf-8",
        )

    def search(self, query: str, top_k: int = 3, concept_id: Optional[str] = None) -> Dict[str, Any]:
        if self.backend == "chromadb":
            where = {"concept_id": concept_id} if concept_id else None
            kwargs: Dict[str, Any] = {
                "n_results": max(1, min(top_k, max(1, self.count()))),
            }
            if self._use_manual_embed:
                kwargs["query_embeddings"] = [self.model.encode(query).tolist()]
            else:
                kwargs["query_texts"] = [query]
            if where:
                kwargs["where"] = where
            return self.collection.query(**kwargs)

        candidates = list(self._records.values())
        if concept_id:
            filtered = [r for r in candidates if r.get("concept_id") == concept_id]
            if filtered:
                candidates = filtered

        if not candidates:
            return {"documents": [[]], "metadatas": [[]], "distances": [[]]}

        query_tokens = _tokenize(query)
        doc_tokens_list = [_tokenize(c["content"] + " " + c.get("concept_id", "").replace("_", " ")) for c in candidates]
        n_docs = len(candidates)

        df: Counter[str] = Counter()
        for tokens in doc_tokens_list:
            df.update(set(tokens))

        def tfidf_vec(tokens: List[str]) -> Dict[str, float]:
            tf = Counter(tokens)
            total = max(1, len(tokens))
            return {
                t: (count / total) * (math.log((1 + n_docs) / (1 + df[t])) + 1.0)
                for t, count in tf.items()
            }

        q_vec = tfidf_vec(query_tokens)
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

        scored = []
        for cand, d_tokens in zip(candidates, doc_tokens_list):
            d_vec = tfidf_vec(d_tokens)
            d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
            dot = sum(q_vec[t] * d_vec.get(t, 0.0) for t in q_vec)
            sim = dot / (q_norm * d_norm)
            if concept_id and cand.get("concept_id") == concept_id:
                sim += 0.15
            scored.append((sim, cand))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        top = scored[:top_k]

        return {
            "documents": [[item["content"] for _, item in top]],
            "metadatas": [[{
                "source": item.get("source", "unknown"),
                "concept_id": item.get("concept_id", ""),
                "chunk_index": item.get("chunk_index", 0),
            } for _, item in top]],
            "distances": [[round(1.0 - min(1.0, sim), 4) for sim, _ in top]],
        }
