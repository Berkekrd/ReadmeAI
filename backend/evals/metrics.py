from __future__ import annotations

import json
import re
from pathlib import PurePosixPath

from pydantic import BaseModel

from app.schemas.readme import RepoAnalysis

_MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)\s]+)\)")
_INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
_ENV_ASSIGN_RE = re.compile(r"(?:^|\s)(?:export\s+)?([A-Z][A-Z0-9_]{2,})\s*=")
_ENV_TABLE_RE = re.compile(r"`([A-Z][A-Z0-9_]{2,})`")
_NPM_SCRIPT_RE = re.compile(r"\b(?:npm\s+run|pnpm\s+run|yarn)\s+([a-zA-Z0-9:_-]+)")
_MAKE_TARGET_RE = re.compile(r"\bmake\s+([a-zA-Z0-9_-]+)")

_PLACEHOLDER_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("<repo-url>", re.compile(r"<repo[-_ ]?url>", re.IGNORECASE)),
    ("your-username", re.compile(r"\byour[-_ ]username\b", re.IGNORECASE)),
    ("your-repo", re.compile(r"\byour[-_ ]repo(?:sitory)?\b", re.IGNORECASE)),
    ("TODO", re.compile(r"\bTODO\b")),
    ("Lorem ipsum", re.compile(r"\blorem\s+ipsum\b", re.IGNORECASE)),
]

_KNOWN_FILE_EXTS = {
    ".py",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".jsx",
    ".cs",
    ".csproj",
    ".sln",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".json",
    ".yml",
    ".yaml",
    ".toml",
    ".md",
    ".sh",
    ".sql",
    ".env",
    ".example",
    ".txt",
    ".cfg",
    ".ini",
    ".html",
    ".css",
    ".scss",
}
_KNOWN_EXACT_NAMES = {"Dockerfile", "Makefile", "LICENSE", ".gitignore", ".env.example"}
_IGNORED_ENV_TOKENS = {
    "GET",
    "POST",
    "PUT",
    "PATCH",
    "DELETE",
    "HEAD",
    "OPTIONS",
    "HTTP",
    "HTTPS",
    "JSON",
    "YAML",
    "HTML",
    "CORS",
    "REST",
    "CRUD",
    "README",
    "LICENSE",
    "DOCKER",
    "PYTHON",
    "NODE",
    "SQL",
    "CPU",
    "GPU",
    "API",
    "CLI",
    "URL",
    "URI",
    "SSE",
    "JWT",
    "MIT",
}


class StackScore(BaseModel):
    precision: float
    recall: float
    f1: float
    missing: list[str]
    extra: list[str]


class EvaluationMetrics(BaseModel):
    path_references_found: int
    path_references_grounded: int
    path_grounding_rate: float
    hallucinated_paths: list[str]
    env_vars_found: int
    env_vars_grounded: int
    env_grounding_rate: float
    hallucinated_env_vars: list[str]
    command_references_found: int
    command_references_grounded: int
    command_grounding_rate: float
    hallucinated_commands: list[str]
    unclosed_code_fences: bool
    placeholder_hits: list[str]
    section_coverage_rate: float
    composite_score: float


def _build_valid_paths(file_tree: list[str]) -> set[str]:
    valid: set[str] = set()
    for raw in file_tree:
        norm = raw.strip().lstrip("./").rstrip("/")
        if not norm:
            continue
        valid.add(norm)
        path = PurePosixPath(norm)
        valid.add(path.name)
        for parent in path.parents:
            p_str = str(parent)
            if p_str and p_str != ".":
                valid.add(p_str)
    return valid


def _looks_like_repo_path(candidate: str) -> bool:
    if not candidate or " " in candidate or "\t" in candidate:
        return False
    lower = candidate.lower()
    if lower.startswith(("http://", "https://", "mailto:", "#", "ws://", "wss://", "/")):
        return False
    if "://" in candidate or candidate.startswith("-"):
        return False
    cleaned = candidate.lstrip("./").rstrip("/")
    if not cleaned:
        return False
    if cleaned in _KNOWN_EXACT_NAMES:
        return True
    if "/" in cleaned and not cleaned.startswith("api/") and not cleaned.startswith("v1/"):
        # Exclude owner/repo shorthand or MIME types like text/event-stream or HTTP routes
        if cleaned in {"text/event-stream", "application/json", "owner/repo"}:
            return False
        return not cleaned.startswith(("GET ", "POST ", "PUT ", "DELETE "))
    suffix = PurePosixPath(cleaned).suffix.lower()
    return suffix in _KNOWN_FILE_EXTS


