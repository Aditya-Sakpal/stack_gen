import pytest
from utils.models import QueryRequest, QueryResponse


def test_query_request_basic():
    req = QueryRequest(query="Show me repos")
    assert req.query == "Show me repos"
    assert req.clarification_response is None


def test_query_request_with_clarification():
    req = QueryRequest(query="Show PRs", clarification_response="some-user")
    assert req.clarification_response == "some-user"


def test_query_request_requires_query():
    with pytest.raises(Exception):
        QueryRequest()


def test_query_response_success():
    resp = QueryResponse(status="success", response="Found 5 repos")
    assert resp.status == "success"
    assert resp.response == "Found 5 repos"
    assert resp.clarification_question is None
    assert resp.error is None


def test_query_response_clarification():
    resp = QueryResponse(
        status="clarification_needed",
        clarification_question="Which user?",
    )
    assert resp.status == "clarification_needed"
    assert resp.clarification_question == "Which user?"


def test_query_response_rejected():
    resp = QueryResponse(status="rejected", response="I cannot answer this question.")
    assert resp.status == "rejected"


def test_query_response_error():
    resp = QueryResponse(status="error", error="Something broke")
    assert resp.status == "error"
    assert resp.error == "Something broke"


def test_query_response_invalid_status():
    with pytest.raises(Exception):
        QueryResponse(status="invalid_status")
