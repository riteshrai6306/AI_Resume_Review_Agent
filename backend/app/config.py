# env vars, settings (Pydantic BaseSettings)
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # --- App ---
    APP_NAME: str = "Resume Review Agent"
    ENV: str = "development"

    # --- Database ---
    # Local dev (docker-compose service name 'db'):
    # postgresql://postgres:postgres@db:5432/resume_agent
    DATABASE_URL: str

    # --- LLM Provider (dynamic) ---
    LLM_PROVIDER: str = "openai"          # openai | gemini | anthropic
    LLM_MODEL: str = "gpt-4o-mini"
    OPENAI_API_KEY: str | None = None
    GEMINI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None

    # --- Misc ---
    MAX_UPLOAD_MB: int = 5

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    # cached so we don't re-parse .env on every request — settings
    # are read once per process lifetime
    return Settings()