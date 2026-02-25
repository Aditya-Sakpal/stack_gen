# API Documentation

## Base URL

```
http://localhost:<port>
```

---

## Endpoints

### 1. POST `/query` — Route a Natural Language Query

Routes a user's natural language query to the appropriate agent (GitHub or Linear) and returns real data.

#### Request

**Headers:**
```
Content-Type: application/json
```

**Body:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `query` | string | Yes | The natural language query |
| `clarification_response` | string \| null | No | Answer to a previous clarification question |

#### Response

| Field | Type | Description |
|-------|------|-------------|
| `status` | string | One of: `success`, `clarification_needed`, `rejected`, `error` |
| `response` | string \| null | Formatted data from GitHub/Linear (when `status=success` or `rejected`) |
| `clarification_question` | string \| null | Follow-up question (when `status=clarification_needed`) |
| `error` | string \| null | Error details (when `status=error`) |

#### Status Codes

| Status | Meaning |
|--------|---------|
| `success` | Query answered with real API data |
| `clarification_needed` | System needs more info — check `clarification_question` |
| `rejected` | Query is out of scope — `response` will be "I cannot answer this question." |
| `error` | Something went wrong — check `error` field |

---

#### Example 1: GitHub Query (with specific user)

**Request:**
```json
{
  "query": "Show me <github-username>'s repositories on GitHub"
}
```

**Response:**
```json
{
  "status": "success",
  "response": "Found 86 repositories:\n\n- **my-app** (Python, 0 stars) — No description\n- **utils** (TypeScript, 0 stars) — No description\n...",
  "clarification_question": null,
  "error": null
}
```

---

#### Example 2: Linear Query (with specific user)

**Request:**
```json
{
  "query": "What issues are on Linear for <linear-username>?"
}
```

**Response:**
```json
{
  "status": "success",
  "response": "Found 4 issues:\n\n- Connect your tools [Todo] — Assigned to: Unassigned\n- Set up your teams [Todo] — Assigned to: Unassigned\n- Get familiar with Linear [Todo] — Assigned to: Unassigned\n- Import your data [Todo] — Assigned to: Unassigned",
  "clarification_question": null,
  "error": null
}
```

---

#### Example 3: Ambiguous Query (triggers clarification)

**Request:**
```json
{
  "query": "Show me open pull requests"
}
```

**Response:**
```json
{
  "status": "clarification_needed",
  "response": null,
  "clarification_question": "Could you please specify which user's pull requests you'd like to see? Also, which repository are you referring to?",
  "error": null
}
```

---

#### Example 4: Resolving Clarification

**Request:**
```json
{
  "query": "Show me open pull requests",
  "clarification_response": "<github-username>, repo my-project"
}
```

**Response:**
```json
{
  "status": "success",
  "response": "No pull requests found.",
  "clarification_question": null,
  "error": null
}
```

---

#### Example 5: Out-of-Scope Query

**Request:**
```json
{
  "query": "What's the weather today?"
}
```

**Response:**
```json
{
  "status": "rejected",
  "response": "I cannot answer this question.",
  "clarification_question": null,
  "error": null
}
```

---

#### Example 6: Linear Teams Query

**Request:**
```json
{
  "query": "What teams does <linear-username> have in Linear?"
}
```

**Response:**
```json
{
  "status": "success",
  "response": "Found 1 teams:\n\n- **MyTeam** (key: MT)",
  "clarification_question": null,
  "error": null
}
```

---

#### Example 7: GitHub Starred Repos

**Request:**
```json
{
  "query": "Show starred repos for <github-username>"
}
```

**Response:**
```json
{
  "status": "success",
  "response": "Found 12 starred repositories:\n\n- user1/repo-a\n- user2/repo-b\n...",
  "clarification_question": null,
  "error": null
}
```

---

### 2. GET `/health` — Health Check

Returns the service health status.

**Request:**
```
GET /health
```

**Response:**
```json
{
  "status": "ok"
}
```

---

## Supported Query Types

### GitHub Queries

| Action | Example Queries |
|--------|----------------|
| List repositories | "Show me \<github-username\>'s repos", "List \<github-username\> GitHub repositories" |
| Get issues | "Show open issues in \<github-username\>'s my-repo" |
| Get pull requests | "Show \<github-username\>'s open PRs in my-project" |
| Get starred repos | "What repos has \<github-username\> starred?" |

### Linear Queries

| Action | Example Queries |
|--------|----------------|
| List issues | "Show issues for \<linear-username\> on Linear" |
| List projects | "What projects does \<linear-username\> have?" |
| List teams | "Show Linear teams for \<linear-username\>" |

### Known Users

Users are configured dynamically via environment variables in `.env`. The system reads usernames from `GITHUB_USER1_USERNAME`, `GITHUB_USER2_USERNAME`, `LINEAR_USER1_USERNAME`, and `LINEAR_USER2_USERNAME`. The classifier prompt and Swagger documentation are built automatically from these values.

---

## Error Handling

| Scenario | Response Status | Details |
|----------|----------------|---------|
| Repo not found | `error` | `"GitHub API error: 404 Not Found"` |
| Bad credentials | `error` | `"Authentication failed"` |
| Linear API failure | `error` | `"Linear GraphQL error: ..."` |
| LLM parse failure | `rejected` | Falls back to out-of-scope |
| Network timeout | `error` | `"GitHub API error: timeout"` |

---

## Interactive Documentation

- **Swagger UI**: `http://localhost:<port>/docs`
- **ReDoc**: `http://localhost:<port>/redoc`
