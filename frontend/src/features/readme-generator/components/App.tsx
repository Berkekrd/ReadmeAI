"use client";

import { Header } from "@/components/ui/Header";
import { useGeneratorStore } from "../store/generatorStore";
import { useReadmeGenerator } from "../hooks/useReadmeGenerator";
import { Hero } from "./Hero";
import { Workspace } from "./Workspace";

export function App() {
  const started = useGeneratorStore((s) => s.repoUrl !== "");
  const { startOver } = useReadmeGenerator();

  return (
    <div className="flex min-h-screen flex-col lg:h-screen">
      <Header>
        {started && (
          <button type="button" onClick={startOver} className="btn-text">
            ← New
          </button>
        )}
      </Header>
      {started ? <Workspace /> : <Hero />}
    </div>
  );
}
