from __future__ import annotations

import json

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.context import repo_context
from app.core.config import settings
from app.core.exceptions import AgentError
from app.schemas.readme import ContentPlan, RepoAnalysis


class ContentPlannerAgent(BaseAgent):
    """Decides README structure using the LLM — output: ContentPlan."""

    name = "content_planner"

    def __init__(self, client: AsyncOpenAI) -> None:
        self.client = client

    async def run(self, analysis: RepoAnalysis, language: str) -> ContentPlan:
        try:
            response = await self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a technical documentation expert. Respond with valid JSON only.",
                    },
                    {"role": "user", "content": self._prompt(analysis, language)},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
            )
            data = json.loads(response.choices[0].message.content or "{}")
            return ContentPlan(**data)
        except Exception as exc:
            raise AgentError(self.name, str(exc)) from exc

    def _prompt(self, a: RepoAnalysis, language: str) -> str:
        return f"""Analyze this GitHub repository and return a README content plan as JSON.

REPOSITORY:
{repo_context(a)}

Output language: {language}

Return JSON with exactly these keys:
- "sections": array of section names to include. Choose relevant ones from:
  [Overview, Features, Demo, Prerequisites, Installation, Usage, Configuration,
   API Reference, Docker, Testing, Architecture, Contributing, License, Roadmap]
- "tone": one of "professional", "friendly", "technical"
- "target_audience": one sentence describing the target audience
- "key_features": array of 3-5 key features to highlight, grounded in the files above

Only include sections that are meaningful for this specific project."""
