"use client";

import { useEffect, useState } from "react";
import { useGeneratorStore } from "../store/generatorStore";
import type { StepState } from "../types";
import { PIPELINE_STEPS, formatDuration, getStepDuration, getStepState, isInProgress } from "../utils";

function useNow(active: boolean) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!active) return;
    const id = setInterval(() => setNow(Date.now()), 100);
    return () => clearInterval(id);
  }, [active]);
  return now;
}

const MARK: Record<StepState, { symbol: string; className: string; label: string }> = {
  pending: { symbol: "·", className: "text-faint", label: "pending" },
  active: { symbol: "▸", className: "text-accent", label: "running" },
  done: { symbol: "✓", className: "text-ok", label: "done" },
  failed: { symbol: "✕", className: "text-bad", label: "failed" },
  cancelled: { symbol: "■", className: "text-muted", label: "cancelled" },
};

export function PipelineTimeline() {
  const status = useGeneratorStore((s) => s.status);
  const stoppedAt = useGeneratorStore((s) => s.stoppedAt);
  const stepStartedAt = useGeneratorStore((s) => s.stepStartedAt);
  const finishedAt = useGeneratorStore((s) => s.finishedAt);
  const cached = useGeneratorStore((s) => s.cached);
  const readmeLength = useGeneratorStore((s) => s.readme.length);
  const now = useNow(isInProgress(status));

  return (
    <ol>
      {PIPELINE_STEPS.map((step, i) => {
        const state = getStepState(step.id, status, stoppedAt);
        const duration = cached ? null : getStepDuration(step.id, stepStartedAt, finishedAt, now);
        const mark = MARK[state];
        const dim = state === "pending";

        return (
          <li
            key={step.id}
            aria-current={state === "active" ? "step" : undefined}
            className="border-b border-rule py-3 first:pt-0 last:border-0 last:pb-0"
          >
            <div className="flex items-baseline">
              <span className="w-7 shrink-0 font-mono text-[11px] text-faint">{String(i + 1).padStart(2, "0")}</span>
              <span className={`text-[15px] ${dim ? "text-faint" : "text-ink"}`}>{step.title}</span>
              <span className="leader" />
              <span className="font-mono text-xs tabular-nums text-muted">
                {state === "pending" ? "" : duration !== null ? formatDuration(duration) : cached ? "cache" : ""}
              </span>
              <span className={`ml-2.5 w-3 text-center font-mono text-sm ${mark.className}`} aria-label={mark.label}>
                {state === "active" ? <span className="animate-blink">{mark.symbol}</span> : mark.symbol}
              </span>
            </div>
            <p className={`mt-0.5 pl-7 font-mono text-[11px] ${dim ? "text-faint" : "text-muted"}`}>
              {step.id === "writing" && state === "active"
                ? `${readmeLength.toLocaleString()} chars written`
                : `${step.agent} — ${step.description.toLowerCase()}`}
            </p>
          </li>
        );
      })}
    </ol>
  );
}
