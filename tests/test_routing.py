from unittest.mock import patch

from utils.graph import route_by_intent
from langgraph.graph import END


def test_route_github():
    state = {"intent": "github"}
    assert route_by_intent(state) == "github_agent"


def test_route_linear():
    state = {"intent": "linear"}
    assert route_by_intent(state) == "linear_agent"


def test_route_clarify():
    state = {"intent": "clarify"}
    assert route_by_intent(state) == END


def test_route_out_of_scope():
    state = {"intent": "out_of_scope"}
    assert route_by_intent(state) == "reject"


def test_route_none_intent():
    state = {}
    assert route_by_intent(state) == "reject"
