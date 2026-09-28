from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    github_token: str = ""
    openai_api_key: str = ""

    cors_origins: list[str] = ["http://localhost:3000", "http://frontend:3000"]

    # Any OpenAI-compatible endpoint (Groq, Gemini, OpenRouter, Ollama...). Empty = api.openai.com.
    openai_base_url: str = ""
    openai_model: str = "gpt-4o"

    rate_limit_per_hour: int = 10
    cache_ttl_seconds: int = 3600


settings = Settings()
