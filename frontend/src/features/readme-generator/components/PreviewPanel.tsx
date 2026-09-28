"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { CopyButton } from "@/components/ui/CopyButton";
import { useGeneratorStore } from "../store/generatorStore";
import { isInProgress, parseGitHubUrl } from "../utils";

type View = "preview" | "markdown";

const STATUS_NOTE: Partial<Record<string, string>> = {
  fetching: "fetching repository",
  analyzing: "analyzing codebase",
  planning: "planning sections",
  writing: "writing",
  refining: "polishing",
};

function Placeholder() {
  const widths = ["w-1/3 h-6", "w-full", "w-11/12", "w-2/3", "w-1/4 h-4 mt-8", "w-full", "w-4/5", "w-full h-20 mt-4"];
  return (
    <div className="space-y-3" aria-hidden>
      {widths.map((w, i) => (
        <div key={i} className={`h-3 animate-pulse bg-ink/[0.06] ${w}`} style={{ animationDelay: `${i * 90}ms` }} />
      ))}
    </div>
  );
}

function Message({ title, body }: { title: string; body: string }) {
  return (
    <div className="py-16 text-center">
      <p className="font-serif text-3xl">{title}</p>
      <p className="mx-auto mt-3 max-w-sm text-sm leading-relaxed text-muted">{body}</p>
    </div>
  );
}

export function PreviewPanel() {
  const readme = useGeneratorStore((s) => s.readme);
  const edited = useGeneratorStore((s) => s.readme !== s.generatedReadme && !isInProgress(s.status));
  const editReadme = useGeneratorStore((s) => s.editReadme);
  const revertEdits = useGeneratorStore((s) => s.revertEdits);
  const status = useGeneratorStore((s) => s.status);
  const repoUrl = useGeneratorStore((s) => s.repoUrl);
  const [view, setView] = useState<View>("preview");
  const scrollRef = useRef<HTMLDivElement>(null);
  // Briefly highlights the read-only notice when someone tries to type during a run.
  const [nudged, setNudged] = useState(false);
  const nudgeTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const nudge = () => {
    setNudged(true);
    if (nudgeTimer.current) clearTimeout(nudgeTimer.current);
    nudgeTimer.current = setTimeout(() => setNudged(false), 1200);
  };
  const editorRef = useRef<HTMLTextAreaElement>(null);

  const running = isInProgress(status);
  const isStreaming = status === "writing";
  const canExport = Boolean(readme) && !running;
  const note = STATUS_NOTE[status];

  // Follow the stream while the reader is at the bottom; stop following once they scroll up.
  useEffect(() => {
    const el = scrollRef.current;
    if (!el || !isStreaming) return;
    if (el.scrollHeight - el.scrollTop - el.clientHeight < 160) el.scrollTop = el.scrollHeight;
  }, [readme, isStreaming]);

  // Grow the editor with its content so the page scrolls as one document, like the preview.
  useEffect(() => {
    const el = editorRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight}px`;
  }, [readme, view]);

  const handleDownload = () => {
    const repo = parseGitHubUrl(repoUrl)?.repo;
    const href = URL.createObjectURL(new Blob([readme], { type: "text/markdown;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = href;
    link.download = repo ? `${repo}-README.md` : "README.md";
    link.click();
    URL.revokeObjectURL(href);
  };

  return (
    <div className="flex h-full flex-col">
      <div className="flex h-12 shrink-0 items-center justify-between gap-3 border-b border-ink/15 px-4 sm:px-8">
        <div className="flex items-center gap-5 font-mono text-xs">
          <span className="hidden text-ink sm:inline">README.md</span>
          <div role="tablist" aria-label="View mode" className="flex gap-4">
            {(["preview", "markdown"] as const).map((v) => (
              <button
                key={v}
                type="button"
                role="tab"
                aria-selected={view === v}
                onClick={() => setView(v)}
                className={`border-b py-1 capitalize transition-colors ${
                  view === v ? "border-accent text-ink" : "border-transparent text-muted hover:text-ink"
                }`}
              >
                {v}
              </button>
            ))}
          </div>
          {edited && (
            <span className="hidden items-center gap-2 text-muted sm:inline-flex">
              <span className="text-accent">edited</span>
              <button type="button" onClick={revertEdits} className="underline underline-offset-4 hover:text-ink">
                revert
              </button>
            </span>
          )}
          {note && (
            <span className="hidden text-accent sm:inline">
              <span className="animate-blink">●</span> {note}
            </span>
          )}
        </div>
        <div className={`flex items-center gap-1 ${canExport ? "" : "invisible"}`}>
          <button type="button" onClick={handleDownload} className="btn-text" disabled={!canExport}>
            <span className="sm:hidden">.md</span>
            <span className="hidden sm:inline">Download</span>
          </button>
          <CopyButton text={readme} disabled={!canExport} />
        </div>
      </div>

      <div ref={scrollRef} className="flex-1 overflow-y-auto px-3 py-6 sm:px-8 sm:py-10">
        <div
          className={`mx-auto min-h-full max-w-[860px] border border-rule bg-sheet px-5 py-8 shadow-[0_1px_2px_rgba(27,26,23,0.05),0_18px_40px_-24px_rgba(27,26,23,0.35)] transition-opacity sm:px-12 sm:py-12 ${
            status === "refining" ? "opacity-75" : ""
          }`}
        >
          {readme ? (
            view === "preview" ? (
              <article className="readme">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{readme}</ReactMarkdown>
                {isStreaming && <span className="ml-0.5 inline-block h-4 w-2 translate-y-0.5 animate-blink bg-accent" />}
              </article>
            ) : running ? (
              <div>
                <p
                  role="status"
                  className={`mb-5 flex items-center gap-2 border-b border-dashed pb-3 font-mono text-[11px] transition-colors ${
                    nudged ? "border-accent text-accent" : "border-rule text-muted"
                  }`}
                >
                  <span className="animate-blink text-accent">●</span>
                  Read-only while the agents are working — editable as soon as the run finishes.
                </p>
                <pre
                  tabIndex={0}
                  onKeyDown={nudge}
                  onMouseDown={nudge}
                  aria-readonly
                  className="cursor-not-allowed whitespace-pre-wrap break-words font-mono text-[13px] leading-relaxed text-ink/70 outline-none"
                >
                  {readme}
                </pre>
              </div>
            ) : (
              <div>
                <p className="mb-5 flex items-center justify-between gap-3 border-b border-dashed border-rule pb-3 font-mono text-[11px] text-muted">
                  <span>Editable — changes carry over to preview, copy and download.</span>
                  {edited && (
                    <button type="button" onClick={revertEdits} className="shrink-0 text-accent underline underline-offset-4 sm:hidden">
                      revert
                    </button>
                  )}
                </p>
                <textarea
                  ref={editorRef}
                  value={readme}
                  onChange={(e) => editReadme(e.target.value)}
                  spellCheck={false}
                  aria-label="README markdown"
                  className="block min-h-[50vh] w-full resize-none overflow-hidden bg-transparent font-mono text-[13px] leading-relaxed text-ink caret-accent outline-none"
                />
              </div>
            )
          ) : running ? (
            <div>
              <p className="mb-8 font-mono text-xs text-muted">
                Reading the repository before writing anything<span className="animate-blink">_</span>
              </p>
              <Placeholder />
            </div>
          ) : status === "error" ? (
            <Message title="Nothing written." body="The run failed before any content was produced. The reason is on the left; Retry runs it again." />
          ) : (
            <Message title="Stopped." body="The run was cancelled before any content was produced. Retry starts it again." />
          )}
        </div>
      </div>
    </div>
  );
}
