"use client";

import { create } from "zustand";
import type { GenerationStatus, GeneratorState, Language, PipelineStep } from "../types";
import { isInProgress } from "../utils";

interface GeneratorActions {
  start: (repoUrl: string, language: Language) => void;
  setLanguage: (lang: Language) => void;
  setStatus: (status: GenerationStatus) => void;
  appendReadme: (chunk: string) => void;
  finish: (readme: string, cached: boolean) => void;
  editReadme: (readme: string) => void;
  revertEdits: () => void;
  setError: (error: string) => void;
  cancel: () => void;
  reset: () => void;
}

const initialState: GeneratorState = {
  repoUrl: "",
  language: "en",
  status: "idle",
  readme: "",
  generatedReadme: "",
  error: null,
  stoppedAt: null,
  stepStartedAt: {},
  finishedAt: null,
  cached: false,
};

const currentStep = (status: GenerationStatus): PipelineStep | null =>
  isInProgress(status) ? (status as PipelineStep) : null;

export const useGeneratorStore = create<GeneratorState & GeneratorActions>((set) => ({
  ...initialState,

  start: (repoUrl, language) =>
    set({ ...initialState, repoUrl, language, status: "fetching", stepStartedAt: { fetching: Date.now() } }),
  setLanguage: (language) => set({ language }),
  setStatus: (status) =>
    set((s) => ({ status, stepStartedAt: { ...s.stepStartedAt, [status]: Date.now() } })),
  appendReadme: (chunk) => set((s) => ({ readme: s.readme + chunk })),
  finish: (readme, cached) =>
    set({ readme, generatedReadme: readme, cached, status: "done", finishedAt: Date.now() }),
  editReadme: (readme) => set({ readme }),
  revertEdits: () => set((s) => ({ readme: s.generatedReadme })),
  setError: (error) =>
    set((s) => ({
      error,
      status: "error",
      stoppedAt: currentStep(s.status),
      finishedAt: Date.now(),
      generatedReadme: s.readme,
    })),
  cancel: () =>
    set((s) => ({
      status: "cancelled",
      stoppedAt: currentStep(s.status),
      finishedAt: Date.now(),
      generatedReadme: s.readme,
    })),
  // Keeps the chosen language so starting over does not silently switch back to EN.
  reset: () => set((s) => ({ ...initialState, language: s.language })),
}));
