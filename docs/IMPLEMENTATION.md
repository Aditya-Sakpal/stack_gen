# Implementation Documentation

## 1. System Architecture

### Overview

The system is a **multi-agent query routing engine** built with:

- **LangGraph** — Stateful graph orchestration for agent routing
- **FastAPI** — REST API interface
- **Anthropic Claude Sonnet 4.6** — LLM for intelligent query classification
- **PyGithub** — GitHub REST API integration
- **httpx** — HTTP client for Linear GraphQL API

### Architecture Diagram

```
                    ┌─────────────────────┐
                    │   FastAPI (main.py)  │
                    │   POST /query        │
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │  LangGraph Engine    │
                    │  (graph.py)          │
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │  Classifier Node     │
                    │  (classifier.py)     │
                    │  Claude Sonnet 4.6   │
                    └──────────┬──────────┘
                               │
              ┌────────────────┼────────────────┬───────────┐
              ▼                ▼                ▼           ▼
     ┌────────────┐   ┌────────────┐   ┌──────────┐  ┌─────────┐
     │  GitHub    │   │  Linear    │   │  Reject  │  │ Clarify │
     │  Agent     │   │  Agent     │   │  Node    │  │ (→ END) │
     └─────┬──────┘   └─────┬──────┘   └──────────┘  └─────────┘
           │                 │
     ┌─────▼──────┐   ┌─────▼──────┐
     │  GitHub    │   │  Linear    │
     │  Service   │   │  Service   │
     │  (PyGithub)│   │  (GraphQL) │
     └────────────┘   └────────────┘
```

### LangGraph State Flow

```
START → classify → [conditional edge]
                      ├── intent="github"      → github_agent → END
                      ├── intent="linear"      → linear_agent → END
                      ├── intent="out_of_scope" → reject       → END
                      └── intent="clarify"     → END (returns question)
```

**Key design choice:** The graph is **acyclic**. Clarification loops are handled at the HTTP layer — the client re-sends the original query along with a `clarification_response`.

---

## 2. File-by-File Breakdown

### `config.py` — Configuration Management

- Uses `pydantic-settings` to load `.env` variables into a typed `Settings` class
- Validates all required credentials on startup (fails fast if missing)
- Single `settings` instance imported throughout the app

### `models.py` — Data Models

- `GraphState` (TypedDict) — The LangGraph state schema shared across all nodes
- `QueryRequest` (Pydantic) — FastAPI request body with Swagger examples
- `QueryResponse` (Pydantic) — Structured response with status enum
- `HealthResponse` (Pydantic) — Health check response

### `classifier.py` — LLM Intent Classification

- **Single LLM call** extracts: intent, user, action, params, confidence
- Uses a structured system prompt that outputs JSON
- Handles JSON parse failures gracefully (falls back to `out_of_scope`)
- Temperature set to 0 for deterministic classification

**Classification output schema:**
```json
{
  "intent": "github | linear | out_of_scope | clarify",
  "user": "exact username or null",
  "confidence": 0.0-1.0,
  "clarification_question": "question or null",
  "action": "list_repos | get_issues | get_prs | get_stars | get_projects | get_teams",
  "params": {"repo_name": "...", "state": "open"}
}
```

### `graph.py` — LangGraph Orchestration

- Defines the `StateGraph` with 4 nodes: `classify`, `github_agent`, `linear_agent`, `reject`
- `route_by_intent()` — Conditional edge function that reads `state.intent` to pick the next node
- Compiles to a `CompiledStateGraph` used by FastAPI

### `agents/github_agent.py` — GitHub Agent

- Reads `action` and `params` from state (set by classifier)
- Dispatches to the appropriate `GitHubService` method
- Formats results into human-readable text
- Supported actions: `list_repos`, `get_issues`, `get_prs`, `get_stars`

### `agents/linear_agent.py` — Linear Agent

- Same pattern as GitHub agent
- Supported actions: `get_issues`, `get_projects`, `get_teams`

### `services/github_service.py` — GitHub API Layer

- Uses **PyGithub** for typed GitHub REST API v3 interactions
- Per-user authentication via PAT token lookup
- Methods: `list_repos()`, `get_repo_issues()`, `get_repo_prs()`, `get_starred_repos()`

### `services/linear_service.py` — Linear API Layer

- Uses **httpx** for GraphQL calls to `https://api.linear.app/graphql`
- `_execute()` helper centralizes query execution + error handling
- Methods: `get_issues()`, `get_projects()`, `get_teams()`

### `main.py` — FastAPI Application

- `POST /query` — Main routing endpoint with full Swagger documentation
- `GET /health` — Health check
- Handles graph invocation and maps state results to HTTP responses
- Manages the clarification flow at the API level

---

## 3. Routing Logic

### Intent Classification

The classifier uses a **single Claude Sonnet 4.6 call** to determine:

1. **Intent** — Which domain the query belongs to (`github`, `linear`, `out_of_scope`, `clarify`)
2. **User** — Which specific user's integration to use
3. **Action** — What operation to perform (e.g., `list_repos`, `get_issues`)
4. **Params** — Extracted parameters (e.g., repo name, state filter)

### User Resolution

| Scenario | Behavior |
|----------|----------|
| User explicitly named | Maps to exact known username |
| No user mentioned, single option | May default or ask for clarification |
| No user mentioned, ambiguous | Returns `clarify` intent with question |
| Unknown user mentioned | Falls back to clarification |

### Clarification Flow (Sequence)

```
Client                          Server
  │                                │
  │  POST /query                   │
  │  {"query": "Show PRs"}        │
  │ ─────────────────────────────► │
  │                                │  Classifier: intent=clarify
  │  {"status": "clarification_   │
  │   needed", "clarification_    │
  │   question": "Which user?"}   │
  │ ◄───────────────────────────── │
  │                                │
  │  POST /query                   │
  │  {"query": "Show PRs",        │
  │   "clarification_response":   │
  │   "<username>, repo xyz"}     │
  │ ─────────────────────────────► │
  │                                │  Classifier: intent=github
  │  {"status": "success",        │  Agent: fetches data
  │   "response": "Found 3 PRs"}  │
  │ ◄───────────────────────────── │
```

---

## 4. Error Handling

| Layer | Location | Strategy |
|-------|----------|----------|
| Service | `github_service.py`, `linear_service.py` | Raises exceptions on API failures |
| Agent | `agents/*.py` | Catches exceptions, writes to `state["error"]` |
| API | `main.py` | Checks `state["error"]`, returns `QueryResponse(status="error")` |
| Classifier | `classifier.py` | JSON parse failure → falls back to `out_of_scope` |

---

## 5. Adding New Integrations

To add a new integration (e.g., Slack):

1. **Create service**: `services/slack_service.py` with API wrapper methods
2. **Create agent**: `agents/slack_agent.py` with a `run_slack_agent(state)` node function
3. **Update classifier prompt** in `classifier.py` — add Slack to the known integrations list
4. **Update graph** in `graph.py`:
   - `builder.add_node("slack_agent", run_slack_agent)`
   - Add `"slack_agent": "slack_agent"` to conditional edges
   - `builder.add_edge("slack_agent", END)`
5. **Update `route_by_intent()`** to handle `intent == "slack"`
6. **Add credentials** to `config.py` and `.env`

### Adding New Users

1. Add new username + token env vars to `.env` and the `Settings` class in `config.py`
2. Add a new entry to the `GITHUB_USERS` or `LINEAR_USERS` dict in `config.py`
3. The classifier prompt and Swagger docs update automatically (built dynamically from config)
