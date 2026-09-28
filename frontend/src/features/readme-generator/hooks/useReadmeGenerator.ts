"use client";

import { useGeneratorStore } from "../store/generatorStore";
import type { GenerationStatus, Language } from "../types";
import { readSSE } from "../utils/sse";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// Only one generation runs at a time, so a single module-level controller is enough.
let activeController: AbortController | null = null;

export async function generateReadme(repoUrl: string, language: Language) {
  // Read actions straight from the store so callers don't re-render on every streamed chunk.
  const store = useGeneratorStore.getState();

  activeController?.abort();
  const controller = new AbortController();
  activeController = controller;

  store.start(repoUrl, language);

  try {
    const response = await fetch(`${API_URL}/api/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ repo_url: repoUrl, language }),
      signal: controller.signal,
    });

    if (!response.ok || !response.body) {
      const err = await response.json().catch(() => ({}));
      const detail = typeof err.detail === "string" ? err.detail : null;
      throw new Error(detail ?? `Request failed (${response.status})`);
    }

    for await (const { event, data } of readSSE(response.body.getReader())) {
      const payload = data as Record<string, unknown>;

      if (event === "status") {
        store.setStatus(payload.status as GenerationStatus);
      } else if (event === "chunk") {
        store.appendReadme(String(payload.text ?? ""));
      } else if (event === "done") {
        store.finish(String(payload.readme ?? ""), Boolean(payload.cached));
      } else if (event === "error") {
        throw new Error(String(payload.message ?? "Agent error"));
      }
    }

    if (useGeneratorStore.getState().status !== "done") {
      throw new Error("Connection closed before the README was finished.");
    }
  } catch (err) {
    // Superseded by a newer run: leave that run's state alone.
    if (activeController !== controller) return;
    if (controller.signal.aborted) {
      store.cancel();
      return;
    }
    const message =
      err instanceof TypeError ? "Could not reach the API. Is the backend running?" : (err as Error).message;
    store.setError(message || "Something went wrong");
  } finally {
    if (activeController === controller) activeController = null;
  }
}

export function cancelGeneration() {
  activeController?.abort();
}

export function retryGeneration() {
  const { repoUrl, language } = useGeneratorStore.getState();
  if (repoUrl) void generateReadme(repoUrl, language);
}

export function startOver() {
  activeController?.abort();
  activeController = null;
  useGeneratorStore.getState().reset();
}

export function useReadmeGenerator() {
  return { generate: generateReadme, cancel: cancelGeneration, retry: retryGeneration, startOver };
}
