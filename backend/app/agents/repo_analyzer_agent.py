from __future__ import annotations

import re

from app.agents.base import BaseAgent
from app.schemas.readme import RepoAnalysis, RepoMetadata

# Matched against each file path individually.
_PATH_PATTERNS: dict[str, list[str]] = {
    "Python": [r"\.py$", r"(^|/)requirements.*\.txt$", r"(^|/)pyproject\.toml$", r"(^|/)setup\.py$"],
    "JavaScript": [r"\.m?js$", r"(^|/)package\.json$"],
    "TypeScript": [r"\.tsx?$", r"(^|/)tsconfig\.json$"],
    "Next.js": [r"(^|/)next\.config\.(js|mjs|ts)$"],
    "Vue": [r"\.vue$"],
    "Svelte": [r"\.svelte$"],
    "Docker": [r"(^|/)Dockerfile$", r"(^|/)(docker-)?compose\.ya?ml$"],
    "Go": [r"\.go$", r"(^|/)go\.mod$"],
    "Rust": [r"\.rs$", r"(^|/)Cargo\.toml$"],
    "Java": [r"\.java$", r"(^|/)pom\.xml$", r"(^|/)build\.gradle(\.kts)?$"],
    "Kotlin": [r"\.kt$"],
    "C#": [r"\.cs$", r"\.csproj$"],
    "PHP": [r"\.php$", r"(^|/)composer\.json$"],
    "Ruby": [r"\.rb$", r"(^|/)Gemfile$"],
    "Django": [r"(^|/)manage\.py$"],
    "GitHub Actions": [r"^\.github/workflows/"],
    "Terraform": [r"\.tf$"],
}

# Matched against the contents of manifest files (package.json, requirements.txt, ...).
_DEPENDENCY_PATTERNS: dict[str, str] = {
    "React": r'"react"\s*:',
    "Next.js": r'"next"\s*:',
    "Vue": r'"vue"\s*:',
    "Express": r'"express"\s*:',
    "NestJS": r'"@nestjs/core"\s*:',
    "Tailwind CSS": r'"tailwindcss"\s*:',
    "FastAPI": r"\bfastapi\b",
    "Django": r"\bdjango\b",
    "Flask": r"\bflask\b",
    "PostgreSQL": r"\b(psycopg2?|asyncpg|postgres(ql)?|\"pg\")\b",
    "MongoDB": r"\b(pymongo|motor|mongoose|mongodb)\b",
    "Redis": r"\bredis\b",
    "Spring Boot": r"spring-boot",
}

_TEST_PATTERNS = [
    r"(^|/)(tests?|__tests__|spec)/",
    r"(^|/)test_[^/]+\.py$",
    r"_test\.(py|go)$",
    r"\.(test|spec)\.[jt]sx?$",
]
_DOCKER_PATTERNS = [r"(^|/)Dockerfile$", r"(^|/)(docker-)?compose\.ya?ml$"]
_CI_PATTERNS = [r"^\.github/workflows/", r"^\.circleci/", r"^\.travis\.yml$", r"^\.gitlab-ci\.yml$"]


def _any_path_matches(files: list[str], patterns: list[str]) -> bool:
    return any(re.search(p, f, re.IGNORECASE) for f in files for p in patterns)


class RepoAnalyzerAgent(BaseAgent):
    """Analyzes raw GitHub API data deterministically — no AI calls."""

    name = "repo_analyzer"

    async def run(self, github_data: dict) -> RepoAnalysis:
        repo = github_data["repo"]
        files: list[str] = github_data.get("file_tree", [])
        key_files: dict[str, str] = github_data.get("key_files", {})

        return RepoAnalysis(
            metadata=RepoMetadata(
                owner=repo["owner"]["login"],
                name=repo["name"],
                description=repo.get("description"),
                language=repo.get("language"),
                stars=repo.get("stargazers_count", 0),
                forks=repo.get("forks_count", 0),
                topics=repo.get("topics", []),
                default_branch=repo.get("default_branch", "main"),
                license=(repo.get("license") or {}).get("spdx_id"),
            ),
            file_tree=files,
            tech_stack=self.detect_stack(files, key_files, repo.get("language")),
            has_tests=_any_path_matches(files, _TEST_PATTERNS),
            has_docker=_any_path_matches(files, _DOCKER_PATTERNS),
            has_ci=_any_path_matches(files, _CI_PATTERNS),
            key_files=key_files,
            existing_readme=github_data.get("readme"),
        )

    @staticmethod
    def detect_stack(files: list[str], key_files: dict[str, str], primary: str | None) -> list[str]:
        stack: set[str] = set()
        for tech, patterns in _PATH_PATTERNS.items():
            if _any_path_matches(files, patterns):
                stack.add(tech)

        manifests = "\n".join(key_files.values())
        for tech, pattern in _DEPENDENCY_PATTERNS.items():
            if re.search(pattern, manifests, re.IGNORECASE):
                stack.add(tech)

        if primary:
            stack.add(primary)
        return sorted(stack)
