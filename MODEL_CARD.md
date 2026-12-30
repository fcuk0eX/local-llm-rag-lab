# Model card

This project uses two local models through Ollama. Neither is trained in this repository.

## Embedding model: nomic-embed-text

- Purpose: turns each text chunk and each question into a vector for similarity search.
- Source: the Ollama model library. Runs locally. No data is sent to a remote service.
- Limit: retrieval quality depends on this model. The test suite uses an offline hashing embedder, which is not semantic, so the tests do not measure retrieval quality.

## Chat model: qwen2.5:7b

- Purpose: writes the answer from the retrieved passages.
- Source: the Ollama model library. Settings: temperature 0.1, context window 4096 tokens.
- Limits: a 7B model can misquote or leave out passages. A citation shows which passage was used. It does not show the claim is correct.
- Not evaluated on a held-out set in this repository. The smoke test checked one question.

## Intended use

Question answering over a small private set of text documents, run on a trusted network.

## Out of scope

Legal, medical or financial advice, and any document set holding personal data the operator does not already have the right to process.
