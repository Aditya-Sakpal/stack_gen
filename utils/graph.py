import logging
import traceback

from langgraph.graph import StateGraph, START, END

from utils.models import GraphState
from utils.classifier import classify_query
from agents.github_agent import run_github_agent
from agents.linear_agent import run_linear_agent

logger = logging.getLogger("agent_router.graph")


def reject_query(state: GraphState) -> dict:
    """LangGraph node: rejects out-of-scope queries."""
    try:
        logger.info("Rejecting out-of-scope query")
        return {"agent_response": "I cannot answer this question."}
    except Exception:
        logger.error("reject_query failed:\n%s", traceback.format_exc())
        return {"error": "Failed to reject query"}


def route_by_intent(state: GraphState) -> str:
    """Conditional edge: routes to the appropriate node based on classified intent."""
    try:
        intent = state.get("intent")
        if intent == "github":
            logger.info("Routing to GitHub agent")
            return "github_agent"
        elif intent == "linear":
            logger.info("Routing to Linear agent")
            return "linear_agent"
        elif intent == "clarify":
            logger.info("Clarification needed — returning to user")
            return END
        else:
            logger.info("Intent=%s — routing to reject", intent)
            return "reject"
    except Exception:
        logger.error("route_by_intent failed:\n%s", traceback.format_exc())
        return "reject"


# Build the graph
builder = StateGraph(GraphState)

builder.add_node("classify", classify_query)
builder.add_node("github_agent", run_github_agent)
builder.add_node("linear_agent", run_linear_agent)
builder.add_node("reject", reject_query)

builder.add_edge(START, "classify")
builder.add_conditional_edges(
    "classify",
    route_by_intent,
    {
        "github_agent": "github_agent",
        "linear_agent": "linear_agent",
        "reject": "reject",
        END: END,
    },
)
builder.add_edge("github_agent", END)
builder.add_edge("linear_agent", END)
builder.add_edge("reject", END)

graph = builder.compile()
