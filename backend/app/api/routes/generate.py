from __future__ import annotations

import json
import math
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI

from app.agents.pipeline import PipelineEvent, ReadmePipeline
from app.core.config import settings
from app.core.rate_limit import RateLimiter
from app.schemas.readme import GenerateRequest
from app.services.cache import TTLCache
from app.services.github_service import GitHubService

router = APIRouter()

rate_limiter = RateLimiter(settings.rate_limit_per_hour, window_seconds=3600)
readme_cache = TTLCache(settings.cache_ttl_seconds)


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _sse_response(events: AsyncIterator[str]) -> StreamingResponse:
    return StreamingResponse(
        events,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def build_pipeline() -> ReadmePipeline:
    return ReadmePipeline(AsyncOpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url or None))


@router.post("", summary="Stream README generation for a GitHub repository")
async def generate_readme(body: GenerateRequest, request: Request) -> StreamingResponse:
    # InvalidRepoUrlError / GitHubError are mapped to HTTP responses in app.main.
    owner, repo = GitHubService.parse_url(body.repo_url)
    cache_key = f"{owner.lower()}/{repo.lower()}:{body.language}"

    if (cached := readme_cache.get(cache_key)) is not None:

        async def cached_stream() -> AsyncIterator[str]:
            yield _sse("done", {"readme": cached, "cached": True})

        return _sse_response(cached_stream())

    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="OPENAI_API_KEY is not configured.")

    client_id = request.client.host if request.client else "unknown"
    if retry_after := rate_limiter.check(client_id):
        minutes = math.ceil(retry_after / 60)
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit reached. Try again in about {minutes} minute(s).",
            headers={"Retry-After": str(math.ceil(retry_after))},
        )

    github_data = await GitHubService().fetch_all(owner, repo)
    pipeline = build_pipeline()

    async def event_stream() -> AsyncIterator[str]:
        event: PipelineEvent
        async for event in pipeline.stream(github_data, body.language):
            name, data = event
            if name == "done":
                readme_cache.set(cache_key, data["readme"])
            yield _sse(name, data)

    return _sse_response(event_stream())
