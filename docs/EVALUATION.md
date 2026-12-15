# ReadmeAI Evaluation & Benchmark Protocol

This evaluation suite tests the core engineering hypothesis behind ReadmeAI:

> **Research Question:** Does a source-grounded, four-stage pipeline (`RepoAnalyzer → ContentPlanner → Writer → Refiner`) produce more accurate, less hallucinated READMEs than a single-prompt baseline?

---

## Evaluation Dimensions (`backend/evals/metrics.py`)

Every generated README is scored deterministically against the real repository tree and manifest contents (`RepoAnalysis`):

| Metric | Weight | What It Verifies |
|---|---:|---|
| **Path Grounding Rate** | `0.30` | Relative file/folder links and code-span paths exist in `file_tree` |
| **Command Grounding Rate** | `0.25` | `npm run <script>`, `make <target>`, `docker compose`, `pytest`, and `dotnet test` match real manifests/flags |
| **Env Var Grounding Rate** | `0.20` | Documented `UPPER_SNAKE_CASE` environment variables exist in `.env.example`, Compose, or config files |
| **Section Coverage Rate** | `0.10` | Presence of H1 title, installation/setup section, and usage/architecture/structure section |
| **Fence Integrity** | `0.075` | All fenced Markdown code blocks (` ``` `) are properly closed |
| **Zero Placeholders** | `0.075` | No leftover template leaks (`<repo-url>`, `your-username`, `your-repo`, `TODO`, `Lorem ipsum`) |

In addition, `evaluate_stack_detection` measures **Precision, Recall, and F1** for `RepoAnalyzerAgent.detect_stack`.

---

## Verified Offline Benchmark Results

Recorded by running:

```bash
cd backend
python -m evals.benchmark --mode offline --iterations 50 --output evals/results/offline_benchmark.json
```

Full JSON artifact: [`backend/evals/results/offline_benchmark.json`](../backend/evals/results/offline_benchmark.json).

| Fixture | Stack F1 | Flags Match | Analyzer Mean Latency | Grounded Composite | Hallucinated Composite | Separation |
|---|---:|:---:|---:|---:|---:|---:|
| `fastapi-postgres-service` | `1.000` | Yes | `0.104 ms` | `1.000` | `0.149` | `+0.851` |
| `nextjs-vitest-app` | `1.000` | Yes | `0.100 ms` | `1.000` | `0.164` | `+0.836` |
| `dotnet-angular-starter` | `1.000` | Yes | `0.091 ms` | `1.000` | `0.217` | `+0.783` |
| `go-cli-tool` | `1.000` | Yes | `0.073 ms` | `1.000` | `0.217` | `+0.783` |
| `python-ml-pipeline` | `1.000` | Yes | `0.058 ms` | `1.000` | `0.164` | `+0.836` |
| **Mean (5 fixtures)** | **`1.000`** | **`100%`** | **`0.083 ms`** | **`1.000`** | **`0.182`** | **`+0.818`** |

- **Hallucination detection rate across adversarial fixtures:** `5 / 5` (`100%`)
- **Automated CI verification:** `pytest` (including `tests/test_evals.py`) and `python -m evals.benchmark --mode offline --iterations 10` run on every push in `.github/workflows/ci.yml`.

---

## Running Live LLM Comparisons (4-Stage Pipeline vs. Single-Prompt Baseline)

Live LLM scores depend on the provider and model you choose, so no synthetic or provider-specific LLM leaderboard numbers are hard-coded here. To run a reproducible head-to-head comparison against any free or local OpenAI-compatible model (Groq, Google Gemini, or local Ollama):

```bash
cd backend
cp ../.env.example .env   # configure OPENAI_API_KEY / OPENAI_BASE_URL / OPENAI_MODEL
python -m evals.benchmark --mode live --language en --output evals/results/live_benchmark.json
```

The runner executes both `ReadmePipeline` (4 stages) and a single-prompt baseline on the exact same 5 fixtures and records wall-clock latency, grounding rates, hallucinated paths/env vars/commands, and composite score deltas to JSON.
