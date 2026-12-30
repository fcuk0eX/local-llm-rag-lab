"""A local vector store built on Chroma, with incremental ingestion.

Each file is hashed. A file is only re-chunked and re-embedded when its hash
changes, and chunks of files that were deleted are removed. Nothing is sent
to a remote service.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

# Keep the project offline: no anonymised usage telemetry from Chroma.
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

import chromadb  # noqa: E402  (must come after the telemetry setting)

from .chunking import chunk_text
from .embeddings import Embedder

DEFAULT_EXTENSIONS = (".md", ".txt")


@dataclass
class IngestReport:
    scanned: int = 0
    added: int = 0
    unchanged: int = 0
    removed: int = 0
    chunks_written: int = 0


@dataclass
class Hit:
    source: str
    chunk_index: int
    text: str
    distance: float


class RagStore:
    def __init__(
        self,
        path: str | Path,
        embedder: Embedder,
        collection: str = "docs",
        chunk_size: int = 800,
        overlap: int = 120,
    ) -> None:
        self.embedder = embedder
        self.chunk_size = chunk_size
        self.overlap = overlap
        self._client = chromadb.PersistentClient(path=str(path))
        self._col = self._client.get_or_create_collection(
            name=collection,
            metadata={"hnsw:space": "cosine"},
        )

    def ingest_folder(
        self,
        folder: str | Path,
        extensions: tuple[str, ...] = DEFAULT_EXTENSIONS,
    ) -> IngestReport:
        root = Path(folder).resolve()
        if not root.is_dir():
            raise NotADirectoryError(str(root))

        report = IngestReport()
        current: dict[str, Path] = {}
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in extensions:
                continue
            if any(part.startswith(".") for part in path.relative_to(root).parts):
                continue
            current[path.relative_to(root).as_posix()] = path
        report.scanned = len(current)

        for source, path in current.items():
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            existing = self._col.get(where={"source": source}, include=["metadatas"])
            if existing["ids"] and all(m.get("file_hash") == digest for m in existing["metadatas"]):
                report.unchanged += 1
                continue
            if existing["ids"]:
                self._col.delete(ids=existing["ids"])
            text = data.decode("utf-8", errors="replace")
            chunks = chunk_text(text, self.chunk_size, self.overlap)
            if not chunks:
                report.added += 1
                continue
            vectors = self.embedder.embed(chunks)
            self._col.add(
                ids=[f"{source}::{i}" for i in range(len(chunks))],
                documents=chunks,
                embeddings=vectors,
                metadatas=[
                    {"source": source, "chunk_index": i, "file_hash": digest}
                    for i in range(len(chunks))
                ],
            )
            report.added += 1
            report.chunks_written += len(chunks)

        report.removed = self._remove_missing(set(current))
        return report

    def _remove_missing(self, present: set[str]) -> int:
        everything = self._col.get(include=["metadatas"])
        stale_ids = [
            cid
            for cid, meta in zip(everything["ids"], everything["metadatas"])
            if meta.get("source") not in present
        ]
        if stale_ids:
            self._col.delete(ids=stale_ids)
        removed_sources = {
            meta.get("source")
            for meta in everything["metadatas"]
            if meta.get("source") not in present
        }
        return len(removed_sources)

    def query(self, text: str, k: int = 3) -> list[Hit]:
        if k <= 0:
            raise ValueError("k must be positive")
        count = self._col.count()
        if count == 0:
            return []
        vector = self.embedder.embed([text])[0]
        result = self._col.query(
            query_embeddings=[vector],
            n_results=min(k, count),
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for doc, meta, dist in zip(
            result["documents"][0], result["metadatas"][0], result["distances"][0]
        ):
            hits.append(
                Hit(
                    source=meta["source"],
                    chunk_index=int(meta["chunk_index"]),
                    text=doc,
                    distance=float(dist),
                )
            )
        return hits

    def count(self) -> int:
        return self._col.count()

    def sources(self) -> dict[str, int]:
        everything = self._col.get(include=["metadatas"])
        counts: dict[str, int] = {}
        for meta in everything["metadatas"]:
            counts[meta["source"]] = counts.get(meta["source"], 0) + 1
        return dict(sorted(counts.items()))
