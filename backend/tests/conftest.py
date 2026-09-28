import os

# Keep tests independent of a developer's local .env.
os.environ.setdefault("OPENAI_API_KEY", "test-key")
os.environ.setdefault("GITHUB_TOKEN", "")
