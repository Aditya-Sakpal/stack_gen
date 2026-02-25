# Multi-Agent Query Routing System

An AI-powered multi-agent orchestration system that intelligently routes user queries to specialized GitHub and Linear agents using **LangGraph**, **FastAPI**, and **Claude Sonnet 4.6**.

## Architecture

```
User Query → FastAPI → LangGraph StateGraph
                            │
                        [classify] (Claude Sonnet 4.6)
                            │
              ┌─────────────┼─────────────┬──────────┐
              ▼             ▼             ▼          ▼
         GitHub Agent  Linear Agent    Reject    Clarify
              │             │             │          │
              ▼             ▼             ▼          ▼
         GitHub API    Linear API    "I cannot    Ask user
         (PyGithub)    (GraphQL)     answer"     for details
```

## Project Structure

```
├── main.py                  # FastAPI app (POST /query, GET /health)
├── config.py                # Environment config via pydantic-settings
├── utils/
│   ├── graph.py             # LangGraph StateGraph orchestrator
│   ├── models.py            # State schema + request/response models
│   ├── classifier.py        # LLM-based intent classification
│   └── cache.py             # In-memory TTL cache
├── agents/
│   ├── github_agent.py      # GitHub agent node
│   └── linear_agent.py      # Linear agent node
├── services/
│   ├── github_service.py    # PyGithub wrapper
│   └── linear_service.py    # Linear GraphQL client (httpx)
├── tests/                   # Unit tests
├── .env.example             # Environment template
├── requirements.txt         # Python dependencies
├── docs/
│   ├── IMPLEMENTATION.md    # Detailed implementation docs
│   └── API_DOCUMENTATION.md # Full API reference with examples
└── Dockerfile               # Docker containerization
```

## Supported Queries

### GitHub Agent
| Action | Example |
|--------|---------|
| List repositories | "Show me \<github-username\>'s repos on GitHub" |
| Get issues | "Show open issues in \<github-username\>'s my-project repo" |
| Get pull requests | "Show \<github-username\>'s open PRs in my-repo" |
| Get starred repos | "What repos has \<github-username\> starred?" |

### Linear Agent
| Action | Example |
|--------|---------|
| List issues | "Show issues for \<linear-username\> on Linear" |
| List projects | "What projects does \<linear-username\> have?" |
| List teams | "Show Linear teams for \<linear-username\>" |

### Known Users

Users are configured dynamically via environment variables in `.env`. See the setup section below.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Fill in your credentials in `.env`:

| Variable | Description |
|----------|-------------|
| `ANTHROPIC_API_KEY` | Anthropic API key for Claude |
| `GITHUB_USER1_USERNAME` | GitHub username for user 1 |
| `GITHUB_USER1_TOKEN` | GitHub PAT for user 1 |
| `GITHUB_USER2_USERNAME` | GitHub username for user 2 |
| `GITHUB_USER2_TOKEN` | GitHub PAT for user 2 |
| `LINEAR_USER1_USERNAME` | Linear username for user 1 |
| `LINEAR_USER1_API_KEY` | Linear API key for user 1 |
| `LINEAR_USER2_USERNAME` | Linear username for user 2 |
| `LINEAR_USER2_API_KEY` | Linear API key for user 2 |

### 3. Run the server

```bash
uvicorn main:app --reload --port <port>
```

Server starts at `http://localhost:<port>`.

## API Quick Reference

### POST /query

```bash
curl -X POST http://localhost:<port>/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Show me repos on GitHub for <username>"}'
```

**Response statuses:**

| Status | Meaning |
|--------|---------|
| `success` | Query answered with real API data |
| `clarification_needed` | System needs more info — check `clarification_question` |
| `rejected` | Out of scope — returns "I cannot answer this question." |
| `error` | Internal error — check `error` field |

**Clarification flow:** If `status=clarification_needed`, re-send with `clarification_response`:

```bash
curl -X POST http://localhost:<port>/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Show me open pull requests", "clarification_response": "<username>, repo my-project"}'
```

### GET /health

```bash
curl http://localhost:<port>/health
# {"status": "ok"}
```

## Documentation

| Resource | Location |
|----------|----------|
| Swagger UI | `http://localhost:<port>/docs` |
| ReDoc | `http://localhost:<port>/redoc` |
| API Reference | [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) |
| Implementation Details | [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md) |

## Assumptions & Limitations

- **MVP scope**: No production-grade error handling, retries, or rate limiting
- **Stateless API**: Clarification requires the client to re-send the original query with `clarification_response`
- **Two users per integration**: GitHub (2 users) and Linear (2 users), all configured via `.env`
- **Repo name required**: GitHub issue/PR queries need the repo name specified in the query
- **Workspace-level data**: Linear queries return data across the workspace the API key has access to
- **No conversation memory**: Each request is independent (no session state)
