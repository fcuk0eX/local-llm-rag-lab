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

## D10. Ollama is reached through the docker0 gateway, not the compose bridge

Ollama listens on 172.17.0.1 (docker0). The compose network uses 172.21.0.0/16. Ollama was not moved and was not exposed to the LAN. The host firewall allows only the compose subnet to reach port 11434. This keeps the model server private to this machine and to this one service.

## D11. The compose subnet is pinned

The compose network is pinned to 172.21.0.0/16, so the firewall rule keeps matching after a Docker restart. Without the pin, Docker can assign a different subnet and the rule stops applying with no visible error.

## D12. Answers are limited to the retrieved passages

The system prompt tells the model to answer only from numbered passages, to say when they do not contain the answer, and to cite them by number. This is a grounding control, not a guarantee. Citations show where a claim came from, not that it is correct.

## D13. Retrieval and answering are separate endpoints

/query returns passages only. /answer uses the same retrieval step and adds the chat model. Retrieval can be tested without a chat model.

## D14. Clients cannot choose the documents folder

/ingest reads only the configured folder, so a client cannot point the service at another path on the host.

## D15. The container runs as a non-root user

The container runs as uid 10001. The documents are mounted read-only and the index is stored in a named volume.