def _extract_repo_paths(readme: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()

    for match in _MD_LINK_RE.finditer(readme):
        raw = match.group(1).split("#", 1)[0].split("?", 1)[0].strip()
        if _looks_like_repo_path(raw):
            norm = raw.lstrip("./").rstrip("/")
            if norm not in seen:
                seen.add(norm)
                found.append(norm)

    # Strip fenced code blocks before scanning inline code spans for file paths
    without_fences = re.sub(r"```[\s\S]*?```", "", readme)
    for match in _INLINE_CODE_RE.finditer(without_fences):
        token = match.group(1).strip()
        if _looks_like_repo_path(token):
            norm = token.lstrip("./").rstrip("/")
            if norm not in seen:
                seen.add(norm)
                found.append(norm)

    return found


def _extract_ground_truth_env_vars(key_files: dict[str, str]) -> set[str]:
    env_vars: set[str] = set()
    for path, content in key_files.items():
        lower = path.lower()
        if ".env" in lower or "compose" in lower or "config" in lower or "settings" in lower:
            for m in _ENV_ASSIGN_RE.finditer(content):
                env_vars.add(m.group(1))
            for m in re.finditer(r"['\"]([A-Z][A-Z0-9_]{2,})['\"]", content):
                env_vars.add(m.group(1))
            for m in re.finditer(r"\$\{([A-Z][A-Z0-9_]{2,})(?:[:-][^}]*)?\}", content):
                env_vars.add(m.group(1))
            for m in re.finditer(r"^\s*([A-Z][A-Z0-9_]{2,})\s*:", content, re.MULTILINE):
                env_vars.add(m.group(1))
    return env_vars - _IGNORED_ENV_TOKENS


def _extract_readme_env_vars(readme: str) -> list[str]:
    found: set[str] = set()
    for m in _ENV_ASSIGN_RE.finditer(readme):
        found.add(m.group(1))
    for m in _ENV_TABLE_RE.finditer(readme):
        token = m.group(1)
        if "_" in token:
            found.add(token)
    return sorted(found - _IGNORED_ENV_TOKENS)


def _extract_valid_npm_scripts(key_files: dict[str, str]) -> set[str]:
    scripts: set[str] = set()
    for path, content in key_files.items():
        if path.endswith("package.json"):
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict) and isinstance(parsed.get("scripts"), dict):
                scripts.update(str(k) for k in parsed["scripts"])
    return scripts


def _extract_valid_make_targets(key_files: dict[str, str]) -> set[str]:
    targets: set[str] = set()
    for path, content in key_files.items():
        if PurePosixPath(path).name.lower() == "makefile":
            for m in re.finditer(r"^([a-zA-Z0-9_-]+)\s*:", content, re.MULTILINE):
                targets.add(m.group(1))
    return targets


def _extract_and_check_commands(readme: str, analysis: RepoAnalysis) -> tuple[int, int, list[str]]:
    npm_scripts = _extract_valid_npm_scripts(analysis.key_files)
    make_targets = _extract_valid_make_targets(analysis.key_files)

    checked: list[tuple[str, bool]] = []
    seen: set[str] = set()

    for m in _NPM_SCRIPT_RE.finditer(readme):
        script = m.group(1)
        label = f"npm run {script}"
        if label in seen:
            continue
        seen.add(label)
        # Only score npm scripts when package.json is present in key_files
        grounded = script in npm_scripts if npm_scripts else False
        checked.append((label, grounded))

    for m in _MAKE_TARGET_RE.finditer(readme):
        target = m.group(1)
        label = f"make {target}"
        if label in seen:
            continue
        seen.add(label)
        grounded = target in make_targets if make_targets else False
        checked.append((label, grounded))

    if re.search(r"\bdocker[\s-]+compose\b", readme):
        checked.append(("docker compose", analysis.has_docker))

    if re.search(r"\bpytest\b", readme):
        manifests = "\n".join(analysis.key_files.values()).lower()
        checked.append(("pytest", "Python" in analysis.tech_stack and ("pytest" in manifests or analysis.has_tests)))

    if re.search(r"\bdotnet\s+test\b", readme):
        checked.append(("dotnet test", "C#" in analysis.tech_stack and analysis.has_tests))

    total = len(checked)
    grounded_count = sum(1 for _, ok in checked if ok)
    hallucinated = [cmd for cmd, ok in checked if not ok]
    return total, grounded_count, hallucinated


