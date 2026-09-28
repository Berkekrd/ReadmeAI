from __future__ import annotations

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.context import strip_markdown_fence
from app.core.config import settings
from app.core.exceptions import AgentError
from app.schemas.readme import RepoAnalysis


class RefinerAgent(BaseAgent):
    """Reviews and fixes the generated README for consistency and correctness."""

    name = "refiner"

    def __init__(self, client: AsyncOpenAI) -> None:
        self.client = client

    async def run(self, draft: str, analysis: RepoAnalysis, language: str) -> str:
        try:
            response = await self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a technical editor. Fix issues in README files "
                            "without changing the language or restructuring content."
                        ),
                    },
                    {"role": "user", "content": self._prompt(draft, analysis, language)},
                ],
                temperature=0.2,
            )
            refined = strip_markdown_fence(response.choices[0].message.content or "")
            # Never replace a usable draft with an empty answer.
            return refined or strip_markdown_fence(draft)
        except Exception as exc:
            raise AgentError(self.name, str(exc)) from exc

    def _prompt(self, draft: str, a: RepoAnalysis, language: str) -> str:
        return f"""Review and fix this README for {a.metadata.owner}/{a.metadata.name}.

Fix only these issues if present:
- Broken Markdown syntax (unclosed code blocks, malformed tables, bad links)
- Leftover placeholder text like [TODO], [YOUR NAME], [LINK], etc.
- Inconsistent heading hierarchy
- Trailing whitespace or double blank lines

Language must remain: {language}
Do NOT add new sections or change existing content that is correct.

README to review:
{draft}

Return only the final README as raw Markdown, no commentary and no surrounding code fence:"""
