from __future__ import annotations

from collections.abc import AsyncIterator

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.context import repo_context
from app.core.config import settings
from app.core.exceptions import AgentError
from app.schemas.readme import ContentPlan, RepoAnalysis

LANGUAGE_INSTRUCTIONS = {
    "en": "Write the README in English.",
    "de": "Write the entire README in German (Deutsch).",
    "tr": "Write the entire README in Turkish (Türkçe).",
}


class WriterAgent(BaseAgent):
    """Streams the full README content from the LLM."""

    name = "writer"

    def __init__(self, client: AsyncOpenAI) -> None:
        self.client = client

    async def run(
        self,
        analysis: RepoAnalysis,
        plan: ContentPlan,
        language: str,
    ) -> AsyncIterator[str]:
        try:
            stream = await self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert technical writer. "
                            "Write production-quality README files in Markdown. "
                            "Be comprehensive yet concise. Only state facts supported by the repository data."
                        ),
                    },
                    {"role": "user", "content": self._prompt(analysis, plan, language)},
                ],
                stream=True,
                temperature=0.5,
            )
            async for chunk in stream:
                if not chunk.choices:
                    continue
                content = chunk.choices[0].delta.content
                if content:
                    yield content
        except Exception as exc:
            raise AgentError(self.name, str(exc)) from exc

    def _prompt(self, a: RepoAnalysis, plan: ContentPlan, language: str) -> str:
        return f"""Write a complete, professional README.md for this GitHub repository.

REPOSITORY:
{repo_context(a)}

CONTENT PLAN:
- Sections: {", ".join(plan.sections)}
- Tone: {plan.tone}
- Audience: {plan.target_audience}
- Key features: {", ".join(plan.key_features)}

LANGUAGE: {LANGUAGE_INSTRUCTIONS.get(language, LANGUAGE_INSTRUCTIONS["en"])}

REQUIREMENTS:
1. Start with `# <emoji> {a.metadata.name}` as H1
2. Add shields.io badges (language, license, stars) for {a.metadata.owner}/{a.metadata.name}
3. Write a compelling 2-3 sentence description
4. Include a table of contents with anchor links
5. Take install/run/test commands from the key files (package.json scripts, Makefile targets, etc.);
   do not invent scripts, env vars or endpoints that are not in the data
6. Include realistic code examples in fenced blocks with language tags
7. Do NOT use placeholder text like [Your Name] or [TODO]
8. Format tables, badges, and code blocks correctly
9. Output raw Markdown only — do not wrap the answer in a code fence

Write the complete README.md now:"""
