"use client";

import type { Language } from "../types";

const LANGUAGES: { value: Language; code: string; name: string }[] = [
  { value: "en", code: "EN", name: "English" },
  { value: "de", code: "DE", name: "Deutsch" },
  { value: "tr", code: "TR", name: "Türkçe" },
];

interface Props {
  value: Language;
  onChange: (lang: Language) => void;
  disabled?: boolean;
  /** Show full language names instead of codes. */
  full?: boolean;
}

export function LanguageSelector({ value, onChange, disabled, full }: Props) {
  return (
    <div role="radiogroup" aria-label="Output language" className="flex items-center gap-4">
      {LANGUAGES.map(({ value: lang, code, name }) => {
        const selected = value === lang;
        return (
          <button
            key={lang}
            type="button"
            role="radio"
            aria-checked={selected}
            aria-label={name}
            disabled={disabled}
            onClick={() => onChange(lang)}
            className={`group flex items-center gap-1.5 font-mono text-xs transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${
              selected ? "text-ink" : "text-muted hover:text-ink"
            }`}
          >
            <span
              aria-hidden
              className={`flex h-3 w-3 items-center justify-center rounded-full border ${
                selected ? "border-ink" : "border-faint group-hover:border-muted"
              }`}
            >
              {selected && <span className="h-1.5 w-1.5 rounded-full bg-accent" />}
            </span>
            {full ? name : code}
          </button>
        );
      })}
    </div>
  );
}
