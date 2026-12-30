"""Split text into overlapping chunks for retrieval.

Chunks are cut at paragraph or sentence boundaries where possible, so a chunk
does not start or end in the middle of a sentence. Pure functions, no I/O.
"""

from __future__ import annotations


def chunk_text(text: str, size: int = 800, overlap: int = 120) -> list[str]:
    """Return chunks of at most ``size`` characters, with ``overlap`` characters shared.

    Raises ValueError if the settings cannot make progress.
    """
    if size <= 0:
        raise ValueError("size must be positive")
    if overlap < 0 or overlap >= size:
        raise ValueError("overlap must be >= 0 and smaller than size")

    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            end = _soft_boundary(text, start, end)
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        next_start = end - overlap
        # Always move forward, even when a boundary sits very early in the window.
        start = next_start if next_start > start else end
    return chunks


def _soft_boundary(text: str, start: int, end: int) -> int:
    """Move ``end`` back to the last paragraph or sentence break in the window.

    Only searches the second half of the window, so chunks do not shrink too far.
    """
    window_floor = start + (end - start) // 2
    for marker in ("\n\n", ". ", "\n", " "):
        idx = text.rfind(marker, window_floor, end)
        if idx != -1:
            return idx + len(marker)
    return end
