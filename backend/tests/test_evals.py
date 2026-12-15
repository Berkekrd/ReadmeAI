from __future__ import annotations

from app.agents.repo_analyzer_agent import RepoAnalyzerAgent
from evals.benchmark import run_offline_benchmark
from evals.fixtures import BENCHMARK_FIXTURES
from evals.metrics import evaluate_readme, evaluate_stack_detection


def test_stack_detection_scoring():
    score = evaluate_stack_detection(["Python", "FastAPI", "Docker"], ["Python", "FastAPI", "PostgreSQL"])
    assert score.precision == round(2 / 3, 4)
    assert score.recall == round(2 / 3, 4)
    assert score.missing == ["PostgreSQL"]
    assert score.extra == ["Docker"]


async def test_grounded_readmes_outscore_hallucinated_readmes():
    analyzer = RepoAnalyzerAgent()
    for fixture in BENCHMARK_FIXTURES:
        analysis = await analyzer.run(fixture.github_data)
        grounded = evaluate_readme(fixture.grounded_readme, analysis)
        hallucinated = evaluate_readme(fixture.hallucinated_readme, analysis)

        assert grounded.path_grounding_rate == 1.0, fixture.id
        assert grounded.env_grounding_rate == 1.0, fixture.id
        assert grounded.command_grounding_rate == 1.0, fixture.id
        assert not grounded.unclosed_code_fences, fixture.id
        assert not grounded.placeholder_hits, fixture.id
        assert grounded.composite_score > hallucinated.composite_score, fixture.id


async def test_hallucination_detector_catches_paths_env_commands_and_fences():
    analyzer = RepoAnalyzerAgent()
    fixture = BENCHMARK_FIXTURES[0]
    analysis = await analyzer.run(fixture.github_data)
    result = evaluate_readme(fixture.hallucinated_readme, analysis)

    assert "src/server.ts" in result.hallucinated_paths
    assert "STRIPE_API_KEY" in result.hallucinated_env_vars
    assert "npm run dev" in result.hallucinated_commands
    assert result.unclosed_code_fences is True
    assert "your-username" in result.placeholder_hits


async def test_offline_benchmark_runs_cleanly():
    report = await run_offline_benchmark(iterations=5)
    summary = report["summary"]

    assert summary["fixture_count"] == len(BENCHMARK_FIXTURES)
    assert summary["mean_stack_f1"] == 1.0
    assert summary["flags_exact_match_rate"] == 1.0
    assert summary["mean_grounded_composite"] == 1.0
    assert summary["hallucination_detection_rate"] == 1.0
    assert summary["mean_score_separation"] > 0.4
