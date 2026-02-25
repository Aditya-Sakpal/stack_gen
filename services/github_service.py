import logging
import traceback

from github import Github
from config import GITHUB_USERS
from utils import cache

logger = logging.getLogger("agent_router.github_service")


class GitHubService:
    def __init__(self, username: str):
        token = GITHUB_USERS.get(username)
        if not token:
            raise ValueError(f"Unknown GitHub user: {username}")
        self.client = Github(token)
        self.username = username

    def list_repos(self) -> list[dict]:
        try:
            cache_key = f"github:repos:{self.username}"
            cached = cache.get(cache_key)
            if cached is not None:
                logger.info("Returning cached repos for %s", self.username)
                return cached

            user = self.client.get_user(self.username)
            result = [
                {
                    "name": r.name,
                    "url": r.html_url,
                    "stars": r.stargazers_count,
                    "description": r.description,
                    "language": r.language,
                }
                for r in user.get_repos()
            ]
            cache.set(cache_key, result)
            return result
        except Exception:
            logger.error("list_repos failed:\n%s", traceback.format_exc())
            raise

    def get_repo_issues(self, repo_name: str, state: str = "open") -> list[dict]:
        try:
            cache_key = f"github:issues:{self.username}:{repo_name}:{state}"
            cached = cache.get(cache_key)
            if cached is not None:
                logger.info("Returning cached issues for %s/%s", self.username, repo_name)
                return cached

            repo = self.client.get_repo(f"{self.username}/{repo_name}")
            result = [
                {
                    "number": i.number,
                    "title": i.title,
                    "state": i.state,
                    "created_at": str(i.created_at),
                    "labels": [label.name for label in i.labels],
                }
                for i in repo.get_issues(state=state)
            ]
            cache.set(cache_key, result)
            return result
        except Exception:
            logger.error("get_repo_issues failed:\n%s", traceback.format_exc())
            raise

    def get_repo_prs(self, repo_name: str, state: str = "open") -> list[dict]:
        try:
            cache_key = f"github:prs:{self.username}:{repo_name}:{state}"
            cached = cache.get(cache_key)
            if cached is not None:
                logger.info("Returning cached PRs for %s/%s", self.username, repo_name)
                return cached

            repo = self.client.get_repo(f"{self.username}/{repo_name}")
            result = [
                {
                    "number": pr.number,
                    "title": pr.title,
                    "state": pr.state,
                    "created_at": str(pr.created_at),
                    "merged": pr.merged,
                }
                for pr in repo.get_pulls(state=state)
            ]
            cache.set(cache_key, result)
            return result
        except Exception:
            logger.error("get_repo_prs failed:\n%s", traceback.format_exc())
            raise

    def get_starred_repos(self) -> list[dict]:
        try:
            cache_key = f"github:stars:{self.username}"
            cached = cache.get(cache_key)
            if cached is not None:
                logger.info("Returning cached starred repos for %s", self.username)
                return cached

            user = self.client.get_user(self.username)
            result = [
                {
                    "name": r.name,
                    "url": r.html_url,
                    "owner": r.owner.login,
                }
                for r in user.get_starred()
            ]
            cache.set(cache_key, result)
            return result
        except Exception:
            logger.error("get_starred_repos failed:\n%s", traceback.format_exc())
            raise
