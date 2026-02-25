import logging
import traceback

from utils.models import GraphState
from services.linear_service import LinearService

logger = logging.getLogger("agent_router.linear_agent")


def run_linear_agent(state: GraphState) -> dict:
    """LangGraph node: executes Linear operations."""
    try:
        user = state.get("detected_user")
        action = state.get("action", "")

        logger.info("Linear agent: user=%s, action=%s", user, action)

        try:
            service = LinearService(user)
        except ValueError as e:
            logger.error("Linear agent: unknown user %s", user)
            return {"error": str(e)}

        if action == "get_issues":
            data = service.get_issues()
            logger.info("Linear agent: fetched %d issues", len(data))
            return {"agent_response": _format_issues(data)}

        elif action == "get_projects":
            data = service.get_projects()
            logger.info("Linear agent: fetched %d projects", len(data))
            return {"agent_response": _format_projects(data)}

        elif action == "get_teams":
            data = service.get_teams()
            logger.info("Linear agent: fetched %d teams", len(data))
            return {"agent_response": _format_teams(data)}

        else:
            logger.warning("Linear agent: unknown action %s", action)
            return {"error": f"Unknown Linear action: {action}"}

    except Exception:
        logger.error("run_linear_agent failed:\n%s", traceback.format_exc())
        return {"error": f"Linear agent error: {traceback.format_exc()}"}


def _format_issues(data: list[dict]) -> str:
    try:
        if not data:
            return "No issues found."
        lines = [f"Found {len(data)} issues:\n"]
        for i in data[:25]:
            assignee = i.get("assignee") or "Unassigned"
            state = i.get("state") or "Unknown"
            lines.append(f"- {i['title']} [{state}] — Assigned to: {assignee}")
        return "\n".join(lines)
    except Exception:
        logger.error("_format_issues failed:\n%s", traceback.format_exc())
        return "Error formatting issues."


def _format_projects(data: list[dict]) -> str:
    try:
        if not data:
            return "No projects found."
        lines = [f"Found {len(data)} projects:\n"]
        for p in data[:25]:
            target = p.get("target_date") or "No target date"
            lines.append(f"- **{p['name']}** [{p.get('state', 'Unknown')}] — Target: {target}")
        return "\n".join(lines)
    except Exception:
        logger.error("_format_projects failed:\n%s", traceback.format_exc())
        return "Error formatting projects."


def _format_teams(data: list[dict]) -> str:
    try:
        if not data:
            return "No teams found."
        lines = [f"Found {len(data)} teams:\n"]
        for t in data[:25]:
            lines.append(f"- **{t['name']}** (key: {t['key']})")
        return "\n".join(lines)
    except Exception:
        logger.error("_format_teams failed:\n%s", traceback.format_exc())
        return "Error formatting teams."
