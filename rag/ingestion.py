"""Document loading and chunking utilities for the SAGE RAG knowledge base."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List


def load_documents(folder_path: str | Path) -> List[Dict[str, str]]:
    """Load all .txt and .md educational documents from a folder."""
    documents: List[Dict[str, str]] = []
    folder = Path(folder_path)
    if not folder.exists():
        return documents

    for file in sorted(folder.iterdir()):
        if file.suffix.lower() not in {".txt", ".md"}:
            continue
        content = file.read_text(encoding="utf-8").strip()
        if not content:
            continue
        concept_id = file.stem
        documents.append({
            "content": content,
            "source": file.name,
            "concept_id": concept_id,
        })

    return documents


def split_into_chunks(text: str, chunk_size: int = 450, overlap: int = 60) -> List[str]:
    """Split text into overlapping chunks preferring paragraph boundaries."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", cleaned) if p.strip()]
    chunks: List[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_size:
            current = f"{current}\n\n{para}".strip() if current else para
        else:
            if current:
                chunks.append(current)
            if len(para) <= chunk_size:
                current = para
            else:
                step = max(1, chunk_size - overlap)
                for i in range(0, len(para), step):
                    piece = para[i : i + chunk_size].strip()
                    if piece:
                        chunks.append(piece)
                current = ""

    if current:
        chunks.append(current)

    return chunks


def load_and_chunk_documents(
    folder_path: str | Path,
    chunk_size: int = 450,
    overlap: int = 60,
) -> List[Dict[str, str | int]]:
    """Load documents and emit chunk records with deterministic unique IDs."""
    chunk_records: List[Dict[str, str | int]] = []
    for doc in load_documents(folder_path):
        chunks = split_into_chunks(doc["content"], chunk_size=chunk_size, overlap=overlap)
        for idx, chunk_text in enumerate(chunks):
            chunk_records.append({
                "id": f"{doc['concept_id']}::chunk_{idx}",
                "content": chunk_text,
                "source": doc["source"],
                "concept_id": doc["concept_id"],
                "chunk_index": idx,
            })
    return chunk_records
