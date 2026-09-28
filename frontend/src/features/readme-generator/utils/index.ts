import type { GenerationStatus, PipelineStep, StepState } from "../types";

// Mirrors GitHubService.parse_url on the backend.
const GITHUB_REPO_RE = /github\.com\/([\w.-]+)\/([\w.-]+)/;

export function parseGitHubUrl(url: string): { owner: string; repo: string } | null {
  const cleaned = url.trim().replace(/\/+$/, "").replace(/\.git$/, "");
  const match = cleaned.match(GITHUB_REPO_RE);
  if (!match) return null;
  return { owner: match[1], repo: match[2].replace(/\.git$/, "") };
}

export function isValidGitHubUrl(url: string): boolean {
  return parseGitHubUrl(url) !== null;
}

/** Accepts "owner/repo" or a full GitHub URL and returns a full URL. */
export function toRepoUrl(input: string): string {
  const value = input.trim();
  if (/github\.com\//i.test(value)) return value;
  return `https://github.com/${value.replace(/^\/+/, "")}`;
}

/** The "owner/repo" part of a GitHub URL, or "" if it cannot be parsed. */
export function toRepoPath(url: string): string {
  const parsed = parseGitHubUrl(url);
  return parsed ? `${parsed.owner}/${parsed.repo}` : "";
}

export const PIPELINE_STEPS: { id: PipelineStep; title: string; agent: string; description: string }[] = [
  { id: "fetching", title: "Fetch repository", agent: "GitHub API", description: "Metadata, file tree, manifests" },
  { id: "analyzing", title: "Analyze codebase", agent: "RepoAnalyzer", description: "Stack, tests, Docker, CI" },
  { id: "planning", title: "Plan structure", agent: "ContentPlanner", description: "Sections, tone, audience" },
  { id: "writing", title: "Write README", agent: "Writer", description: "Streamed token by token" },
  { id: "refining", title: "Polish", agent: "Refiner", description: "Fix Markdown and placeholders" },
];

const STEP_ORDER = PIPELINE_STEPS.map((s) => s.id);

export function isInProgress(status: GenerationStatus): boolean {
  return (STEP_ORDER as string[]).includes(status);
}

export function getStepState(
  step: PipelineStep,
  status: GenerationStatus,
  stoppedAt: PipelineStep | null,
): StepState {
  if (status === "done") return "done";
  if (status === "idle") return "pending";

  const stepIndex = STEP_ORDER.indexOf(step);
  if (status === "error" || status === "cancelled") {
    const stoppedIndex = stoppedAt ? STEP_ORDER.indexOf(stoppedAt) : -1;
    if (stepIndex < stoppedIndex) return "done";
    if (stepIndex === stoppedIndex) return status === "error" ? "failed" : "cancelled";
    return "pending";
  }

  const currentIndex = STEP_ORDER.indexOf(status);
  if (stepIndex < currentIndex) return "done";
  return stepIndex === currentIndex ? "active" : "pending";
}

/** Duration of a step in ms, or null if it has not started. `now` is used for the running step. */
export function getStepDuration(
  step: PipelineStep,
  stepStartedAt: Partial<Record<GenerationStatus, number>>,
  finishedAt: number | null,
  now: number,
): number | null {
  const start = stepStartedAt[step];
  if (start === undefined) return null;
  const next = STEP_ORDER.slice(STEP_ORDER.indexOf(step) + 1)
    .map((s) => stepStartedAt[s])
    .find((t) => t !== undefined);
  return (next ?? finishedAt ?? now) - start;
}

export function formatDuration(ms: number): string {
  return ms < 1000 ? `${Math.max(0, Math.round(ms))}ms` : `${(ms / 1000).toFixed(1)}s`;
}

export function readmeStats(markdown: string) {
  const text = markdown.replace(/```[\s\S]*?```/g, " ");
  return {
    words: text.split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)).length,
    sections: (markdown.match(/^##\s/gm) ?? []).length,
    codeBlocks: Math.floor((markdown.match(/^```/gm) ?? []).length / 2),
  };
}
