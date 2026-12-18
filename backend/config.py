from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings.

    Defaults are for local development. Override any of them with an
    environment variable (AIRI_DATABASE_URL, AIRI_LLM_MODEL, ...) or
    with a line in a .env file.
    """

    model_config = SettingsConfigDict(
        env_prefix="AIRI_", env_file=".env", extra="ignore"
    )

    database_url: str = "sqlite+aiosqlite:///airi.db"
    ollama_url: str = "http://localhost:11434"
    llm_model: str = "qwen3.5:4b"
    think: bool = False