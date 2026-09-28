from __future__ import annotations

import re

from app.schemas.readme import RepoAnalysis

_FENCE_RE = re.compile(r"^\s*```(?:markdown|md)?\s*\n(.*?)\n```\s*$", re.DOTALL | re.IGNORECASE)


def repo_context(a: RepoAnalysis, *, max_files: int = 60, include_sources: bool = True) -> str:
    """Render repository facts shared by the LLM agents' prompts."""
    m = a.metadata
    parts = [
        f"- Name: {m.name}  |  Owner: {m.owner}",
        f"- Description: {m.description or 'No description provided'}",
        f"- Primary language: {m.language or 'Unknown'}  |  Stars: {m.stars}  |  Forks: {m.forks}",
        f"- License: {m.license or 'Not specified'}",
        f"- Tech stack: {', '.join(a.tech_stack) or 'Unknown'}",
        f"- Topics: {', '.join(m.topics) or 'none'}",
        f"- Tests: {a.has_tests}  |  Docker: {a.has_docker}  |  CI/CD: {a.has_ci}",
        "",
        "FILE STRUCTURE:",
        "\n".join(a.file_tree[:max_files]),
    ]

    if include_sources and a.key_files:
        parts += ["", "KEY FILES (use these for real install/run commands, scripts and dependencies):"]
        for path, content in a.key_files.items():
            parts += [f"--- {path} ---", content]

    if include_sources and a.existing_readme:
        parts += [
            "",
            "EXISTING README (reuse accurate facts, links and commands from it; improve structure and wording):",
            a.existing_readme,
        ]

    return "\n".join(parts)


def strip_markdown_fence(text: str) -> str:
    """Remove a ```markdown ... ``` wrapper that models sometimes add around the whole answer."""
    text = text.strip()
    match = _FENCE_RE.match(text)
    return match.group(1).strip() if match else text
