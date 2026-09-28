import pytest

from app.core.exceptions import InvalidRepoUrlError
from app.services.github_service import GitHubService, select_key_files


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://github.com/vercel/next.js", ("vercel", "next.js")),
        ("https://github.com/owner/repo.git", ("owner", "repo")),
        ("github.com/owner/repo/", ("owner", "repo")),
        ("https://github.com/owner/repo/tree/main/src", ("owner", "repo")),
        ("  https://github.com/owner/repo?tab=readme  ", ("owner", "repo")),
    ],
)
def test_parse_url_valid(url, expected):
    assert GitHubService.parse_url(url) == expected


@pytest.mark.parametrize("url", ["", "https://gitlab.com/owner/repo", "https://github.com/owner"])
def test_parse_url_invalid(url):
    with pytest.raises(InvalidRepoUrlError):
        GitHubService.parse_url(url)


def test_select_key_files_prefers_root_and_skips_deep_paths():
    tree = [
        "frontend/package.json",
        "package.json",
        "a/b/c/requirements.txt",
        "backend/requirements.txt",
        "src/index.ts",
        "Dockerfile",
    ]
    assert select_key_files(tree, limit=3) == ["Dockerfile", "package.json", "backend/requirements.txt"]
