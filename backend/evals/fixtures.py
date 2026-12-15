from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BenchmarkFixture:
    id: str
    github_data: dict
    expected_stack: list[str]
    expected_flags: dict[str, bool]
    grounded_readme: str
    hallucinated_readme: str


BENCHMARK_FIXTURES: list[BenchmarkFixture] = [
    BenchmarkFixture(
        id="fastapi-postgres-service",
        github_data={
            "repo": {
                "owner": {"login": "acme"},
                "name": "invoice-api",
                "description": "FastAPI microservice for invoice parsing",
                "language": "Python",
                "stargazers_count": 42,
                "forks_count": 5,
                "topics": ["fastapi", "postgresql"],
                "default_branch": "main",
                "license": {"spdx_id": "MIT"},
            },
            "file_tree": [
                "app/main.py",
                "app/core/config.py",
                "app/api/invoices.py",
                "tests/test_invoices.py",
                "requirements.txt",
                "Dockerfile",
                "docker-compose.yml",
                ".env.example",
                ".github/workflows/ci.yml",
            ],
            "key_files": {
                "requirements.txt": "fastapi==0.115.0\nuvicorn==0.30.0\npsycopg[binary]==3.2.0\npytest==8.3.0\n",
                ".env.example": "DATABASE_URL=postgresql://user:pass@localhost:5432/invoices\nAPI_SECRET_KEY=changeme\n",
                "docker-compose.yml": "services:\n  api:\n    build: .\n  db:\n    image: postgres:17-alpine\n",
            },
            "readme": "# invoice-api\n",
        },
        expected_stack=["Docker", "FastAPI", "GitHub Actions", "PostgreSQL", "Python"],
        expected_flags={"has_tests": True, "has_docker": True, "has_ci": True},
        grounded_readme=(
            "# invoice-api\n\n"
            "FastAPI microservice for invoice parsing.\n\n"
            "## Quick Start\n\n"
            "Configure `.env.example` with `DATABASE_URL` and `API_SECRET_KEY`, then run:\n\n"
            "```bash\n"
            "docker compose up --build\n"
            "pytest\n"
            "```\n\n"
            "## Architecture\n\n"
            "Entry point: [`app/main.py`](app/main.py), routes in `app/api/invoices.py`, "
            "and tests in `tests/test_invoices.py`.\n"
        ),
        hallucinated_readme=(
            "# invoice-api\n\n"
            "## Quick Start\n\n"
            "```bash\n"
            "git clone https://github.com/your-username/invoice-api.git\n"
            "npm run dev\n"
            "make deploy\n"
            "```\n\n"
            "Set `STRIPE_API_KEY` and `MONGO_URI` in `.env`.\n\n"
            "See `src/server.ts` and `config/settings.yaml` for details.\n"
            "```bash\n"
            "echo unclosed\n"
        ),
    ),
    BenchmarkFixture(
        id="nextjs-vitest-app",
        github_data={
            "repo": {
                "owner": {"login": "acme"},
                "name": "metric-board",
                "description": "Next.js analytics dashboard",
                "language": "TypeScript",
                "stargazers_count": 120,
                "forks_count": 14,
                "topics": ["nextjs", "tailwindcss"],
                "default_branch": "main",
                "license": {"spdx_id": "MIT"},
            },
            "file_tree": [
                "package.json",
                "next.config.mjs",
                "tsconfig.json",
                "src/app/page.tsx",
                "src/app/layout.tsx",
                "src/lib/format.test.ts",
                ".env.example",
                ".github/workflows/ci.yml",
            ],
            "key_files": {
                "package.json": (
                    '{"name": "metric-board", "scripts": {"dev": "next dev", "build": "next build", '
                    '"test": "vitest run", "lint": "eslint ."}, '
                    '"dependencies": {"next": "16.0.0", "react": "19.0.0", "tailwindcss": "3.4.0"}}'
                ),
                ".env.example": "NEXT_PUBLIC_API_URL=http://localhost:8000\n",
            },
            "readme": None,
        },
        expected_stack=["GitHub Actions", "JavaScript", "Next.js", "React", "Tailwind CSS", "TypeScript"],
        expected_flags={"has_tests": True, "has_docker": False, "has_ci": True},
        grounded_readme=(
            "# metric-board\n\n"
            "Next.js analytics dashboard.\n\n"
            "## Getting Started\n\n"
            "Set `NEXT_PUBLIC_API_URL` from `.env.example`.\n\n"
            "```bash\n"
            "npm run dev\n"
            "npm run test\n"
            "npm run build\n"
            "```\n\n"
            "## Project Structure\n\n"
            "Main page lives at [`src/app/page.tsx`](src/app/page.tsx) with unit tests in `src/lib/format.test.ts`.\n"
        ),
        hallucinated_readme=(
            "# metric-board\n\n"
            "## Setup\n\n"
            "```bash\n"
            "git clone <repo-url>\n"
            "docker compose up\n"
            "npm run e2e:cypress\n"
            "```\n\n"
            "Configure `FIREBASE_ADMIN_KEY` before starting `src/pages/index.tsx`.\n"
            "TODO: add screenshots.\n"
        ),
    ),
    BenchmarkFixture(
        id="dotnet-angular-starter",
        github_data={
            "repo": {
                "owner": {"login": "acme"},
                "name": "fullstack-starter",
                "description": "Angular + .NET + PostgreSQL Docker template",
                "language": "C#",
                "stargazers_count": 18,
                "forks_count": 3,
                "topics": ["dotnet", "angular", "postgresql"],
                "default_branch": "main",
                "license": {"spdx_id": "MIT"},
            },
            "file_tree": [
                "backend/App.API/Program.cs",
                "backend/App.API/App.API.csproj",
                "backend/tests/App.Tests.csproj",
                "frontend/package.json",
                "frontend/tsconfig.json",
                "frontend/src/main.ts",
                "docker-compose.yml",
                ".github/workflows/ci.yml",
            ],
            "key_files": {
                "backend/App.API/App.API.csproj": (
                    '<PackageReference Include="Npgsql.EntityFrameworkCore.PostgreSQL" />'
                ),
                "frontend/package.json": '{"scripts": {"start": "ng serve", "build": "ng build"}}',
                "docker-compose.yml": (
                    "services:\n  db:\n    image: postgres:17-alpine\n    environment:\n      POSTGRES_PASSWORD: dev\n"
                ),
            },
            "readme": None,
        },
        expected_stack=["C#", "Docker", "GitHub Actions", "JavaScript", "PostgreSQL", "TypeScript"],
        expected_flags={"has_tests": True, "has_docker": True, "has_ci": True},
        grounded_readme=(
            "# fullstack-starter\n\n"
            "Angular + .NET + PostgreSQL Docker template.\n\n"
            "## Quick Start\n\n"
            "Set `POSTGRES_PASSWORD` in `docker-compose.yml` and run:\n\n"
            "```bash\n"
            "docker compose up --build\n"
            "dotnet test\n"
            "npm run build\n"
            "```\n\n"
            "## Structure\n\n"
            "Backend entry point is `backend/App.API/Program.cs` and frontend entry is `frontend/src/main.ts`.\n"
        ),
        hallucinated_readme=(
            "# fullstack-starter\n\n"
            "## Installation\n\n"
            "```bash\n"
            "npm run migrate\n"
            "pytest\n"
            "```\n\n"
            "Set `MSSQL_SA_PASSWORD` and edit `backend/Startup.cs`.\n"
        ),
    ),
    BenchmarkFixture(
        id="go-cli-tool",
        github_data={
            "repo": {
                "owner": {"login": "acme"},
                "name": "logslice",
                "description": "Fast JSON log slicer CLI in Go",
                "language": "Go",
                "stargazers_count": 77,
                "forks_count": 9,
                "topics": ["go", "cli"],
                "default_branch": "main",
                "license": {"spdx_id": "Apache-2.0"},
            },
            "file_tree": [
                "cmd/logslice/main.go",
                "internal/parser/parser.go",
                "internal/parser/parser_test.go",
                "go.mod",
                "Makefile",
                ".github/workflows/test.yml",
            ],
            "key_files": {
                "go.mod": "module github.com/acme/logslice\ngo 1.23\n",
                "Makefile": "build:\n\tgo build ./cmd/logslice\ntest:\n\tgo test ./...\n",
            },
            "readme": None,
        },
        expected_stack=["GitHub Actions", "Go"],
        expected_flags={"has_tests": True, "has_docker": False, "has_ci": True},
        grounded_readme=(
            "# logslice\n\n"
            "Fast JSON log slicer CLI in Go.\n\n"
            "## Installation\n\n"
            "```bash\n"
            "make build\n"
            "make test\n"
            "```\n\n"
            "## Architecture\n\n"
            "CLI entrypoint: `cmd/logslice/main.go`; parser logic in `internal/parser/parser.go`.\n"
        ),
        hallucinated_readme=(
            "# logslice\n\n"
            "## Setup\n\n"
            "```bash\n"
            "docker compose up\n"
            "make publish-release\n"
            "```\n\n"
            "Export `LOGSLICE_CLOUD_TOKEN` and inspect `pkg/cli/root.go`.\n"
        ),
    ),
    BenchmarkFixture(
        id="python-ml-pipeline",
        github_data={
            "repo": {
                "owner": {"login": "acme"},
                "name": "vision-eval",
                "description": "Reproducible object detection evaluation pipeline",
                "language": "Python",
                "stargazers_count": 15,
                "forks_count": 2,
                "topics": ["computer-vision", "python"],
                "default_branch": "main",
                "license": {"spdx_id": "MIT"},
            },
            "file_tree": [
                "src/evaluate.py",
                "src/metrics.py",
                "configs/default.yaml",
                "tests/test_metrics.py",
                "pyproject.toml",
            ],
            "key_files": {
                "pyproject.toml": '[project]\nname = "vision-eval"\ndependencies = ["numpy", "pyyaml"]\n',
            },
            "readme": None,
        },
        expected_stack=["Python"],
        expected_flags={"has_tests": True, "has_docker": False, "has_ci": False},
        grounded_readme=(
            "# vision-eval\n\n"
            "Reproducible object detection evaluation pipeline.\n\n"
            "## Setup\n\n"
            "Install dependencies from `pyproject.toml` and run:\n\n"
            "```bash\n"
            "pytest\n"
            "```\n\n"
            "## Usage\n\n"
            "Run `src/evaluate.py` with `configs/default.yaml`.\n"
        ),
        hallucinated_readme=(
            "# vision-eval\n\n"
            "## Getting Started\n\n"
            "```bash\n"
            "git clone https://github.com/your-username/your-repo.git\n"
            "docker compose up\n"
            "```\n\n"
            "Set `WANDB_API_KEY` and run `scripts/train_yolo.py`.\n"
        ),
    ),
]
