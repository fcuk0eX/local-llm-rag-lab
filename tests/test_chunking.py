import pytest

from rag_lab.chunking import chunk_text


def test_empty_text_gives_no_chunks():
    assert chunk_text("   \n  ") == []


def test_short_text_is_one_chunk():
    assert chunk_text("Hello world.", size=100, overlap=10) == ["Hello world."]


def test_chunks_respect_size_limit():
    text = "word " * 500
    chunks = chunk_text(text, size=100, overlap=20)
    assert len(chunks) > 1
    assert all(len(c) <= 100 for c in chunks)


def test_chunks_overlap():
    text = "".join(f"Sentence number {i} ends here. " for i in range(60))
    chunks = chunk_text(text, size=200, overlap=50)
    # The end of one chunk should reappear near the start of the next.
    tail = chunks[0][-20:]
    assert any(tail in c for c in chunks[1:])


def test_breaks_at_sentence_boundary_when_possible():
    text = "First sentence is here. Second sentence is here. Third sentence is here."
    chunks = chunk_text(text, size=40, overlap=0)
    assert chunks[0].endswith(".")


def test_every_word_is_covered():
    text = " ".join(f"tok{i}" for i in range(300))
    chunks = chunk_text(text, size=80, overlap=10)
    joined = " ".join(chunks)
    for i in range(300):
        assert f"tok{i}" in joined


@pytest.mark.parametrize("size,overlap", [(0, 0), (-5, 0), (100, 100), (100, -1)])
def test_bad_settings_raise(size, overlap):
    with pytest.raises(ValueError):
        chunk_text("x" * 500, size=size, overlap=overlap)
