"""Embedding back ends.

OllamaEmbedder calls a local Ollama server, so nothing leaves the machine.
HashingEmbedder is a deterministic, offline stand-in used by the tests, so the
test suite needs no model server and no network access.
"""

from __future__ import annotations

import hashlib
import math
import os
from typing import Protocol

import requests

DEFAULT_OLLAMA_HOST = "http://localhost:11434"
DEFAULT_EMBED_MODEL = "nomic-embed-text"


class Embedder(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class OllamaEmbedder:
    """Embeddings from a local Ollama server (POST /api/embeddings, one text per call)."""

    def __init__(
        self,
        model: str | None = None,
        host: str | None = None,
        timeout: float = 120.0,
    ) -> None:
        self.model = model or os.environ.get("RAG_EMBED_MODEL", DEFAULT_EMBED_MODEL)
        self.host = (host or os.environ.get("OLLAMA_HOST", DEFAULT_OLLAMA_HOST)).rstrip("/")
        self.timeout = timeout

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            response = requests.post(
                f"{self.host}/api/embeddings",
                json={"model": self.model, "prompt": text},
                timeout=self.timeout,
            )
            response.raise_for_status()
            body = response.json()
            if "embedding" not in body:
                raise RuntimeError(f"Ollama returned no embedding: {body!r}")
            vectors.append([float(x) for x in body["embedding"]])
        return vectors


class HashingEmbedder:
    """Character-trigram hashing into a fixed number of dimensions, then L2-normalised.

    Texts that share words or word fragments get similar vectors, which is enough
    to test retrieval logic. It is not a semantic model.
    """

    def __init__(self, dims: int = 256) -> None:
        if dims <= 0:
            raise ValueError("dims must be positive")
        self.dims = dims

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._one(t) for t in texts]

    def _one(self, text: str) -> list[float]:
        vec = [0.0] * self.dims
        cleaned = " ".join(text.lower().split())
        for i in range(max(len(cleaned) - 2, 1)):
            gram = cleaned[i : i + 3]
            digest = hashlib.sha256(gram.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dims
            sign = 1.0 if digest[4] & 1 else -1.0
            vec[index] += sign
        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            return vec
        return [v / norm for v in vec]
