from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)

FAKE = {"answer": "No [PAY-03]. Ignore [XXX-99].", "not_in_documents": False, "cited": ["PAY-03"],
        "query": "cash on delivery limit", "translation_fallback": False,
        "chunks": [{"chunk_id": "PAY-03#1", "doc_id": "PAY-03", "title": "COD", "text": "Cash limit EUR 200."},
                   {"chunk_id": "RET-01#1", "doc_id": "RET-01", "title": "Returns", "text": "Other."}]}


def test_index_has_banner():
    r = client.get("/")
    assert r.status_code == 200 and "Fictional company — demo data" in r.text


def test_ask_returns_only_cited_retrieved_chunks(monkeypatch):
    monkeypatch.setattr(main, "answer_question", lambda q: dict(FAKE))
    r = client.post("/api/ask", json={"question": "Can I pay cash?"})
    assert r.status_code == 200
    assert [s["chunk_id"] for s in r.json()["sources"]] == ["PAY-03#1"]  # not RET-01, not XXX-99


def test_ask_validates_input_and_maps_errors(monkeypatch):
    assert client.post("/api/ask", json={"question": "x"}).status_code == 422

    def boom(q):
        raise RuntimeError("unusable")
    monkeypatch.setattr(main, "answer_question", boom)
    assert client.post("/api/ask", json={"question": "valid question"}).status_code == 502
