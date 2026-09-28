import json

import pytest
from fastapi.testclient import TestClient

from app.api.routes import generate
from app.core.exceptions import AgentError, RepoNotFoundError
from app.main import app
from app.schemas.readme import ContentPlan

GITHUB_DATA = {
    "repo": {"owner": {"login": "octo"}, "name": "demo", "language": "Python"},
    "file_tree": ["main.py"],
    "key_files": {},
    "readme": None,
}


def parse_sse(text: str) -> list[tuple[str, dict]]:
    events = []
    for block in text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((lines["event"], json.loads(lines["data"])))
    return events


class FakePlanner:
    async def run(self, analysis, language):
        return ContentPlan(sections=["Overview"], tone="friendly", target_audience="devs", key_features=["x"])


class FakeWriter:
    async def run(self, analysis, plan, language):
        for part in ["# demo", "\n\nHello"]:
            yield part


class FakeRefiner:
    async def run(self, draft, analysis, language):
        return draft + "\n"


class FailingPlanner:
    async def run(self, analysis, language):
        raise AgentError("content_planner", "secret upstream detail")


@pytest.fixture
def client(monkeypatch):
    async def fake_fetch_all(self, owner, repo):
        if repo == "missing":
            raise RepoNotFoundError(f"{owner}/{repo}")
        return GITHUB_DATA

    monkeypatch.setattr(generate.GitHubService, "fetch_all", fake_fetch_all)
    monkeypatch.setattr(generate, "readme_cache", generate.TTLCache(ttl_seconds=60))
    monkeypatch.setattr(generate, "rate_limiter", generate.RateLimiter(max_requests=2, window_seconds=60))

    def use_agents(planner=FakePlanner):
        def build():
            pipeline = generate.ReadmePipeline(client=None)
            pipeline.planner, pipeline.writer, pipeline.refiner = planner(), FakeWriter(), FakeRefiner()
            return pipeline

        monkeypatch.setattr(generate, "build_pipeline", build)

    use_agents()
    test_client = TestClient(app)
    test_client.use_agents = use_agents
    return test_client


def test_streams_statuses_chunks_and_done(client):
    resp = client.post("/api/generate", json={"repo_url": "https://github.com/octo/demo"})
    assert resp.status_code == 200
    events = parse_sse(resp.text)
    statuses = [d["status"] for e, d in events if e == "status"]
    assert statuses == ["analyzing", "planning", "writing", "refining"]
    assert "".join(d["text"] for e, d in events if e == "chunk") == "# demo\n\nHello"
    assert events[-1] == ("done", {"readme": "# demo\n\nHello\n"})


def test_second_request_is_served_from_cache_without_rate_limit(client):
    body = {"repo_url": "https://github.com/octo/demo", "language": "en"}
    client.post("/api/generate", json=body)
    for _ in range(3):
        events = parse_sse(client.post("/api/generate", json=body).text)
        assert events == [("done", {"readme": "# demo\n\nHello\n", "cached": True})]


def test_rate_limit_returns_429(client):
    for lang in ["en", "de"]:
        resp = client.post("/api/generate", json={"repo_url": "github.com/octo/demo", "language": lang})
        assert resp.status_code == 200
    resp = client.post("/api/generate", json={"repo_url": "github.com/octo/demo", "language": "tr"})
    assert resp.status_code == 429
    assert "Retry-After" in resp.headers


def test_invalid_url_returns_422(client):
    resp = client.post("/api/generate", json={"repo_url": "not a url"})
    assert resp.status_code == 422
    assert "Cannot parse" in resp.json()["detail"]


def test_missing_repo_returns_404(client):
    resp = client.post("/api/generate", json={"repo_url": "https://github.com/octo/missing"})
    assert resp.status_code == 404


def test_agent_errors_do_not_leak_internal_details(client):
    client.use_agents(planner=FailingPlanner)
    events = parse_sse(client.post("/api/generate", json={"repo_url": "github.com/octo/demo"}).text)
    name, data = events[-1]
    assert name == "error"
    assert "content_planner" in data["message"]
    assert "secret" not in data["message"]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_build_pipeline_uses_configured_base_url(monkeypatch):
    monkeypatch.setattr(generate.settings, "openai_base_url", "https://api.groq.com/openai/v1")
    pipeline = generate.build_pipeline()
    assert str(pipeline.writer.client.base_url).startswith("https://api.groq.com/openai/v1")
