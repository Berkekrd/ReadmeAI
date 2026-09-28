from __future__ import annotations

import logging
from collections.abc import AsyncIterator

from openai import AsyncOpenAI

from app.agents.content_planner_agent import ContentPlannerAgent
from app.agents.refiner_agent import RefinerAgent
from app.agents.repo_analyzer_agent import RepoAnalyzerAgent
from app.agents.writer_agent import WriterAgent
from app.core.exceptions import AgentError
from app.schemas.readme import ContentPlan, RepoAnalysis

logger = logging.getLogger(__name__)

PipelineEvent = tuple[str, dict]


class ReadmePipeline:
    """
    Orchestrates the four-agent pipeline:
      RepoAnalyzerAgent → ContentPlannerAgent → WriterAgent → RefinerAgent

    Yields (event, data) pairs; the API layer turns them into Server-Sent Events.
    """

    def __init__(self, client: AsyncOpenAI) -> None:
        self.analyzer = RepoAnalyzerAgent()
        self.planner = ContentPlannerAgent(client)
        self.writer = WriterAgent(client)
        self.refiner = RefinerAgent(client)

    async def stream(self, github_data: dict, language: str) -> AsyncIterator[PipelineEvent]:
        try:
            yield "status", {"status": "analyzing"}
            analysis: RepoAnalysis = await self.analyzer.run(github_data)

            yield "status", {"status": "planning"}
            plan: ContentPlan = await self.planner.run(analysis, language)

            yield "status", {"status": "writing"}
            draft_parts: list[str] = []
            async for chunk in self.writer.run(analysis, plan, language):
                draft_parts.append(chunk)
                yield "chunk", {"text": chunk}

            yield "status", {"status": "refining"}
            refined = await self.refiner.run("".join(draft_parts), analysis, language)

            yield "done", {"readme": refined}

        except AgentError as exc:
            logger.exception("Agent %s failed", exc.agent)
            yield "error", {"message": f"README generation failed during the {exc.agent} step. Please try again."}
        except Exception:
            logger.exception("Unexpected pipeline failure")
            yield "error", {"message": "Unexpected error while generating the README. Please try again."}
