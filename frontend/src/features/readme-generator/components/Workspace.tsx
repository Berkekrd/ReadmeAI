"use client";

import { useGeneratorStore } from "../store/generatorStore";
import { formatDuration, readmeStats } from "../utils";
import { PipelineTimeline } from "./PipelineTimeline";
import { PreviewPanel } from "./PreviewPanel";
import { RepoCard } from "./RepoCard";
import { RepoForm } from "./RepoForm";

function Stats() {
  const readme = useGeneratorStore((s) => s.readme);
  const cached = useGeneratorStore((s) => s.cached);
  const startedAt = useGeneratorStore((s) => s.stepStartedAt.fetching);
  const finishedAt = useGeneratorStore((s) => s.finishedAt);
  const { words, sections, codeBlocks } = readmeStats(readme);

  const rows = [
    ["Total time", cached ? "cached" : startedAt && finishedAt ? formatDuration(finishedAt - startedAt) : "—"],
    ["Words", words.toLocaleString()],
    ["Sections", String(sections)],
    ["Code blocks", String(codeBlocks)],
  ];

  return (
    <dl className="space-y-1.5">
      {rows.map(([label, value]) => (
        <div key={label} className="flex items-baseline text-sm">
          <dt className="text-muted">{label}</dt>
          <span className="leader" />
          <dd className="font-mono tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Workspace() {
  const status = useGeneratorStore((s) => s.status);
  const error = useGeneratorStore((s) => s.error);
  const repoUrl = useGeneratorStore((s) => s.repoUrl);

  return (
    <main className="flex flex-1 flex-col lg:flex-row lg:overflow-hidden">
      {/* On mobile the aside dissolves (display: contents) so the preview can sit right under the repo card. */}
      <aside className="contents lg:flex lg:w-[380px] lg:shrink-0 lg:flex-col lg:overflow-y-auto lg:border-r lg:border-ink/15">
        <section className="order-1 border-b border-rule px-5 py-6 sm:px-8 lg:order-none">
          <RepoCard />
          {status === "error" && error && (
            <p role="alert" className="mt-4 border-l-2 border-bad bg-bad/[0.06] px-3 py-2 text-sm leading-relaxed text-bad">
              {error}
            </p>
          )}
        </section>

        <section className="order-3 border-b border-rule px-5 py-6 sm:px-8 lg:order-none">
          <h2 className="label mb-4">Run log</h2>
          <PipelineTimeline />
        </section>

        {status === "done" && (
          <section className="order-4 border-b border-rule px-5 py-6 sm:px-8 lg:order-none">
            <h2 className="label mb-4">Result</h2>
            <Stats />
          </section>
        )}

        <section className="order-5 px-5 py-6 sm:px-8 lg:order-none lg:mt-auto">
          <h2 className="label mb-3">Another repository</h2>
          {/* Remount per run so the field starts from the current repository. */}
          <RepoForm key={repoUrl} variant="compact" />
        </section>
      </aside>

      <div className="order-2 h-[80vh] min-w-0 flex-1 border-b border-rule lg:order-none lg:h-auto lg:border-0">
        <PreviewPanel />
      </div>
    </main>
  );
}
