# local-llm-rag-lab

A local retrieval-augmented generation (RAG) service. It indexes a folder of text files into a local Chroma store, returns the passages closest to a question, and can answer from those passages with a local chat model served by Ollama. Nothing is sent to a remote service.

## Status

- Retrieval: built and tested.
- Answer step (`/answer`): built. The answer is grounded in the retrieved passages and cites them by number. Tests use a fake chat model, so answer quality depends on the local model you run.
- HTTP API: built (FastAPI). Five routes, listed below.
- Docker image and compose file: built and smoke tested.
- Not built yet: PDF and Word files, LangChain, Hugging Face models, Postgres query logging, a web front end.

## Quick start (local)

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt

# Ollama with an embedding model (and a chat model for /answer)
ollama pull nomic-embed-text
ollama pull qwen2.5:7b

python -m rag_lab ingest examples/docs --store ./store
python -m rag_lab sources --store ./store
python -m rag_lab query "I forgot my password" --store ./store -k 2
```

Run the API locally:

```bash
RAG_STORE_DIR=./store RAG_DOCS_DIR=./examples/docs uvicorn rag_lab.api:create_app_from_env --factory --port 8000
```

## Run with Docker

```bash
docker compose up -d --build
curl http://localhost:8000/health
```

The container reaches Ollama on the host through `host.docker.internal`, which resolves to the Docker bridge gateway (172.17.0.1), where Ollama listens. The host firewall must let the compose subnet (172.21.0.0/16) reach port 11434 and nothing else:

```bash
sudo ufw allow from 172.21.0.0/16 to 172.17.0.1 port 11434 proto tcp
```

The compose network subnet is pinned in `docker-compose.yml` so this rule keeps matching. Check Ollama is listening with `ss -ltn | grep 11434`.

The image runs as a non-root user. Documents are mounted read-only from `examples/docs`. The index lives in a named volume, `rag-store`.

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/health` | Service status and number of indexed chunks |
| GET | `/sources` | Indexed files with chunk counts |
| POST | `/ingest` | Re-indexes the configured documents folder. Clients cannot pass paths. |
| POST | `/query` | Closest chunks for a question (retrieval only) |
| POST | `/answer` | Retrieval, then an answer from a local chat model, with the sources |

Example:

```bash
curl -X POST http://localhost:8000/answer \
  -H 'Content-Type: application/json' \
  -d '{"question": "How do I reset my password?", "k": 2}'
```

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server address |
| `RAG_EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `RAG_CHAT_MODEL` | `qwen2.5:7b` | Chat model for `/answer` |
| `RAG_STORE_DIR` | `./store` | Chroma store folder |
| `RAG_DOCS_DIR` | `./examples/docs` | Documents folder to ingest |
| `RAG_COLLECTION` | `docs` | Chroma collection name |
| `RAG_TOP_K` | `4` | Default number of chunks |

## Tests

```bash
python -m pytest -q
```

The tests run offline. They use a deterministic hashing embedder and a fake chat client, so they need no model server. The suite has 25 tests covering chunk boundaries and overlap, incremental re-indexing, deleted files, retrieval order, bad input, and the API routes.

To run the tests in the same Python version as the Docker image:

```bash
docker run --rm -v "$PWD":/app -w /app python:3.12-slim \
  sh -c "pip install -q -r requirements.txt -r requirements-dev.txt && python -m pytest -q"
```

## Layout

| Path | What it is |
|---|---|
| `rag_lab/chunking.py` | Overlapping, boundary-aware chunking (pure functions) |
| `rag_lab/embeddings.py` | Ollama embedder, and an offline hashing embedder for tests |
| `rag_lab/store.py` | Chroma store with hash-based incremental ingestion |
| `rag_lab/chat.py` | Ollama chat client, and a fake chat client for tests |
| `rag_lab/api.py` | FastAPI application |
| `rag_lab/cli.py` | Command-line interface |
| `tests/` | pytest suite |
| `examples/docs/` | Two sample documents |
| `Dockerfile`, `docker-compose.yml` | Container build and local run |
| `.github/workflows/tests.yml` | Test suite on every push and pull request |
| `docs/` | Build log, decisions and lessons learned |

## Limits

- The hashing embedder used in tests is not a semantic model. Retrieval quality in real use depends on the Ollama embedding model.
- Only `.md` and `.txt` files are indexed.
- `/answer` depends on the chat model. A small local model can answer poorly even when the passages are right.
- There is no authentication. Run the service only on a trusted network.

## Licence

MIT. See [LICENSE](LICENSE).
