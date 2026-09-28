from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    repo_url: str = Field(max_length=300)
    language: Literal["en", "de", "tr"] = "en"


class RepoMetadata(BaseModel):
    owner: str
    name: str
    description: str | None
    language: str | None
    stars: int
    forks: int
    topics: list[str]
    default_branch: str
    license: str | None = None


class RepoAnalysis(BaseModel):
    metadata: RepoMetadata
    file_tree: list[str]
    tech_stack: list[str]
    has_tests: bool
    has_docker: bool
    has_ci: bool
    key_files: dict[str, str] = {}
    existing_readme: str | None = None


class ContentPlan(BaseModel):
    sections: list[str]
    tone: str
    target_audience: str
    key_features: list[str]
