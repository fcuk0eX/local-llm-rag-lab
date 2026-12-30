from fastapi.testclient import TestClient

from rag_lab.api import create_app
from rag_lab.chat import FakeChat
from rag_lab.embeddings import HashingEmbedder
from rag_lab.store import RagStore


def _docs(folder):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "reset.md").write_text(
        "To reset your password, open the account page and choose Forgot password. "
        "You will get an email with a link that expires in one hour.",
        encoding="utf-8",
    )
    (folder / "billing.txt").write_text(
        "Invoices are issued on the first day of each month. Refunds take five working days.",
        encoding="utf-8",
    )
    return folder


def _client(tmp_path, chat=None, docs=None):
    store = RagStore(tmp_path / "db", HashingEmbedder(dims=256), collection="api", chunk_size=200, overlap=30)
    chat = chat or FakeChat(reply="stub answer [1]")
    app = create_app(store=store, docs_dir=str(docs or tmp_path / "docs"), chat=chat, default_k=2)
    return TestClient(app), chat


def test_health_reports_zero_chunks_on_empty_store(tmp_path):
    client, _ = _client(tmp_path)
    body = client.get("/health").json()
    assert body == {"status": "ok", "chunks": 0}


def test_ingest_then_sources_lists_files(tmp_path):
    docs = _docs(tmp_path / "docs")
    client, _ = _client(tmp_path, docs=docs)
    report = client.post("/ingest").json()
    assert report["added"] == 2
    assert client.get("/sources").json() == {"billing.txt": 1, "reset.md": 1}


def test_ingest_fails_cleanly_when_docs_folder_missing(tmp_path):
    client, _ = _client(tmp_path, docs=tmp_path / "missing")
    response = client.post("/ingest")
    assert response.status_code == 500


def test_query_returns_closest_chunk_first(tmp_path):
    docs = _docs(tmp_path / "docs")
    client, _ = _client(tmp_path, docs=docs)
    client.post("/ingest")
    hits = client.post("/query", json={"question": "I forgot my password"}).json()
    assert hits[0]["source"] == "reset.md"
    assert len(hits) == 2  # default_k from create_app


def test_answer_sends_context_and_returns_sources(tmp_path):
    docs = _docs(tmp_path / "docs")
    client, chat = _client(tmp_path, docs=docs)
    client.post("/ingest")
    body = client.post("/answer", json={"question": "How do I reset my password?", "k": 1}).json()
    assert body["answer"] == "stub answer [1]"
    assert len(body["sources"]) == 1
    assert body["sources"][0]["source"] == "reset.md"
    system, user = chat.calls[0]
    assert "only the numbered context" in system
    assert "[1] (reset.md)" in user
    assert "How do I reset my password?" in user


def test_answer_on_empty_index_does_not_call_the_model(tmp_path):
    client, chat = _client(tmp_path)
    body = client.post("/answer", json={"question": "anything"}).json()
    assert "No documents are indexed" in body["answer"]
    assert body["sources"] == []
    assert chat.calls == []


def test_request_validation(tmp_path):
    client, _ = _client(tmp_path)
    assert client.post("/query", json={"question": ""}).status_code == 422
    assert client.post("/query", json={"question": "x", "k": 0}).status_code == 422
    assert client.post("/query", json={"question": "x", "k": 21}).status_code == 422
    assert client.post("/answer", json={}).status_code == 422
