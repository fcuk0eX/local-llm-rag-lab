# CHANGELOG

## 0.1.0 (2026-12-30 SAST)
- Chunking with overlap and sentence-aware boundaries (`rag_lab/chunking.py`).
- Ollama embedder and an offline hashing embedder for tests (`rag_lab/embeddings.py`).
- Chroma-backed store with incremental, hash-based ingestion, deletion handling and query (`rag_lab/store.py`).
- Command-line interface: ingest, query, sources (`rag_lab/cli.py`).
- 18 tests, passing, with no model server needed.
- End-to-end run against local Ollama (`nomic-embed-text`), recorded in docs/BUILD-LOG.md.
- Telemetry turned off in code.
- GitHub Actions workflow runs the test suite on push and pull request.
- Documentation: README, build log, decisions and lessons.
