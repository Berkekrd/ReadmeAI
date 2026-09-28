from __future__ import annotations

import asyncio
import re

import httpx

from app.core.config import settings
from app.core.exceptions import (
    GitHubError,
    GitHubRateLimitError,
    InvalidRepoUrlError,
    RepoNotFoundError,
)

# Files whose contents tell the LLM how the project is installed, run and built.
KEY_FILE_NAMES: frozenset[str] = frozenset(
    {
        "package.json",
        "requirements.txt",
        "pyproject.toml",
        "setup.py",
        "setup.cfg",
        "Pipfile",
        "go.mod",
        "Cargo.toml",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "composer.json",
        "Gemfile",
        "Dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        "compose.yml",
        "compose.yaml",
        "Makefile",
        ".env.example",
    }
)


def select_key_files(file_tree: list[str], limit: int) -> list[str]:
    """Pick manifest files, preferring the shallowest paths (root first)."""
    candidates = [p for p in file_tree if p.rsplit("/", 1)[-1] in KEY_FILE_NAMES and p.count("/") <= 2]
    return sorted(candidates, key=lambda p: (p.count("/"), p))[:limit]


class GitHubService:
    BASE_URL = "https://api.github.com"
    _MAX_TREE_FILES = 300
    _MAX_KEY_FILES = 8
    _MAX_FILE_CHARS = 3000
    _MAX_README_CHARS = 6000

    def __init__(self) -> None:
        headers: dict[str, str] = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"
        self._headers = headers

    @staticmethod
    def parse_url(url: str) -> tuple[str, str]:
        cleaned = url.strip().rstrip("/").removesuffix(".git")
        match = re.search(r"github\.com/([\w.-]+)/([\w.-]+)", cleaned)
        if not match:
            raise InvalidRepoUrlError(f"Cannot parse GitHub URL: {url!r}")
        return match.group(1), match.group(2).removesuffix(".git")

    @staticmethod
    def _raise_for_status(resp: httpx.Response, repo: str) -> None:
        if resp.status_code == 404:
            raise RepoNotFoundError(repo)
        if resp.status_code in (403, 429) and resp.headers.get("x-ratelimit-remaining") == "0":
            raise GitHubRateLimitError()
        if resp.status_code != 200:
            raise GitHubError(f"GitHub API error {resp.status_code}", resp.status_code)

    async def get_repo(self, client: httpx.AsyncClient, owner: str, repo: str) -> dict:
        resp = await client.get(f"/repos/{owner}/{repo}")
        self._raise_for_status(resp, f"{owner}/{repo}")
        return resp.json()

    async def get_file_tree(self, client: httpx.AsyncClient, owner: str, repo: str, branch: str) -> list[str]:
        resp = await client.get(f"/repos/{owner}/{repo}/git/trees/{branch}", params={"recursive": "1"})
        if resp.status_code != 200:
            return []
        items = resp.json().get("tree", [])
        return [i["path"] for i in items if i["type"] == "blob"]

    async def get_raw_file(self, client: httpx.AsyncClient, owner: str, repo: str, path: str) -> str | None:
        resp = await client.get(
            f"/repos/{owner}/{repo}/contents/{path}",
            headers={"Accept": "application/vnd.github.raw+json"},
        )
        return resp.text if resp.status_code == 200 else None

    async def get_readme(self, client: httpx.AsyncClient, owner: str, repo: str) -> str | None:
        resp = await client.get(
            f"/repos/{owner}/{repo}/readme",
            headers={"Accept": "application/vnd.github.raw+json"},
        )
        return resp.text[: self._MAX_README_CHARS] if resp.status_code == 200 else None

    async def fetch_all(self, owner: str, repo: str) -> dict:
        async with httpx.AsyncClient(
            base_url=self.BASE_URL, headers=self._headers, timeout=20, follow_redirects=True
        ) as client:
            repo_data = await self.get_repo(client, owner, repo)
            branch = repo_data.get("default_branch", "main")

            full_tree, readme = await asyncio.gather(
                self.get_file_tree(client, owner, repo, branch),
                self.get_readme(client, owner, repo),
            )

            key_paths = select_key_files(full_tree, self._MAX_KEY_FILES)
            contents = await asyncio.gather(*(self.get_raw_file(client, owner, repo, p) for p in key_paths))

        key_files = {
            path: text[: self._MAX_FILE_CHARS]
            for path, text in zip(key_paths, contents, strict=True)
            if text is not None
        }
        return {
            "repo": repo_data,
            "file_tree": full_tree[: self._MAX_TREE_FILES],
            "readme": readme,
            "key_files": key_files,
        }
