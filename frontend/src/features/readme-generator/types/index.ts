export type Language = "en" | "de" | "tr";

export type PipelineStep = "fetching" | "analyzing" | "planning" | "writing" | "refining";

export type GenerationStatus = "idle" | PipelineStep | "done" | "error" | "cancelled";

export type StepState = "pending" | "active" | "done" | "failed" | "cancelled";

export interface GeneratorState {
  repoUrl: string;
  language: Language;
  status: GenerationStatus;
  readme: string;
  /** The README as the pipeline produced it, so user edits can be reverted. */
  generatedReadme: string;
  error: string | null;
  /** Step that was running when the run failed or was cancelled. */
  stoppedAt: PipelineStep | null;
  /** Epoch ms at which each status was entered. */
  stepStartedAt: Partial<Record<GenerationStatus, number>>;
  finishedAt: number | null;
  cached: boolean;
}
