"use client";

import { useState } from "react";
import { ArrowRightIcon } from "@/components/ui/icons";
import { useGeneratorStore } from "../store/generatorStore";
import { useReadmeGenerator } from "../hooks/useReadmeGenerator";
import { isValidGitHubUrl, toRepoPath, toRepoUrl } from "../utils";
import { LanguageSelector } from "./LanguageSelector";

export const EXAMPLES = ["pallets/flask", "fastapi/typer", "vercel/swr"];

interface Props {
  variant: "hero" | "compact";
}

export function RepoForm({ variant }: Props) {
  const initialPath = useGeneratorStore((s) => toRepoPath(s.repoUrl));
  const language = useGeneratorStore((s) => s.language);
  const setLanguage = useGeneratorStore((s) => s.setLanguage);
  const [value, setValue] = useState(initialPath);
  const { generate } = useReadmeGenerator();

  const isHero = variant === "hero";
  const url = toRepoUrl(value);
  const isValid = value.trim().length > 0 && isValidGitHubUrl(url);
  const showHint = value.trim().length > 0 && !isValid;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (isValid) void generate(url, language);
  };

  // Pasting a full URL keeps just the owner/repo part, so the prefix never doubles up.
  const handleChange = (next: string) => setValue(/github\.com\//i.test(next) ? toRepoPath(next) || next : next);

  return (
    <form onSubmit={handleSubmit} className="w-full">
      <div
        className={`flex items-stretch border bg-sheet transition-shadow ${
          showHint ? "border-bad" : "border-ink"
        } ${isHero ? "shadow-[5px_5px_0_0_#1B1A17] focus-within:shadow-[5px_5px_0_0_#D2461E]" : ""}`}
      >
        <label
          htmlFor={`repo-${variant}`}
          className={`flex select-none items-center border-r border-rule pl-3 pr-2 font-mono text-muted ${
            isHero ? "text-base sm:pl-4" : "text-xs"
          }`}
        >
          github.com/
        </label>
        <input
          id={`repo-${variant}`}
          type="text"
          value={value}
          onChange={(e) => handleChange(e.target.value)}
          placeholder="owner/repository"
          spellCheck={false}
          autoComplete="off"
          autoCapitalize="off"
          autoFocus={isHero}
          aria-invalid={showHint}
          aria-describedby={showHint ? `repo-${variant}-hint` : undefined}
          className={`min-w-0 flex-1 bg-transparent px-2 font-mono text-ink outline-none placeholder:text-faint ${
            isHero ? "py-4 text-base" : "py-2.5 text-xs"
          }`}
        />
        <button
          type="submit"
          disabled={!isValid}
          aria-label="Generate README"
          className={`flex items-center gap-2 bg-ink font-mono uppercase tracking-[0.1em] text-paper transition-colors hover:bg-accent disabled:bg-ink/25 disabled:text-paper ${
            isHero ? "px-5 text-xs" : "px-3 text-[11px]"
          }`}
        >
          <span className={isHero ? "hidden sm:inline" : "sr-only"}>Generate</span>
          <ArrowRightIcon className="h-4 w-4" />
        </button>
      </div>

      <div className={`flex flex-wrap items-center justify-between gap-3 ${isHero ? "mt-5" : "mt-3"}`}>
        <LanguageSelector value={language} onChange={setLanguage} full={isHero} />
        {showHint && (
          <p id={`repo-${variant}-hint`} className="font-mono text-[11px] text-bad">
            expected owner/repository
          </p>
        )}
      </div>

      {isHero && (
        <p className="mt-6 font-mono text-xs text-muted">
          or try{" "}
          {EXAMPLES.map((repo, i) => (
            <span key={repo}>
              <button
                type="button"
                onClick={() => setValue(repo)}
                className="text-ink underline decoration-rule decoration-1 underline-offset-4 transition-colors hover:text-accent hover:decoration-accent"
              >
                {repo}
              </button>
              {i < EXAMPLES.length - 1 && <span className="text-faint">, </span>}
            </span>
          ))}
        </p>
      )}
    </form>
  );
}
