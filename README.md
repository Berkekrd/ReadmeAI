# ReadmeAI

**An LLM-powered README generator for public GitHub repositories.**
Paste `owner/repo`, pick a language, and watch a four-stage agent pipeline write a README from what is actually in the repository.

[![CI](https://github.com/Berkekrd/ReadmeAI/actions/workflows/ci.yml/badge.svg)](https://github.com/Berkekrd/ReadmeAI/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=next.js)
![LLM](https://img.shields.io/badge/LLM-any%20OpenAI--compatible%20API-D2461E)
![License](https://img.shields.io/badge/license-MIT-green)

![ReadmeAI landing page](docs/screenshots/hero.png)

## Contents

- [Why](#why)
- [Features](#features)
- [How the LLM is used](#how-the-llm-is-used)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Architecture](#architecture)
- [Evaluation and benchmarks](#evaluation-and-benchmarks)
- [Development](#development)
- [Limitations and next steps](#limitations-and-next-steps)
- [License](#license)

## Why

Asking a chatbot to "write a README for this repo" usually gives you plausible-looking text with invented install commands, scripts and environment variables. ReadmeAI reads the repository first and splits the job into small, checkable steps:

1. **Analyze** the file tree and dependency manifests with plain code.
2. **Plan** the sections.
3. **Write** the README from real file contents.
4. **Polish** the Markdown.

## Features

- **Grounded generation.** The model sees the real contents of `package.json`, `pyproject.toml`, `Dockerfile`, `Makefile` and similar files, plus the existing README. Commands come from the repository instead of being made up.
- **Four-stage pipeline.** A deterministic analyzer is followed by three LLM agents with separate roles, prompts and temperatures.
- **Live streaming.** The README renders as it is written, over Server-Sent Events. A run log shows each stage's status and timing.
- **Edit before you ship.** Once a run finishes, the Markdown tab becomes an editor. Changes flow into the preview, copy and download, and *revert* restores the generated version.
- **Provider-agnostic.** The same code runs on OpenAI, Groq, Google Gemini, OpenRouter or a local Ollama model; two environment variables select the provider.
- **English, German and Turkish** output.
- **Production basics.** Per-IP rate limiting, a result cache, cancellation that also stops the upstream LLM call, and error messages that never leak internals.
- **Tested.** Backend and frontend tests run in CI; the LLM agents are replaced with fakes so the tests are fast and deterministic.

## How the LLM is used

ReadmeAI is an **LLM application**: it builds a product around an existing large language model instead of training one.

```
GitHub API ─▶ RepoAnalyzer ─▶ ContentPlanner ─▶ Writer ─────▶ Refiner ─▶ README.md
              plain code      LLM · JSON        LLM · stream  LLM
```

| Stage | LLM? | What it does | Code |
|---|---|---|---|
| **RepoAnalyzer** | No | Detects the stack from file paths and manifest contents, and flags tests, Docker and CI | [`repo_analyzer_agent.py`](backend/app/agents/repo_analyzer_agent.py) |
| **ContentPlanner** | Yes, temperature 0.3 | Returns a **JSON** plan (sections, tone, audience, key features), validated with Pydantic | [`content_planner_agent.py`](backend/app/agents/content_planner_agent.py) |
| **Writer** | Yes, temperature 0.5 | Streams the README from the plan and the repository context | [`writer_agent.py`](backend/app/agents/writer_agent.py) |
| **Refiner** | Yes, temperature 0.2 | Fixes broken Markdown, leftover placeholders and heading levels without restructuring | [`refiner_agent.py`](backend/app/agents/refiner_agent.py) |

Techniques used:

- **Context grounding**, a lightweight form of retrieval-augmented generation (RAG). Manifests and the existing README are fetched and injected into the prompt ([`context.py`](backend/app/agents/context.py)), so answers are anchored to real files.
- **Structured output.** The planner uses JSON mode and its answer is schema-validated before the writer runs.
- **LLM only where judgement is needed.** Stack detection is deterministic: it costs no tokens, is repeatable, and is covered by unit tests.
- **Output post-processing.** A code fence that wraps the whole answer is stripped, and an empty refiner reply falls back to the draft.

What it deliberately does **not** do: fine-tune a model, use embeddings or a vector database, or run autonomous tool-calling agent loops. Each "agent" is a focused pipeline stage with one job.

## Quick start

**Requirements:**

- Docker with Docker Compose.
- An API key for any OpenAI-compatible provider. It can be free:
  - [Groq](https://console.groq.com/keys)
  - [Google Gemini](https://aistudio.google.com/apikey)
  - a local [Ollama](https://ollama.com) model, which needs no key
- Optionally, a [GitHub token](https://github.com/settings/tokens) with no scopes. It raises the GitHub API limit from 60 to 5,000 requests per hour.

```bash
git clone https://github.com/Berkekrd/ReadmeAI.git
cd ReadmeAI
cp .env.example .env      # pick a provider block and add your key
docker compose up --build
```

| Service  | URL                        |
|----------|----------------------------|
| App      | http://localhost:3000      |
| API      | http://localhost:8000      |
| API docs | http://localhost:8000/docs |

For example, to run it for free on Groq, set these in `.env`:

```env
OPENAI_API_KEY=gsk_...
OPENAI_BASE_URL=https://api.groq.com/openai/v1
OPENAI_MODEL=openai/gpt-oss-120b
```

## Configuration

All settings are environment variables read by the backend. [`.env.example`](.env.example) has ready-made blocks for each provider.

| Variable              | Default                     | Description                                                |
|-----------------------|-----------------------------|------------------------------------------------------------|
| `OPENAI_API_KEY`      | —                           | **Required.** Key for the chosen provider                  |
| `OPENAI_BASE_URL`     | empty (api.openai.com)      | Any OpenAI-compatible endpoint (Groq, Gemini, Ollama…)     |
| `OPENAI_MODEL`        | `gpt-4o`                    | A chat-completions model that supports JSON mode           |
| `GITHUB_TOKEN`        | empty                       | Raises the GitHub API rate limit                           |
| `RATE_LIMIT_PER_HOUR` | `10`                        | Generations per client IP per hour (`0` = unlimited)       |
| `CACHE_TTL_SECONDS`   | `3600`                      | How long a finished README is cached (`0` = off)           |
| `CORS_ORIGINS`        | `["http://localhost:3000"]` | JSON list of allowed browser origins                       |

The frontend reads `NEXT_PUBLIC_API_URL` at build time; the default is `http://localhost:8000`.

## Architecture

```
┌──────────────────────┐   POST /api/generate   ┌──────────────────────────────────────┐
│  Next.js 16 frontend │ ─────────────────────▶ │  FastAPI backend                     │
│  Zustand store       │ ◀───────────────────── │  cache → rate limit → GitHub API     │
│  SSE reader          │   text/event-stream    │  → agent pipeline → LLM provider     │
└──────────────────────┘                        └──────────────────────────────────────┘
```

**Streaming protocol**

```
event: status   → {"status": "analyzing" | "planning" | "writing" | "refining"}
event: chunk    → {"text": "..."}                     README markdown, streamed live
event: done     → {"readme": "...", "cached"?: true}
event: error    → {"message": "..."}
```

Validation failures are returned as plain HTTP errors before the stream starts: an invalid URL is `422`, a missing repository `404`, and a rate limit `429`.

**Design decisions**

- **Planning is separate from writing.** A small JSON plan keeps the long streamed answer focused, and the planner can run at a lower temperature.
- **SSE instead of WebSockets.** Data flows one way and SSE works over plain HTTP. Closing the connection cancels the pipeline on the server, so a cancelled run stops spending tokens.
- **Cache before the rate limit.** Repeated requests for the same repository and language are served instantly and do not count against the limit.
- **In-memory limiter and cache.** These are enough for one instance; scaling out would move both to Redis.

**Project structure**

```
ReadmeAI/
├── .github/workflows/ci.yml    # lint, typecheck, tests, build, docker build
├── docker-compose.yml
├── .env.example                # provider presets (OpenAI, Groq, Gemini, Ollama)
├── backend/                    # FastAPI, Python 3.11
│   ├── app/
│   │   ├── agents/             # 4 pipeline stages, prompt context, orchestrator
│   │   ├── api/routes/         # POST /api/generate (SSE)
│   │   ├── core/               # settings, exceptions, rate limiter
│   │   ├── schemas/            # Pydantic models
│   │   └── services/           # GitHub client, TTL cache
│   └── tests/
└── frontend/                   # Next.js 16 (App Router), TypeScript, Tailwind CSS, Zustand
    └── src/features/readme-generator/
        ├── components/         # Hero, Workspace, PipelineTimeline, PreviewPanel…
        ├── hooks/              # generate, cancel, retry (SSE client)
        ├── store/              # Zustand store (+ tests)
        └── utils/              # SSE parser, pipeline state helpers (+ tests)
```

## Evaluation and benchmarks

ReadmeAI includes a reproducible evaluation suite ([`backend/evals/`](backend/evals/), documented in [`docs/EVALUATION.md`](docs/EVALUATION.md)) that checks whether generated READMEs stay grounded in actual repository files, environment variables, and manifest scripts instead of hallucinating commands or paths.

- **Offline benchmark (runs in CI, zero LLM cost):** Benchmarks `RepoAnalyzerAgent` across 5 multi-stack fixtures (**1.000 mean stack F1**, **100% flag accuracy**, **0.083 ms mean latency**) and validates the grounding/hallucination scorer (**1.000** grounded vs. **0.182** hallucinated composite score, **+0.818** separation; artifact at [`backend/evals/results/offline_benchmark.json`](backend/evals/results/offline_benchmark.json)).
- **Live LLM comparison (4-stage pipeline vs. single-prompt baseline):** Run directly against any OpenAI-compatible provider (Groq, Gemini, or local Ollama):

```bash
cd backend
python -m evals.benchmark --mode offline --output evals/results/offline_benchmark.json
python -m evals.benchmark --mode live --language en --output evals/results/live_benchmark.json
```

## Development

**Backend** (Python 3.11+)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp ../.env .env
uvicorn app.main:app --reload --port 8000

pytest                                  # tests
ruff check . && ruff format --check .   # lint
```

**Frontend** (Node 22+)

```bash
cd frontend
npm install
npm run dev                             # http://localhost:3000

npm test                                # Vitest
npm run lint && npm run typecheck
```

## Limitations and next steps

- **The refine stage is the slowest.** It rewrites the whole document to fix a few issues. Fixing simple problems (such as unclosed code fences) in code and calling the model only when needed would roughly halve total time.
- **Single-instance state.** The cache and rate limiter live in memory; running multiple instances would need Redis.
- **Public repositories only.** Private repositories would need GitHub OAuth.
- **Edits live in the browser.** They are lost on reload; saving drafts or opening a pull request with the README are natural next steps.

## License

[MIT](LICENSE)
