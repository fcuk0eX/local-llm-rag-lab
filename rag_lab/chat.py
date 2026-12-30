"""Chat back ends for the answer step.

OllamaChat sends one non-streaming request to a local Ollama server.
FakeChat is a deterministic stand-in used by the tests.
"""

from __future__ import annotations

import os
from typing import Protocol

import requests

DEFAULT_CHAT_MODEL = "qwen2.5:7b"


class ChatClient(Protocol):
    def complete(self, system: str, user: str) -> str: ...


class OllamaChat:
    def __init__(
        self,
        model: str | None = None,
        host: str | None = None,
        timeout: float = 300.0,
        num_ctx: int = 4096,
    ) -> None:
        self.model = model or os.environ.get("RAG_CHAT_MODEL", DEFAULT_CHAT_MODEL)
        self.host = (host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")
        self.timeout = timeout
        self.num_ctx = num_ctx

    def complete(self, system: str, user: str) -> str:
        response = requests.post(
            f"{self.host}/api/chat",
            json={
                "model": self.model,
                "stream": False,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "options": {"temperature": 0.1, "num_ctx": self.num_ctx},
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        body = response.json()
        message = body.get("message") or {}
        content = message.get("content")
        if not content:
            raise RuntimeError(f"Ollama returned no message content: {body!r}")
        return content.strip()


class FakeChat:
    """Returns a fixed reply and records what it was asked. For tests only."""

    def __init__(self, reply: str = "stub answer") -> None:
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    def complete(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        return self.reply
