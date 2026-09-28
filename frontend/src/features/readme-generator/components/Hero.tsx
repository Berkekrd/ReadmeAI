"use client";

import { PIPELINE_STEPS } from "../utils";
import { RepoForm } from "./RepoForm";

/** A typeset sample of real output, shown as "fig. 1" next to the headline. */
function Specimen() {
  return (
    <figure className="relative">
      <div className="relative rotate-[1.2deg] border border-rule bg-sheet px-7 py-6 shadow-[0_1px_2px_rgba(27,26,23,0.06),0_12px_32px_-12px_rgba(27,26,23,0.25)]">
        <div className="readme pointer-events-none select-none text-[12.5px] leading-6 [&_h1]:text-[1.55rem] [&_h2]:mt-5 [&_h2]:text-[1.05rem] [&_pre]:my-3 [&_pre]:py-2 [&_pre]:text-[11.5px]">
          <h1>🧪 flask</h1>
          {/* eslint-disable @next/next/no-img-element -- shields.io badges, as they appear in a real README */}
          <p>
            <img alt="python" src="https://img.shields.io/badge/python-3.9+-3776AB?logo=python&logoColor=white" height={20} />{" "}
            <img alt="license" src="https://img.shields.io/badge/license-BSD--3-green" height={20} />{" "}
            <img alt="stars" src="https://img.shields.io/badge/stars-69k-blue" height={20} />
          </p>
          {/* eslint-enable @next/next/no-img-element */}
          <p>
            A lightweight <strong>WSGI</strong> web application framework, designed to make getting started quick
            and easy, with the ability to scale up to complex applications.
          </p>
          <h2>Installation</h2>
          <pre>
            <code>pip install -U Flask</code>
          </pre>
          <h2>A simple example</h2>
          <pre>
            <code>{`from flask import Flask

app = Flask(__name__)

@app.route("/")
def hello():
    return "Hello, World!"`}</code>
          </pre>
        </div>
      </div>
      <figcaption className="mt-5 flex items-baseline gap-2 font-mono text-[11px] text-muted">
        <span className="text-ink">fig. 1</span>
        <span>— output for pallets/flask, first page</span>
      </figcaption>
    </figure>
  );
}

export function Hero() {
  return (
    <main className="mx-auto w-full max-w-6xl flex-1 px-5 sm:px-8">
      <section className="grid grid-cols-1 gap-14 py-12 sm:py-16 lg:grid-cols-12 lg:gap-10 lg:py-20">
        <div className="lg:col-span-7 lg:pr-6">
          <p className="label">
            <span className="text-accent">■</span> README generator for GitHub repositories
          </p>
          <h1 className="mt-6 font-serif text-[3.2rem] leading-[0.98] tracking-[-0.01em] sm:text-[4.6rem]">
            Every repository deserves a <em className="text-accent">good first page</em>.
          </h1>
          <p className="mt-7 max-w-xl text-[17px] leading-relaxed text-muted">
            Point it at a public repo. It reads the file tree, the dependency manifests and whatever docs already
            exist, then writes a README from what is actually there, in English, German or Turkish.
          </p>
          <div className="mt-10 max-w-xl">
            <RepoForm variant="hero" />
          </div>
        </div>

        <div className="hidden lg:col-span-5 lg:block lg:pt-6">
          <Specimen />
        </div>
      </section>

      <section aria-labelledby="how" className="border-t border-ink pb-16 pt-6">
        <h2 id="how" className="label mb-6">
          How it works
        </h2>
        <ol className="grid gap-x-8 gap-y-8 sm:grid-cols-2 lg:grid-cols-5">
          {PIPELINE_STEPS.map((step, i) => (
            <li key={step.id}>
              <p className="font-mono text-xs text-accent">{String(i + 1).padStart(2, "0")}</p>
              <p className="mt-2 font-serif text-2xl leading-tight">{step.title}</p>
              <p className="mt-2 text-sm leading-relaxed text-muted">{step.description}.</p>
              <p className="mt-3 font-mono text-[11px] text-faint">
                {step.agent}
                {step.id === "analyzing" && <span className="text-ok"> · no LLM</span>}
              </p>
            </li>
          ))}
        </ol>
      </section>
    </main>
  );
}
