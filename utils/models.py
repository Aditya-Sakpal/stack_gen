from typing import Literal, Optional, TypedDict

from pydantic import BaseModel, Field


# --- LangGraph State ---

class GraphState(TypedDict, total=False):
    user_query: str
    clarification_response: Optional[str]

    # Set by classifier
    intent: Optional[Literal["github", "linear", "out_of_scope", "clarify"]]
    detected_user: Optional[str]
    confidence: Optional[float]
    clarification_question: Optional[str]
    action: Optional[str]
    params: Optional[dict]

    # Set by agents
    agent_response: Optional[str]
    error: Optional[str]


# --- FastAPI Request / Response ---

class QueryRequest(BaseModel):
    """Request body for the query routing endpoint."""

    query: str = Field(
        ...,
        description="The natural language query to route to the appropriate agent.",
        json_schema_extra={
            "examples": [
                "Show me <github-username>'s repositories on GitHub",
                "What issues are assigned in Linear for <linear-username>?",
                "Show me open pull requests",
                "What's the weather today?",
            ]
        },
    )
    clarification_response: Optional[str] = Field(
        default=None,
        description=(
            "User's response to a previous clarification question. "
            "Send this along with the original query to resolve ambiguity. "
            "Leave null for first-time queries."
        ),
        json_schema_extra={
            "examples": ["<username>", "<username>, repo my-project"]
        },
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "query": "Show me repos on GitHub for <username>",
                    "clarification_response": None,
                },
                {
                    "query": "Show me open pull requests",
                    "clarification_response": "<username>, repo my-project",
                },
            ]
        }
    }


class QueryResponse(BaseModel):
    """Response from the query routing system."""

    status: Literal["success", "clarification_needed", "rejected", "error"] = Field(
        ...,
        description=(
            "Result status. "
            "'success' = query answered with data. "
            "'clarification_needed' = system needs more info from user. "
            "'rejected' = query is out of scope. "
            "'error' = an internal error occurred."
        ),
    )
    response: Optional[str] = Field(
        default=None,
        description="The formatted response with data from GitHub or Linear. Present when status is 'success' or 'rejected'.",
    )
    clarification_question: Optional[str] = Field(
        default=None,
        description="A follow-up question asking the user to clarify their query. Present when status is 'clarification_needed'.",
    )
    error: Optional[str] = Field(
        default=None,
        description="Error details. Present when status is 'error'.",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "status": "success",
                    "response": "Found 5 repositories:\n\n- **my-app** (Python, 12 stars) — A web application\n- **utils** (JavaScript, 3 stars) — Utility library",
                    "clarification_question": None,
                    "error": None,
                },
                {
                    "status": "clarification_needed",
                    "response": None,
                    "clarification_question": "Which user's pull requests would you like to see?",
                    "error": None,
                },
                {
                    "status": "rejected",
                    "response": "I cannot answer this question.",
                    "clarification_question": None,
                    "error": None,
                },
            ]
        }
    }


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(
        ...,
        description="Service health status.",
        json_schema_extra={"examples": ["ok"]},
    )
