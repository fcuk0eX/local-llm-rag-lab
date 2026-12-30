from rag_lab.embeddings import HashingEmbedder
from rag_lab.store import RagStore


def _store(tmp_path):
    return RagStore(tmp_path / "db", HashingEmbedder(dims=256), collection="test", chunk_size=200, overlap=30)


def _docs(folder):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "reset.md").write_text(
        "To reset your password, open the account page and choose Forgot password. "
        "You will get an email with a link that expires in one hour.",
        encoding="utf-8",
    )
    (folder / "billing.txt").write_text(
        "Invoices are issued on the first day of each month. Card payments are taken automatically.",
        encoding="utf-8",
    )
    (folder / "notes.pdf").write_bytes(b"%PDF-1.4 binary")  # ignored: not .md or .txt
    hidden = folder / ".private"
    hidden.mkdir()
    (hidden / "secret.md").write_text("do not index this", encoding="utf-8")
    return folder


def test_first_ingest_indexes_supported_files_only(tmp_path):
    docs = _docs(tmp_path / "docs")
    store = _store(tmp_path)
    report = store.ingest_folder(docs)
    assert report.scanned == 2
    assert report.added == 2
    assert report.unchanged == 0
    assert set(store.sources()) == {"reset.md", "billing.txt"}


def test_second_ingest_skips_unchanged_files(tmp_path):
    docs = _docs(tmp_path / "docs")
    store = _store(tmp_path)
    store.ingest_folder(docs)
    report = store.ingest_folder(docs)
    assert report.unchanged == 2
    assert report.added == 0
    assert report.chunks_written == 0


def test_changed_file_is_reindexed(tmp_path):
    docs = _docs(tmp_path / "docs")
    store = _store(tmp_path)
    store.ingest_folder(docs)
    (docs / "billing.txt").write_text("Refunds take five working days to arrive.", encoding="utf-8")
    report = store.ingest_folder(docs)
    assert report.added == 1
    assert report.unchanged == 1
    hits = store.query("how long do refunds take", k=1)
    assert hits[0].source == "billing.txt"
    assert "Refunds" in hits[0].text


def test_deleted_file_is_removed_from_index(tmp_path):
    docs = _docs(tmp_path / "docs")
    store = _store(tmp_path)
    store.ingest_folder(docs)
    (docs / "reset.md").unlink()
    report = store.ingest_folder(docs)
    assert report.removed == 1
    assert set(store.sources()) == {"billing.txt"}


def test_query_finds_the_relevant_document(tmp_path):
    docs = _docs(tmp_path / "docs")
    store = _store(tmp_path)
    store.ingest_folder(docs)
    hits = store.query("forgot my password, how do I reset it", k=2)
    assert hits[0].source == "reset.md"
    assert hits[0].distance <= hits[-1].distance


def test_query_on_empty_index_returns_nothing(tmp_path):
    store = _store(tmp_path)
    assert store.query("anything", k=3) == []


def test_query_rejects_non_positive_k(tmp_path):
    store = _store(tmp_path)
    try:
        store.query("x", k=0)
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_missing_folder_raises(tmp_path):
    store = _store(tmp_path)
    try:
        store.ingest_folder(tmp_path / "nope")
    except NotADirectoryError:
        return
    raise AssertionError("expected NotADirectoryError")
