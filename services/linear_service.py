import logging
import traceback

import httpx
from config import LINEAR_USERS
from utils import cache

logger = logging.getLogger("agent_router.linear_service")

LINEAR_API_URL = "https://api.linear.app/graphql"


class LinearService:
    def __init__(self, username: str):
        token = LINEAR_USERS.get(username)
        if not token:
            raise ValueError(f"Unknown Linear user: {username}")
        self.username = username
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": token,
        }

    def _execute(self, query: str, variables: dict | None = None) -> dict:
        try:
            payload = {"query": query}
            if variables:
                payload["variables"] = variables
            resp = httpx.post(
                LINEAR_API_URL, json=payload, headers=self.headers, timeout=15
            )
            resp.raise_for_status()
            data = resp.json()
            if "errors" in data:
                raise Exception(f"Linear GraphQL error: {data['errors']}")
            return data["data"]
        except Exception:
            logger.error("_execute failed:\n%s", traceback.format_exc())
            raise

    def get_issues(self, limit: int = 20) -> list[dict]:
        try:
            cache_key = f"linear:issues:{self.username}:{limit}"
            cached = cache.get(cache_key)
            if cached is not None:
                logger.info("Returning cached issues for %s", self.username)
                return cached

            query = """
            query($limit: Int) {
                issues(first: $limit) {
                    nodes {
                        id
                        title
                        state { name }
                        assignee { name }
                        priority
                        createdAt
                    }
                }
            }
            """
            data = self._execute(query, {"limit": limit})
            result = [
                {
                    "id": n["id"],
                    "title": n["title"],
                    "state": n["state"]["name"] if n.get("state") else None,
                    "assignee": n["assignee"]["name"] if n.get("assignee") else None,
                    "priority": n["priority"],
                    "created_at": n["createdAt"],
                }
                for n in data["issues"]["nodes"]
            ]
            cache.set(cache_key, result)
            return result
        except Exception:
            logger.error("get_issues failed:\n%s", traceback.format_exc())
            raise

    def get_projects(self) -> list[dict]:
        try:
            cache_key = f"linear:projects:{self.username}"
            cached = cache.get(cache_key)
            if cached is not None:
                logger.info("Returning cached projects for %s", self.username)
                return cached

            query = """
            query {
                projects {
                    nodes {
                        id
                        name
                        state
                        startDate
                        targetDate
                    }
                }
            }
            """
            data = self._execute(query)
            result = [
                {
                    "id": n["id"],
                    "name": n["name"],
                    "state": n["state"],
                    "start_date": n.get("startDate"),
                    "target_date": n.get("targetDate"),
                }
                for n in data["projects"]["nodes"]
            ]
            cache.set(cache_key, result)
            return result
        except Exception:
            logger.error("get_projects failed:\n%s", traceback.format_exc())
            raise

    def get_teams(self) -> list[dict]:
        try:
            cache_key = f"linear:teams:{self.username}"
            cached = cache.get(cache_key)
            if cached is not None:
                logger.info("Returning cached teams for %s", self.username)
                return cached

            query = """
            query {
                teams {
                    nodes {
                        id
                        name
                        key
                    }
                }
            }
            """
            data = self._execute(query)
            result = [
                {
                    "id": n["id"],
                    "name": n["name"],
                    "key": n["key"],
                }
                for n in data["teams"]["nodes"]
            ]
            cache.set(cache_key, result)
            return result
        except Exception:
            logger.error("get_teams failed:\n%s", traceback.format_exc())
            raise
