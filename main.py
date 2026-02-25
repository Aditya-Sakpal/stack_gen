import logging
import time
import traceback

from fastapi import FastAPI, Request

from config import GITHUB_USERS, LINEAR_USERS
from utils.graph import graph
from utils.models import HealthResponse, QueryRequest, QueryResponse

# --- Logging setup ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("agent_router.api")


def _build_description() -> str:
    """Build the FastAPI description dynamically from configured users."""
    try:
        rows = ""
        for user in GITHUB_USERS:
            rows += f"| GitHub   | `{user}` |\n"
        for user in LINEAR_USERS:
            rows += f"| Linear   | `{user}` |\n"

        return f"""
## Multi-Agent Query Routing System

An AI-powered orchestration system that **intelligently routes** user queries to specialized agents:

- **GitHub Agent** — repositories, issues, pull requests, starred repos
- **Linear Agent** — issues, projects, teams

### How It Works

1. Send a natural language query to `POST /query`.
2. The system classifies the query using **Claude Sonnet 4.6** and routes it to the correct agent.
3. The agent fetches **real data** from the GitHub or Linear API and returns a formatted response.

### Query Flow

```
User Query → Classifier (LLM) → Route
                                   ├── GitHub Agent → GitHub API → Response
                                   ├── Linear Agent → Linear API → Response
                                   ├── Reject (out of scope) → "I cannot answer this question"
                                   └── Clarify → Ask user for more details
```

### Supported Users

| Platform | Username |
|----------|----------|
{rows}
### Clarification Flow

If the system can't determine which user to query, it returns a `clarification_needed` status.
Re-send the original query along with a `clarification_response` to resolve it.
"""
    except Exception:
        logger.error("_build_description failed:\n%s", traceback.format_exc())
        return "Multi-Agent Query Routing System"


DESCRIPTION = _build_description()

TAGS_METADATA = [
    {
        "name": "Query Routing",
        "description": "Core endpoint for routing natural language queries to GitHub or Linear agents.",
    },
    {
        "name": "System",
        "description": "System health and status endpoints.",
    },
]

app = FastAPI(
    title="Multi-Agent Query Router",
    description=DESCRIPTION,
    version="1.0.0",
    openapi_tags=TAGS_METADATA,
    contact={
        "name": "Stack Gen",
    },
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    try:
        start = time.time()
        response = await call_next(request)
        duration_ms = (time.time() - start) * 1000
        logger.info(
            "%s %s — %d (%.0fms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response
    except Exception:
        logger.error("log_requests middleware failed:\n%s", traceback.format_exc())
        raise


@app.post(
    "/query",
    response_model=QueryResponse,
    tags=["Query Routing"],
    summary="Route a natural language query",
    description=(
        "Accepts a natural language query and routes it to the appropriate agent "
        "(GitHub or Linear). Returns real API data, a clarification question, "
        "or a rejection for out-of-scope queries.\n\n"
        "**Supported query types:**\n"
        "- GitHub: repos, issues, pull requests, starred repos\n"
        "- Linear: issues, projects, teams\n\n"
        "**Clarification flow:** If the response has `status: clarification_needed`, "
        "re-send the same query with the `clarification_response` field filled in."
    ),
    responses={
        200: {
            "description": "Query processed successfully",
            "content": {
                "application/json": {
                    "examples": {
                        "success_github": {
                            "summary": "GitHub repos fetched",
                            "value": {
                                "status": "success",
                                "response": "Found 5 repositories:\n\n- **my-app** (Python, 12 stars) — Web app\n- **utils** (JS, 3 stars) — Utilities",
                                "clarification_question": None,
                                "error": None,
                            },
                        },
                        "success_linear": {
                            "summary": "Linear issues fetched",
                            "value": {
                                "status": "success",
                                "response": "Found 3 issues:\n\n- Setup CI/CD [In Progress] — Assigned to: Alice\n- Fix login bug [Todo] — Assigned to: Bob",
                                "clarification_question": None,
                                "error": None,
                            },
                        },
                        "clarification_needed": {
                            "summary": "Ambiguous query — needs clarification",
                            "value": {
                                "status": "clarification_needed",
                                "response": None,
                                "clarification_question": "Which user's pull requests would you like to see?",
                                "error": None,
                            },
                        },
                        "rejected": {
                            "summary": "Out-of-scope query rejected",
                            "value": {
                                "status": "rejected",
                                "response": "I cannot answer this question.",
                                "clarification_question": None,
                                "error": None,
                            },
                        },
                        "error": {
                            "summary": "Internal error",
                            "value": {
                                "status": "error",
                                "response": None,
                                "clarification_question": None,
                                "error": "GitHub API error: Repository not found",
                            },
                        },
                    }
                }
            },
        }
    },
)
async def handle_query(request: QueryRequest):
    try:
        logger.info("Incoming query: %s", request.query)

        initial_state = {
            "user_query": request.query,
            "clarification_response": request.clarification_response,
        }

        try:
            result = graph.invoke(initial_state)
        except Exception as e:
            logger.error("Graph invocation failed:\n%s", traceback.format_exc())
            return QueryResponse(status="error", error=str(e))

        status = result.get("intent")
        if status == "clarify":
            logger.info("Result: clarification_needed")
            return QueryResponse(
                status="clarification_needed",
                clarification_question=result.get("clarification_question"),
            )

        if result.get("error"):
            logger.warning("Result: error — %s", result["error"])
            return QueryResponse(status="error", error=result["error"])

        if status == "out_of_scope":
            logger.info("Result: rejected (out of scope)")
            return QueryResponse(status="rejected", response=result.get("agent_response"))

        logger.info("Result: success")
        return QueryResponse(status="success", response=result.get("agent_response"))
    except Exception:
        logger.error("handle_query failed:\n%s", traceback.format_exc())
        return QueryResponse(status="error", error="Internal server error")


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"],
    summary="Health check",
    description="Returns the health status of the service. Use this to verify the API is running.",
    responses={
        200: {
            "description": "Service is healthy",
            "content": {
                "application/json": {
                    "example": {"status": "ok"}
                }
            },
        }
    },
)
async def health():
    try:
        return {"status": "ok"}
    except Exception:
        logger.error("health check failed:\n%s", traceback.format_exc())
        return {"status": "error"}
