import json
import logging
import traceback

from langchain_anthropic import ChatAnthropic
from config import settings, GITHUB_USERS, LINEAR_USERS
from utils.models import GraphState

logger = logging.getLogger("agent_router.classifier")

llm = ChatAnthropic(
    model="claude-sonnet-4-6",
    api_key=settings.ANTHROPIC_API_KEY,
    temperature=0,
    max_tokens=512,
)


def _build_classification_prompt() -> str:
    """Build the classification prompt dynamically from configured users."""
    try:
        github_users = ", ".join(GITHUB_USERS.keys())
        linear_users = ", ".join(LINEAR_USERS.keys())

        return f"""You are a query classifier for a multi-agent system.

You have access to two integrations:

1. **GitHub** — for queries about repositories, issues, pull requests, stars, code.
   Known GitHub users: {github_users}

2. **Linear** — for queries about issues, projects, teams, sprints, task management.
   Known Linear users: {linear_users}

Analyze the user's query and return a JSON object with exactly these fields:

{{
  "intent": "github" | "linear" | "out_of_scope" | "clarify",
  "user": "<exact username from the known users list, or null>",
  "confidence": <float 0.0–1.0>,
  "clarification_question": "<question to ask if intent is clarify, else null>",
  "action": "<one of: list_repos, get_issues, get_prs, get_stars, get_projects, get_teams>",
  "params": {{<extracted parameters, e.g. {{"repo_name": "my-repo", "state": "open"}}>}}
}}

Rules:
- If the query mentions a user by name or username, map it to the exact known username.
- If the query is about GitHub but no user is specified and it could apply to multiple users, set intent to "clarify".
- If the query is about Linear but no user is specified and it could apply to multiple users, set intent to "clarify".
- If the query is unrelated to GitHub or Linear, set intent to "out_of_scope".
- When intent is "out_of_scope", action and params can be null.
- If the user previously provided a clarification response, use it to resolve the ambiguity.
- For queries about "my repos/issues/PRs" without specifying a user, set intent to "clarify".

Return ONLY valid JSON. No markdown, no explanation."""
    except Exception:
        logger.error("_build_classification_prompt failed:\n%s", traceback.format_exc())
        raise


CLASSIFICATION_PROMPT = _build_classification_prompt()


def classify_query(state: GraphState) -> dict:
    """LangGraph node: classifies the user query."""
    try:
        query = state["user_query"]
        clarification = state.get("clarification_response")

        logger.info("Classifying query: %s", query)
        if clarification:
            logger.info("Clarification provided: %s", clarification)

        user_message = f"Query: {query}"
        if clarification:
            user_message += f"\nUser's clarification: {clarification}"

        response = llm.invoke([
            {"role": "system", "content": CLASSIFICATION_PROMPT},
            {"role": "user", "content": user_message},
        ])

        try:
            result = json.loads(response.content)
        except json.JSONDecodeError:
            logger.error("Failed to parse classifier JSON: %s", response.content)
            return {
                "intent": "out_of_scope",
                "agent_response": "I cannot answer this question.",
                "error": "Failed to parse classifier response",
            }

        logger.info(
            "Classification result: intent=%s, user=%s, action=%s, confidence=%.2f",
            result.get("intent"),
            result.get("user"),
            result.get("action"),
            result.get("confidence", 0.0),
        )

        return {
            "intent": result.get("intent", "out_of_scope"),
            "detected_user": result.get("user"),
            "confidence": result.get("confidence", 0.0),
            "clarification_question": result.get("clarification_question"),
            "action": result.get("action"),
            "params": result.get("params", {}),
        }
    except Exception:
        logger.error("classify_query failed:\n%s", traceback.format_exc())
        return {
            "intent": "out_of_scope",
            "agent_response": "I cannot answer this question.",
            "error": "Classification failed due to an internal error",
        }
