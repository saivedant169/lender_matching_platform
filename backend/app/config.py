"""Application settings, loaded from environment / .env file."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")

    app_name: str = "Lender Matching Platform"

    # Defaults to a local SQLite file so the API runs with zero external services.
    # docker-compose overrides this with a PostgreSQL DSN.
    database_url: str = "sqlite:///./lender_matching.db"

    # Re-seed the catalog of lenders on startup if the table is empty.
    seed_on_startup: bool = True

    # Origins permitted by CORS (the Vite dev server by default).
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
