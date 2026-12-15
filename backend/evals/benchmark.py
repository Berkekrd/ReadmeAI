from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import time
from datetime import UTC, datetime
from pathlib import Path

from openai import AsyncOpenAI

from app.agents.context import repo_context
from app.agents.pipeline import ReadmePipeline
from app.agents.repo_analyzer_agent import RepoAnalyzerAgent
from app.core.config import settings
from evals.fixtures import BENCHMARK_FIXTURES, BenchmarkFixture
from evals.metrics import evaluate_readme, evaluate_stack_detection


async def run_offline_benchmark(iterations: int = 50) -> dict:
    """Run deterministic offline benchmarks for RepoAnalyzerAgent and grounding evaluator."""
    analyzer = RepoAnalyzerAgent()
    repo_reports: list[dict] = []

    for fixture in BENCHMARK_FIXTURES:
        latencies_ms: list[float] = []
        analysis = None
        for _ in range(iterations):
            t0 = time.perf_counter()
            analysis = await analyzer.run(fixture.github_data)
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        assert analysis is not None
        stack_score = evaluate_stack_detection(analysis.tech_stack, fixture.expected_stack)
        flags_match = {
            "has_tests": analysis.has_tests == fixture.expected_flags["has_tests"],
            "has_docker": analysis.has_docker == fixture.expected_flags["has_docker"],
            "has_ci": analysis.has_ci == fixture.expected_flags["has_ci"],
        }
        grounded_eval = evaluate_readme(fixture.grounded_readme, analysis)
        hallucinated_eval = evaluate_readme(fixture.hallucinated_readme, analysis)

        repo_reports.append(
            {
                "id": fixture.id,
                "analyzer": {
                    "predicted_stack": analysis.tech_stack,
                    "expected_stack": fixture.expected_stack,
                    "precision": stack_score.precision,
                    "recall": stack_score.recall,
                    "f1": stack_score.f1,
                    "flags_exact_match": all(flags_match.values()),
                    "mean_latency_ms": round(statistics.mean(latencies_ms), 4),
                    "p95_latency_ms": round(sorted(latencies_ms)[int(0.95 * (len(latencies_ms) - 1))], 4),
                },
                "grounded_readme": grounded_eval.model_dump(),
                "hallucinated_readme": hallucinated_eval.model_dump(),
                "score_separation": round(grounded_eval.composite_score - hallucinated_eval.composite_score, 4),
            }
        )

    summary = {
        "mode": "offline",
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "fixture_count": len(repo_reports),
        "analyzer_iterations_per_fixture": iterations,
        "mean_stack_precision": round(statistics.mean(r["analyzer"]["precision"] for r in repo_reports), 4),
        "mean_stack_recall": round(statistics.mean(r["analyzer"]["recall"] for r in repo_reports), 4),
        "mean_stack_f1": round(statistics.mean(r["analyzer"]["f1"] for r in repo_reports), 4),
        "flags_exact_match_rate": round(
            sum(1 for r in repo_reports if r["analyzer"]["flags_exact_match"]) / len(repo_reports), 4
        ),
        "mean_analyzer_latency_ms": round(statistics.mean(r["analyzer"]["mean_latency_ms"] for r in repo_reports), 4),
        "mean_grounded_composite": round(
            statistics.mean(r["grounded_readme"]["composite_score"] for r in repo_reports), 4
        ),
        "mean_hallucinated_composite": round(
            statistics.mean(r["hallucinated_readme"]["composite_score"] for r in repo_reports), 4
        ),
        "mean_score_separation": round(statistics.mean(r["score_separation"] for r in repo_reports), 4),
        "hallucination_detection_rate": round(
            sum(
                1
                for r in repo_reports
                if (
                    r["hallucinated_readme"]["hallucinated_paths"]
                    or r["hallucinated_readme"]["hallucinated_env_vars"]
                    or r["hallucinated_readme"]["hallucinated_commands"]
                    or r["hallucinated_readme"]["placeholder_hits"]
                )
            )
            / len(repo_reports),
            4,
        ),
    }

    return {"summary": summary, "fixtures": repo_reports}


