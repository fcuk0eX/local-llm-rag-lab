# Decisions: local-llm-rag-lab

Each decision records what was chosen, what was rejected, and why.

## D1. Write a focused public version, do not publish the workspace
- Chosen: a clean, small repository written for this purpose.
- Rejected: publishing the larger local AI workspace. It holds personal notes, logs, internal handoffs and configuration.
- Why: a public repo should show skill, and should not leak context.

## D2. Chroma as the vector store
- Chosen: Chroma in local persistent mode.
- Rejected: a hosted vector database, and a database server.
- Why: it runs with no server and no account, and the data stays in one folder. The same code can later point at pgvector or a cloud store.

## D3. Telemetry off
- Chosen: `ANONYMIZED_TELEMETRY=False` is set in code before Chroma loads.
- Why: the project promises that nothing leaves the machine. Relying on a default that could change would break that promise.

## D4. Incremental ingestion by content hash
- Chosen: a file is re-embedded only when its SHA-256 hash changes. Each chunk stores the hash.
- Rejected: re-embedding everything each run (slow, and wasteful with a local model); using file modification times (unreliable after copies and restores).
- Why: content is the only thing that decides whether embeddings are stale.

## D5. Boundary-aware chunking
- Chosen: fixed size with overlap, moved back to a paragraph or sentence break when one sits in the second half of the window.
- Rejected: plain character cuts (they split sentences), and a sentence-splitting library (an extra dependency for a small gain).
- Why: a retrieved chunk that starts mid-sentence is harder to read and to score.

## D6. Test without a model server
- Chosen: an offline, deterministic embedder for the test suite; the real Ollama embedder is used in the end-to-end run, which is recorded in BUILD-LOG.md.
- Why: CI should not need a GPU or a running model. The real behaviour is checked separately and recorded.

## D7. Local embedding model via Ollama
- Chosen: `nomic-embed-text` through a local Ollama server.
- Why: it was already installed on the machine, it runs offline, and it is a standard embedding model.
- Note: the model is set by an environment variable, so a different model can be used without code changes.

## D8. MIT licence
- Chosen: MIT, matching the prompt-grading repo.
- Why: permissive, widely understood, and lets others reuse the code.

## D9. Reuse an existing virtual environment
- Chosen: the `rag-20260920-125044` virtual environment, which already had matching packages.
- Why: the workspace rule is to reuse a matching venv before creating one. No new installs were needed for this project's tests.
- Note: CI installs its own dependencies from `requirements.txt` and does not depend on this venv.
