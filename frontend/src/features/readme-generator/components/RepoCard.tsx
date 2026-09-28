"use client";

import { useGeneratorStore } from "../store/generatorStore";
import { useReadmeGenerator } from "../hooks/useReadmeGenerator";
import { isInProgress, parseGitHubUrl } from "../utils";

const LANGUAGE_NAMES = { en: "English", de: "Deutsch", tr: "Türkçe" } as const;

function StatusText() {
  const status = useGeneratorStore((s) => s.status);
  const cached = useGeneratorStore((s) => s.cached);

  if (isInProgress(status))
    return (
      <span className="text-accent">
        <span className="animate-blink">●</span> running
      </span>
    );
  if (status === "done") return <span className="text-ok">✓ {cached ? "from cache" : "complete"}</span>;
  if (status === "error") return <span className="text-bad">✕ failed</span>;
  return <span className="text-muted">■ cancelled</span>;
}

export function RepoCard() {
  const repoUrl = useGeneratorStore((s) => s.repoUrl);
  const language = useGeneratorStore((s) => s.language);
  const status = useGeneratorStore((s) => s.status);
  const { cancel, retry } = useReadmeGenerator();
  const parsed = parseGitHubUrl(repoUrl);
  if (!parsed) return null;

  return (
    <div>
      <p className="label">Repository</p>
      <a
        href={`https://github.com/${parsed.owner}/${parsed.repo}`}
        target="_blank"
        rel="noopener noreferrer"
        className="mt-2 block break-words font-serif text-[2rem] leading-[1.05] hover:text-accent"
      >
        <span className="text-muted">{parsed.owner}/</span>
        {parsed.repo}
      </a>
      <div className="mt-3 flex items-center justify-between gap-3 font-mono text-xs">
        <p className="flex items-center gap-3">
          <StatusText />
          <span className="text-faint">/</span>
          <span className="text-muted">{LANGUAGE_NAMES[language]}</span>
        </p>
        {isInProgress(status) ? (
          <button type="button" onClick={cancel} className="btn-line py-1.5">
            Stop
          </button>
        ) : (
          (status === "error" || status === "cancelled") && (
            <button type="button" onClick={retry} className="btn-line py-1.5">
              Retry
            </button>
          )
        )}
      </div>
    </div>
  );
}
