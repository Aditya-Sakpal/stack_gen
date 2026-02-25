import logging
import traceback

from utils.models import GraphState
from services.github_service import GitHubService

logger = logging.getLogger("agent_router.github_agent")


def run_github_agent(state: GraphState) -> dict:
    """LangGraph node: executes GitHub operations."""
    try:
        user = state.get("detected_user")
        action = state.get("action", "")
        params = state.get("params") or {}

        logger.info("GitHub agent: user=%s, action=%s, params=%s", user, action, params)

        try:
            service = GitHubService(user)
        except ValueError as e:
            logger.error("GitHub agent: unknown user %s", user)
            return {"error": str(e)}

        if action == "list_repos":
            data = service.list_repos()
            logger.info("GitHub agent: fetched %d repos", len(data))
            return {"agent_response": _format_repos(data)}

        elif action == "get_issues":
            repo_name = params.get("repo_name", "")
            if not repo_name:
                return {"error": "Repository name is required for fetching issues."}
            data = service.get_repo_issues(repo_name, params.get("state", "open"))
            logger.info("GitHub agent: fetched %d issues from %s", len(data), repo_name)
            return {"agent_response": _format_issues(data)}

        elif action == "get_prs":
            repo_name = params.get("repo_name", "")
            if not repo_name:
                return {"error": "Repository name is required for fetching pull requests."}
            data = service.get_repo_prs(repo_name, params.get("state", "open"))
            logger.info("GitHub agent: fetched %d PRs from %s", len(data), repo_name)
            return {"agent_response": _format_prs(data)}

        elif action == "get_stars":
            data = service.get_starred_repos()
            logger.info("GitHub agent: fetched %d starred repos", len(data))
            return {"agent_response": _format_stars(data)}

        else:
            logger.warning("GitHub agent: unknown action %s", action)
            return {"error": f"Unknown GitHub action: {action}"}

    except Exception:
        logger.error("run_github_agent failed:\n%s", traceback.format_exc())
        return {"error": f"GitHub agent error: {traceback.format_exc()}"}


def _format_repos(data: list[dict]) -> str:
    try:
        if not data:
            return "No repositories found."
        lines = [f"Found {len(data)} repositories:\n"]
        for r in data[:25]:
            lang = r.get("language") or "N/A"
            desc = r.get("description") or "No description"
            lines.append(f"- **{r['name']}** ({lang}, {r['stars']} stars) — {desc}")
        return "\n".join(lines)
    except Exception:
        logger.error("_format_repos failed:\n%s", traceback.format_exc())
        return "Error formatting repositories."


def _format_issues(data: list[dict]) -> str:
    try:
        if not data:
            return "No issues found."
        lines = [f"Found {len(data)} issues:\n"]
        for i in data[:25]:
            labels = ", ".join(i["labels"]) if i["labels"] else "no labels"
            lines.append(f"- #{i['number']} {i['title']} [{i['state']}] ({labels})")
        return "\n".join(lines)
    except Exception:
        logger.error("_format_issues failed:\n%s", traceback.format_exc())
        return "Error formatting issues."


def _format_prs(data: list[dict]) -> str:
    try:
        if not data:
            return "No pull requests found."
        lines = [f"Found {len(data)} pull requests:\n"]
        for pr in data[:25]:
            merged = " (merged)" if pr.get("merged") else ""
            lines.append(f"- PR #{pr['number']} {pr['title']} [{pr['state']}]{merged}")
        return "\n".join(lines)
    except Exception:
        logger.error("_format_prs failed:\n%s", traceback.format_exc())
        return "Error formatting pull requests."


def _format_stars(data: list[dict]) -> str:
    try:
        if not data:
            return "No starred repositories found."
        lines = [f"Found {len(data)} starred repositories:\n"]
        for r in data[:25]:
            lines.append(f"- {r['owner']}/{r['name']}")
        return "\n".join(lines)
    except Exception:
        logger.error("_format_stars failed:\n%s", traceback.format_exc())
        return "Error formatting starred repositories."
