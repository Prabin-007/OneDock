"""Tests for the API's behaviour when dependencies fail. Nothing real is called:
Qdrant, Ollama and Claude are replaced with fakes (monkeypatch).
"""

import pytest
from fastapi.testclient import TestClient

from src.clients import DependencyError
from src.main import app
from src.rag import ClaudeError

client = TestClient(app)

FAKE_VECTOR = [0.0] * 768
FAKE_HITS = [
    {
        "score": 0.9,
        "payload": {
            "url": "https://fastapi.tiangolo.com/tutorial/first-steps/",
            "heading_path": "Tutorial > First Steps",
            "text": "FastAPI uses Python type hints to validate request data.",
        },
    }
]


def use_healthy_dependencies(monkeypatch):
    """Make Qdrant, Ollama and Claude all succeed."""
    monkeypatch.setattr("src.main.qdrant_point_count", lambda s: 10)
    monkeypatch.setattr("src.main.ollama_has_model", lambda s: True)
    monkeypatch.setattr("src.rag.ollama_embed", lambda s, t: FAKE_VECTOR)
    monkeypatch.setattr("src.rag.qdrant_search", lambda s, v, k: FAKE_HITS)
    monkeypatch.setattr("src.rag.ask_claude", lambda s, sys, user: "Type hints. [1]")


def test_health_is_ok_even_with_no_dependencies():
    # /health checks only that the process is alive.
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_is_200_when_everything_works(monkeypatch):
    use_healthy_dependencies(monkeypatch)
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["ready"] is True


def test_ready_is_503_and_names_qdrant_when_qdrant_is_down(monkeypatch):
    def qdrant_down(settings):
        raise DependencyError("qdrant", "unreachable")

    monkeypatch.setattr("src.main.qdrant_point_count", qdrant_down)
    monkeypatch.setattr("src.main.ollama_has_model", lambda s: True)
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json()["checks"]["qdrant"].startswith("down")
    assert response.json()["checks"]["ollama"] == "ok"


def test_ready_is_503_when_collection_is_empty(monkeypatch):
    monkeypatch.setattr("src.main.qdrant_point_count", lambda s: 0)
    monkeypatch.setattr("src.main.ollama_has_model", lambda s: True)
    response = client.get("/ready")
    assert response.status_code == 503
    assert "run ingest" in response.json()["checks"]["qdrant"]


def test_ask_is_503_and_names_qdrant_when_search_fails(monkeypatch):
    monkeypatch.setattr("src.rag.ollama_embed", lambda s, t: FAKE_VECTOR)

    def qdrant_down(s, v, k):
        raise DependencyError("qdrant", "unreachable")

    monkeypatch.setattr("src.rag.qdrant_search", qdrant_down)
    response = client.post("/ask", json={"question": "What is FastAPI?"})
    assert response.status_code == 503
    assert response.json()["dependency"] == "qdrant"


def test_ask_is_503_and_names_ollama_when_embedding_fails(monkeypatch):
    def ollama_down(s, t):
        raise DependencyError("ollama", "unreachable")

    monkeypatch.setattr("src.rag.ollama_embed", ollama_down)
    response = client.post("/ask", json={"question": "What is FastAPI?"})
    assert response.status_code == 503
    assert response.json()["dependency"] == "ollama"


def test_ask_is_502_when_claude_fails(monkeypatch):
    monkeypatch.setattr("src.rag.ollama_embed", lambda s, t: FAKE_VECTOR)
    monkeypatch.setattr("src.rag.qdrant_search", lambda s, v, k: FAKE_HITS)

    def claude_down(s, sys, user):
        raise ClaudeError("rate limited")

    monkeypatch.setattr("src.rag.ask_claude", claude_down)
    response = client.post("/ask", json={"question": "What is FastAPI?"})
    assert response.status_code == 502


def test_ask_returns_answer_and_sources_built_by_code(monkeypatch):
    use_healthy_dependencies(monkeypatch)
    response = client.post("/ask", json={"question": "What is FastAPI?"})
    body = response.json()
    assert response.status_code == 200
    assert body["answer"] == "Type hints. [1]"
    # The source URL comes from the retrieved metadata, not from the model's text.
    assert body["sources"] == [
        {
            "n": 1,
            "url": "https://fastapi.tiangolo.com/tutorial/first-steps/",
            "title": "Tutorial > First Steps",
        }
    ]


def test_app_recovers_without_restart(monkeypatch):
    # First call fails, then Qdrant comes back. The same app object must recover.
    monkeypatch.setattr("src.rag.ollama_embed", lambda s, t: FAKE_VECTOR)

    def qdrant_down(s, v, k):
        raise DependencyError("qdrant", "unreachable")

    monkeypatch.setattr("src.rag.qdrant_search", qdrant_down)
    assert client.post("/ask", json={"question": "q"}).status_code == 503

    use_healthy_dependencies(monkeypatch)
    assert client.post("/ask", json={"question": "q"}).status_code == 200
