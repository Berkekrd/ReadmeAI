from app.agents.repo_analyzer_agent import RepoAnalyzerAgent


def _github_data(files, key_files=None, **repo):
    return {
        "repo": {"owner": {"login": "octo"}, "name": "demo", "language": repo.get("language"), **repo},
        "file_tree": files,
        "key_files": key_files or {},
        "readme": "# Old readme",
    }


async def test_detects_languages_from_every_file_not_just_the_last():
    files = ["src/main.py", "web/app.tsx", "README.md"]
    analysis = await RepoAnalyzerAgent().run(_github_data(files))
    assert {"Python", "TypeScript"} <= set(analysis.tech_stack)


async def test_detects_frameworks_from_manifest_contents():
    key_files = {
        "requirements.txt": "fastapi==0.111.0\nredis>=5",
        "package.json": '{"dependencies": {"react": "^18", "next": "14.2.5"}}',
    }
    analysis = await RepoAnalyzerAgent().run(_github_data(["requirements.txt", "package.json"], key_files))
    assert {"FastAPI", "Redis", "React", "Next.js"} <= set(analysis.tech_stack)
    assert analysis.key_files == key_files
    assert analysis.existing_readme == "# Old readme"


async def test_has_tests_ignores_words_containing_test():
    analysis = await RepoAnalyzerAgent().run(_github_data(["docs/latest.md", "contest/rules.txt"]))
    assert analysis.has_tests is False


async def test_has_tests_detects_common_layouts():
    for path in ["tests/test_api.py", "src/__tests__/a.js", "pkg/util_test.go", "src/app.spec.ts"]:
        analysis = await RepoAnalyzerAgent().run(_github_data([path]))
        assert analysis.has_tests, path


async def test_docker_and_ci_flags():
    files = ["Dockerfile", ".github/workflows/ci.yml"]
    analysis = await RepoAnalyzerAgent().run(_github_data(files, license={"spdx_id": "MIT"}))
    assert analysis.has_docker and analysis.has_ci
    assert analysis.metadata.license == "MIT"
    assert {"Docker", "GitHub Actions"} <= set(analysis.tech_stack)
