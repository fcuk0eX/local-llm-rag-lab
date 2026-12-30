# Build log: local-llm-rag-lab

A dated record of how this project was built. Times are SAST (UTC+2).

## 2026-12-30

### 1. Scope and source (morning)
- The idea came from a larger local AI workspace where a retrieval index already served per-agent knowledge.
- That workspace also holds personal notes, logs and internal configuration, so it is not published.
- Decision: write a focused, public version from scratch. It keeps the retrieval idea and drops everything personal. See DECISIONS.md, D1.

### 2. Checked what already exists on the machine
- Found an existing Python virtual environment (`rag-20260920-125044`) with `chromadb`, `requests` and `pytest`.
- Reused it, instead of installing a second copy, following the workspace rule to reuse a matching venv.
- Versions in use: chromadb 1.5.9, requests 2.34.2, pytest 9.1.1, Python 3.14.4.

### 3. Chunking (pure functions)
- Wrote `rag_lab/chunking.py`: fixed-size chunks with overlap, moved back to paragraph or sentence breaks when a break sits in the second half of the window.
- Guards: rejects a non-positive size, and an overlap that is negative or not smaller than the size.
- Tests cover size limits, overlap, sentence breaks, full word coverage, and bad settings.

### 4. Embeddings
- `OllamaEmbedder`: calls a local Ollama server, one text per request.
- `HashingEmbedder`: an offline, deterministic stand-in (character trigrams hashed into 256 dimensions) for tests. It is not a semantic model.

### 5. Store with incremental ingestion
- `RagStore` on Chroma with cosine distance.
- Each chunk stores its source path, chunk index and the file's SHA-256 hash.
- Re-ingesting an unchanged folder embeds nothing. A changed file is replaced. A deleted file's chunks are removed.

### 6. First test run
- 18 tests, all passing, in 1.1 seconds, with no model server.
- Found one issue during testing: Chroma sends anonymised usage telemetry by default. Turned it off in code, because the project promises nothing leaves the machine. See DECISIONS.md, D3.

### 7. End-to-end run against a real model
- Server: local Ollama, embedding model `nomic-embed-text`.
- Command sequence and output (abridged):

```
python -m rag_lab ingest examples/docs --store ./store
  scanned=2 added=2 unchanged=0 removed=0 chunks_written=2
python -m rag_lab ingest examples/docs --store ./store        (second run, no edits)
  scanned=2 added=0 unchanged=2 removed=0 chunks_written=0
python -m rag_lab sources --store ./store
     1  billing.txt
     1  reset.md
python -m rag_lab query "I forgot my password, how do I get back in" -k 2
  [0.3055] reset.md #0      (top hit: the password reset document)
  [0.5625] billing.txt #0
python -m rag_lab query "when are refunds paid back" -k 1
  [0.3121] billing.txt #0   (top hit: the billing document)
```

- Result: the question about a forgotten password found the password document first, and the question about refunds found the billing document first. The second ingest embedded nothing, which confirms the incremental logic on real data.

## Not yet done
- An answer step that sends retrieved chunks to a local chat model.
- Evaluation on a larger document set, with measured retrieval scores.
- PDF and Word support.
- A first CI run on GitHub Actions (checked after the first push).

### 8. HTTP API (0.2.0)
- Added FastAPI routes: /health, /sources, /ingest, /query, /answer.
- /ingest reads only the configured documents folder. Clients cannot pass a path.
- /answer retrieves passages with the existing store, then asks a local Ollama chat model (qwen2.5:7b) to answer from them, with numbered citations.

### 9. Container build (0.2.0)
- Dockerfile on python:3.12-slim, running as uid 10001, with the documents mounted read-only.
- docker-compose.yml pins the network to 172.21.0.0/16. Image tagged local-llm-rag-lab:0.2.0.

### 10. First container run failed on /ingest (0.2.0)
- The first /ingest call returned HTTP 500. The traceback showed ConnectTimeout to host.docker.internal:11434, which is a network timeout, not a permissions error.
- Cause: the host firewall allowed port 11434 only on the docker0 interface. The compose network runs on its own bridge, so its traffic was dropped.
- Fix: a firewall rule allowing only 172.21.0.0/16 to reach 172.17.0.1 on port 11434. Ollama was not moved and was not exposed to the LAN.

### 11. Tests in a container (0.2.0)
- 25 tests passed on Python 3.12, run as the local user inside a python:3.12-slim container.

### 12. Smoke test on the running service (0.2.0)
- health: ok, 0 chunks. ingest: 2 files, 2 chunks. sources: billing.txt (1), reset.md (1).
- query: reset.md ranked first for the password question.
- answer: grounded reply citing passage [1] (reset.md).

### 13. Accidental rule deletion (0.2.0)
- During a rollback check, the firewall rule for the compose subnet was deleted by mistake. The running service lost access to Ollama. The rule was re-added and TCP and /answer were verified again.
- The rollback was suggested without asking for confirmation first. See LESSONS.md.

### 14. Commit and CI (0.2.0)
- Committed a3d95b2 to main, authored as fcuk0eX. CI run 52736403604 on that commit passed.
