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

## 0.2.0 (2026-12-30 SAST)
- FastAPI service: /health, /sources, /ingest, /query and /answer.
- Answer step: a local Ollama chat model answers from retrieved passages, with numbered citations.
- Dockerfile (python:3.12-slim, non-root) and docker-compose.yml with a pinned network subnet.
- README note: the compose subnet may reach Ollama on port 11434 only.
- Tests: 25 passing on Python 3.12.
- Docs: BUILD-LOG sections 8 to 14, DECISIONS D10 to D15, LESSONS 0.2.0 additions. MODEL_CARD.md added.
