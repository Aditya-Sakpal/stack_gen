from unittest.mock import patch

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_out_of_scope_query():
    """Mock the graph to test API layer in isolation."""
    mock_result = {
        "intent": "out_of_scope",
        "agent_response": "I cannot answer this question.",
    }
    with patch("main.graph.invoke", return_value=mock_result):
        r = client.post("/query", json={"query": "What is the weather?"})
    data = r.json()
    assert data["status"] == "rejected"
    assert data["response"] == "I cannot answer this question."


def test_success_query():
    mock_result = {
        "intent": "github",
        "agent_response": "Found 5 repos",
    }
    with patch("main.graph.invoke", return_value=mock_result):
        r = client.post("/query", json={"query": "Show repos"})
    data = r.json()
    assert data["status"] == "success"
    assert data["response"] == "Found 5 repos"


def test_clarification_query():
    mock_result = {
        "intent": "clarify",
        "clarification_question": "Which user?",
    }
    with patch("main.graph.invoke", return_value=mock_result):
        r = client.post("/query", json={"query": "Show PRs"})
    data = r.json()
    assert data["status"] == "clarification_needed"
    assert data["clarification_question"] == "Which user?"


def test_error_query():
    mock_result = {
        "intent": "github",
        "error": "Repo not found",
    }
    with patch("main.graph.invoke", return_value=mock_result):
        r = client.post("/query", json={"query": "Show issues"})
    data = r.json()
    assert data["status"] == "error"
    assert data["error"] == "Repo not found"


def test_graph_exception():
    with patch("main.graph.invoke", side_effect=Exception("LLM timeout")):
        r = client.post("/query", json={"query": "anything"})
    data = r.json()
    assert data["status"] == "error"
    assert "LLM timeout" in data["error"]
