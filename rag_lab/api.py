"""HTTP API over the local RAG store.

Endpoints
    GET  /health            service status and number of indexed chunks
    GET  /sources           indexed files with chunk counts
    POST /ingest            re-index the configured documents folder (no client-supplied paths)
    POST /query             the closest chunks for a question (retrieval only)
    POST /answer            retrieval, then a grounded answer from a local chat model with sources

Configuration (environment variables)
    RAG_STORE_DIR   Chroma store folder            (default ./store)
    RAG_DOCS_DIR    documents folder to ingest      (default ./examples/docs)
    RAG_COLLECTION  Chroma collection name          (default docs)
    RAG_TOP_K       default number of chunks        (default 4)
    OLLAMA_HOST, RAG_EMBED_MODEL, RAG_CHAT_MODEL    see embeddings.py and chat.py
"""

from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .chat import ChatClient, OllamaChat
from .embeddings import OllamaEmbedder
from .store import Hit, RagStore

SYSTEM_PROMPT = (
    "You answer questions using only the numbered context passages provided. "
    "If the passages do not contain the answer, say that you do not know from the documents. "
    "Cite the passages you used by their number in square brackets, for example [1]. "
    "Do not add facts that are not in the passages."
)


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    k: int | None = Field(default=None, ge=1, le=20)


class HitOut(BaseModel):
    source: str
    chunk_index: int
    distance: float
    text: str


class AnswerOut(BaseModel):
    answer: str
    sources: list[HitOut]


def _hit_out(hit: Hit) -> HitOut:
    return HitOut(source=hit.source, chunk_index=hit.chunk_index, distance=hit.distance, text=hit.text)


def _build_context(hits: list[Hit]) -> str:
    return "\n\n".join(f"[{i}] ({h.source}) {h.text}" for i, h in enumerate(hits, start=1))


def create_app(
    store: RagStore,
    docs_dir: str,
    chat: ChatClient,
    default_k: int = 4,
) -> FastAPI:
    app = FastAPI(title="local-llm-rag-lab", version="0.2.0")

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "chunks": store.count()}

    @app.get("/sources")
    def sources() -> dict[str, int]:
        return store.sources()

    @app.post("/ingest")
    def ingest() -> dict[str, Any]:
        if not os.path.isdir(docs_dir):
            raise HTTPException(status_code=500, detail="documents folder is not configured")
        report = store.ingest_folder(docs_dir)
        return {
            "scanned": report.scanned,
            "added": report.added,
            "unchanged": report.unchanged,
            "removed": report.removed,
            "chunks_written": report.chunks_written,
        }

    @app.post("/query", response_model=list[HitOut])
    def query(req: QueryRequest) -> list[HitOut]:
        return [_hit_out(h) for h in store.query(req.question, k=req.k or default_k)]

    @app.post("/answer", response_model=AnswerOut)
    def answer(req: QueryRequest) -> AnswerOut:
        hits = store.query(req.question, k=req.k or default_k)
        if not hits:
            return AnswerOut(
                answer="No documents are indexed yet, so I cannot answer from them.",
                sources=[],
            )
        user = f"Context passages:\n\n{_build_context(hits)}\n\nQuestion: {req.question}"
        text = chat.complete(SYSTEM_PROMPT, user)
        return AnswerOut(answer=text, sources=[_hit_out(h) for h in hits])

    return app


def create_app_from_env() -> FastAPI:
    """Factory for uvicorn: builds the real app from environment variables."""
    store = RagStore(
        os.environ.get("RAG_STORE_DIR", "./store"),
        embedder=OllamaEmbedder(),
        collection=os.environ.get("RAG_COLLECTION", "docs"),
    )
    return create_app(
        store=store,
        docs_dir=os.environ.get("RAG_DOCS_DIR", "./examples/docs"),
        chat=OllamaChat(),
        default_k=int(os.environ.get("RAG_TOP_K", "4")),
    )
