class ReadmeAIError(Exception):
    """Base exception for all ReadmeAI errors."""


class InvalidRepoUrlError(ReadmeAIError):
    """Raised when a GitHub URL cannot be parsed."""


class GitHubError(ReadmeAIError):
    """Raised when the GitHub API returns an unexpected response."""

    def __init__(self, message: str, status_code: int = 0) -> None:
        super().__init__(message)
        self.status_code = status_code


class RepoNotFoundError(GitHubError):
    """Raised when the repository does not exist or is private."""

    def __init__(self, repo: str) -> None:
        super().__init__(f"Repository '{repo}' not found or is private.", status_code=404)


class GitHubRateLimitError(GitHubError):
    """Raised when the GitHub API rate limit is exhausted."""

    def __init__(self) -> None:
        super().__init__(
            "GitHub API rate limit exceeded. Set GITHUB_TOKEN or try again later.",
            status_code=429,
        )


class AgentError(ReadmeAIError):
    """Raised when an agent fails to complete its task."""

    def __init__(self, agent: str, message: str) -> None:
        super().__init__(f"[{agent}] {message}")
        self.agent = agent
