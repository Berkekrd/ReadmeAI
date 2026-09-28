"use client";

import { useState } from "react";

interface Props {
  text: string;
  disabled?: boolean;
}

export function CopyButton({ text, disabled }: Props) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setState("copied");
    } catch {
      setState("failed");
    }
    setTimeout(() => setState("idle"), 2000);
  };

  return (
    <button type="button" onClick={handleCopy} disabled={disabled} className="btn-primary py-1.5">
      {state === "copied" ? "Copied ✓" : state === "failed" ? "Failed" : (
        <>
          Copy<span className="hidden sm:inline">&nbsp;markdown</span>
        </>
      )}
    </button>
  );
}
