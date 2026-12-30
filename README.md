# local-llm-rag-lab

A small retrieval-augmented generation (RAG) tool that runs entirely on your own machine. It indexes a folder of text files into a local vector store, then returns the passages closest to a question. Embeddings come from a local [Ollama](https://ollama.com) server. There is no telemetry and nothing is sent to a remote service.

## What it does

- Reads `.md` and `.txt` files from a folder (hidden folders are skipped).
- Splits each file into overlapping chunks, breaking at paragraph or sentence boundaries.
- Embeds each chunk with a local model and stores it in [Chroma](https://www.trychroma.com).
- Re-indexes only files whose content changed, and removes chunks of deleted files.
- Answers a question with the closest chunks and their source files.

## Quick start

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt

# A local Ollama server with an embedding model
ollama pull nomic-embed-text

python -m rag_lab ingest examples/docs --store ./store
python -m rag_lab sources --store ./store
python -m rag_lab query "I forgot my password" --store ./store -k 2
```

Settings come from environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server address |
| `RAG_EMBED_MODEL` | `nomic-embed-text` | Embedding model name |

## Tests

```bash
python -m pytest -q
```

The tests use a deterministic offline embedder, so they need no model server and no network access. They cover chunk boundaries and overlap, incremental re-indexing, deleted files, retrieval order, and bad input.

## Layout

| Path | What it is |
|---|---|
| `rag_lab/chunking.py` | Overlapping, boundary-aware chunking (pure functions) |
| `rag_lab/embeddings.py` | Ollama embedder, and an offline hashing embedder for tests |
| `rag_lab/store.py` | Chroma-backed store with hash-based incremental ingestion |
| `rag_lab/cli.py` | Command-line interface |
| `tests/` | pytest suite |
| `examples/docs/` | Two sample documents to try the tool |
| `.github/workflows/tests.yml` | Runs the test suite on every push and pull request |
| `docs/` | Build log, decisions and lessons learned |

## Limits

- The hashing embedder used in tests is not a semantic model. Retrieval quality in real use depends on the Ollama embedding model.
- Only `.md` and `.txt` files are indexed. PDFs and Word files are not supported yet.
- Retrieval returns chunks. It does not generate an answer. An answer step would call a local chat model with these chunks as context, and is not built yet.

## Licence

MIT. See [LICENSE](LICENSE).
