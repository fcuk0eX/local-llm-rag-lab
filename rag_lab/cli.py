"""Command-line interface.

    python -m rag_lab ingest  DOCS_FOLDER --store STORE_DIR
    python -m rag_lab query   "question" --store STORE_DIR -k 3
    python -m rag_lab sources --store STORE_DIR

The embedding model comes from RAG_EMBED_MODEL and the Ollama address from
OLLAMA_HOST. Both have defaults in embeddings.py.
"""

from __future__ import annotations

import argparse
import sys

from .embeddings import OllamaEmbedder
from .store import RagStore


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="rag_lab", description="Local RAG over a folder of text files.")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="index a folder (incremental)")
    ingest.add_argument("folder")
    ingest.add_argument("--store", required=True)
    ingest.add_argument("--collection", default="docs")

    query = sub.add_parser("query", help="print the closest chunks")
    query.add_argument("text")
    query.add_argument("--store", required=True)
    query.add_argument("--collection", default="docs")
    query.add_argument("-k", type=int, default=3)

    sources = sub.add_parser("sources", help="list indexed files and chunk counts")
    sources.add_argument("--store", required=True)
    sources.add_argument("--collection", default="docs")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    store = RagStore(args.store, OllamaEmbedder(), collection=args.collection)

    if args.command == "ingest":
        report = store.ingest_folder(args.folder)
        print(
            f"scanned={report.scanned} added={report.added} unchanged={report.unchanged} "
            f"removed={report.removed} chunks_written={report.chunks_written}"
        )
        return 0

    if args.command == "query":
        for hit in store.query(args.text, k=args.k):
            print(f"[{hit.distance:.4f}] {hit.source} #{hit.chunk_index}")
            print(hit.text)
            print()
        return 0

    if args.command == "sources":
        for source, count in store.sources().items():
            print(f"{count:4d}  {source}")
        return 0

    print(f"unknown command: {args.command}", file=sys.stderr)
    return 2