async def _run_single_prompt_baseline(
    client: AsyncOpenAI, fixture: BenchmarkFixture, language: str
) -> tuple[str, float]:
    analyzer = RepoAnalyzerAgent()
    analysis = await analyzer.run(fixture.github_data)
    prompt = (
        f"Write a complete README.md in language '{language}' for the following repository.\n\n"
        f"{repo_context(analysis)}"
    )
    t0 = time.perf_counter()
    resp = await client.chat.completions.create(
        model=settings.openai_model,
        temperature=0.5,
        messages=[
            {"role": "system", "content": "You are a helpful software engineer writing a README.md."},
            {"role": "user", "content": prompt},
        ],
    )
    elapsed = time.perf_counter() - t0
    return (resp.choices[0].message.content or ""), elapsed


async def _run_pipeline(client: AsyncOpenAI, fixture: BenchmarkFixture, language: str) -> tuple[str, float]:
    pipeline = ReadmePipeline(client)
    t0 = time.perf_counter()
    final_readme = ""
    async for event, payload in pipeline.stream(fixture.github_data, language):
        if event == "done":
            final_readme = payload["readme"]
        elif event == "error":
            raise RuntimeError(payload["message"])
    elapsed = time.perf_counter() - t0
    return final_readme, elapsed


async def run_live_benchmark(language: str = "en") -> dict:
    """Compare ReadmeAI's 4-stage pipeline against a single-prompt baseline using the configured LLM."""
    if not settings.openai_api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Configure a free/local OpenAI-compatible provider in .env "
            "(Groq, Gemini, or Ollama) to run --mode live."
        )

    client = AsyncOpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url or None,
    )
    analyzer = RepoAnalyzerAgent()
    results: list[dict] = []

    try:
        for fixture in BENCHMARK_FIXTURES:
            analysis = await analyzer.run(fixture.github_data)
            pipeline_readme, pipeline_sec = await _run_pipeline(client, fixture, language)
            single_readme, single_sec = await _run_single_prompt_baseline(client, fixture, language)

            pipeline_eval = evaluate_readme(pipeline_readme, analysis)
            single_eval = evaluate_readme(single_readme, analysis)

            results.append(
                {
                    "id": fixture.id,
                    "pipeline": {
                        "latency_sec": round(pipeline_sec, 2),
                        "metrics": pipeline_eval.model_dump(),
                    },
                    "single_prompt_baseline": {
                        "latency_sec": round(single_sec, 2),
                        "metrics": single_eval.model_dump(),
                    },
                    "composite_delta": round(pipeline_eval.composite_score - single_eval.composite_score, 4),
                }
            )
    finally:
        await client.close()

    return {
        "summary": {
            "mode": "live",
            "model": settings.openai_model,
            "base_url": settings.openai_base_url or "https://api.openai.com/v1",
            "language": language,
            "timestamp_utc": datetime.now(UTC).isoformat(),
            "mean_pipeline_composite": round(
                statistics.mean(r["pipeline"]["metrics"]["composite_score"] for r in results), 4
            ),
            "mean_baseline_composite": round(
                statistics.mean(r["single_prompt_baseline"]["metrics"]["composite_score"] for r in results), 4
            ),
            "mean_pipeline_latency_sec": round(statistics.mean(r["pipeline"]["latency_sec"] for r in results), 2),
            "mean_baseline_latency_sec": round(
                statistics.mean(r["single_prompt_baseline"]["latency_sec"] for r in results), 2
            ),
        },
        "fixtures": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ReadmeAI evaluation benchmarks.")
    parser.add_argument("--mode", choices=["offline", "live"], default="offline")
    parser.add_argument("--language", choices=["en", "de", "tr"], default="en")
    parser.add_argument("--iterations", type=int, default=50)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    if args.mode == "offline":
        report = asyncio.run(run_offline_benchmark(iterations=args.iterations))
    else:
        report = asyncio.run(run_live_benchmark(language=args.language))

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