def _check_section_coverage(readme: str) -> float:
    headings = [line.strip().lower() for line in readme.splitlines() if line.strip().startswith("#")]
    has_h1 = any(h.startswith("# ") for h in headings)
    has_install = any(
        any(k in h for k in ("install", "quick start", "getting started", "setup", "kurulum", "schnellstart"))
        for h in headings
    )
    has_usage_or_arch = any(
        any(k in h for k in ("usage", "architecture", "feature", "structure", "development", "api", "özellik"))
        for h in headings
    )
    checks = [has_h1, has_install, has_usage_or_arch]
    return round(sum(checks) / len(checks), 4)


def evaluate_readme(readme: str, analysis: RepoAnalysis) -> EvaluationMetrics:
    """Score a generated README for grounding accuracy, hallucination absence, and structure."""
    valid_paths = _build_valid_paths(analysis.file_tree)
    repo_paths = _extract_repo_paths(readme)
    hallucinated_paths = [p for p in repo_paths if p not in valid_paths]
    paths_grounded = len(repo_paths) - len(hallucinated_paths)
    path_rate = round(paths_grounded / len(repo_paths), 4) if repo_paths else 1.0

    gt_env_vars = _extract_ground_truth_env_vars(analysis.key_files)
    readme_env_vars = _extract_readme_env_vars(readme)
    hallucinated_env_vars = [v for v in readme_env_vars if gt_env_vars and v not in gt_env_vars]
    if not gt_env_vars and readme_env_vars:
        # Repo declares no env vars in key_files, yet README claims env vars
        hallucinated_env_vars = list(readme_env_vars)
    env_grounded = len(readme_env_vars) - len(hallucinated_env_vars)
    env_rate = round(env_grounded / len(readme_env_vars), 4) if readme_env_vars else 1.0

    cmd_total, cmd_grounded, hallucinated_commands = _extract_and_check_commands(readme, analysis)
    cmd_rate = round(cmd_grounded / cmd_total, 4) if cmd_total else 1.0

    fence_lines = [line for line in readme.splitlines() if line.strip().startswith("```")]
    unclosed_fences = len(fence_lines) % 2 != 0

    placeholders = [label for label, pat in _PLACEHOLDER_PATTERNS if pat.search(readme)]
    section_coverage = _check_section_coverage(readme)

    fence_score = 0.0 if unclosed_fences else 1.0
    placeholder_score = max(0.0, 1.0 - 0.35 * len(placeholders))

    composite = round(
        0.30 * path_rate
        + 0.20 * env_rate
        + 0.25 * cmd_rate
        + 0.10 * section_coverage
        + 0.075 * fence_score
        + 0.075 * placeholder_score,
        4,
    )

    return EvaluationMetrics(
        path_references_found=len(repo_paths),
        path_references_grounded=paths_grounded,
        path_grounding_rate=path_rate,
        hallucinated_paths=hallucinated_paths,
        env_vars_found=len(readme_env_vars),
        env_vars_grounded=env_grounded,
        env_grounding_rate=env_rate,
        hallucinated_env_vars=hallucinated_env_vars,
        command_references_found=cmd_total,
        command_references_grounded=cmd_grounded,
        command_grounding_rate=cmd_rate,
        hallucinated_commands=hallucinated_commands,
        unclosed_code_fences=unclosed_fences,
        placeholder_hits=placeholders,
        section_coverage_rate=section_coverage,
        composite_score=composite,
    )


def evaluate_stack_detection(predicted: list[str], expected: list[str]) -> StackScore:
    """Compute precision, recall, and F1 for RepoAnalyzerAgent stack detection."""
    pred_set = set(predicted)
    exp_set = set(expected)
    tp = len(pred_set & exp_set)
    precision = round(tp / len(pred_set), 4) if pred_set else 1.0
    recall = round(tp / len(exp_set), 4) if exp_set else 1.0
    f1 = round(2 * precision * recall / (precision + recall), 4) if (precision + recall) else 0.0
    return StackScore(
        precision=precision,
        recall=recall,
        f1=f1,
        missing=sorted(exp_set - pred_set),
        extra=sorted(pred_set - exp_set),
    )
