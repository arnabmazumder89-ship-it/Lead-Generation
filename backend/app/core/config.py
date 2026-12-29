from pathlib import Path
from typing import Optional
from urllib.parse import quote_plus, urlparse

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings from the environment / backend/.env."""

    model_config = SettingsConfigDict(env_file=Path(__file__).resolve().parents[2] / ".env", case_sensitive=True, extra="ignore")

    # DATABASE_URL wins; otherwise it is assembled from the POSTGRES_* values.
    DATABASE_URL: Optional[str] = None
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "radar"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800
    DB_ECHO: bool = False

    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720
    COOKIE_SECURE: bool = False  # set true when served over HTTPS

    # Local model only. See services/drafting.py for the check that enforces it.
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "gemma4:12b"
    OLLAMA_TIMEOUT: int = 300

    # Your own SearXNG, for web search. Empty = web search is off.
    SEARXNG_URL: str = ""

    # Off = nothing is fetched from the internet; demo data and pasted jobs work.
    DISCOVERY_ENABLED: bool = False
    WORKER_ENABLED: bool = True


settings = Settings()


def _resolve_database_url(config: Settings) -> None:
    if not config.DATABASE_URL:
        config.DATABASE_URL = (
            f"postgresql+psycopg2://{quote_plus(config.POSTGRES_USER)}:"
            f"{quote_plus(config.POSTGRES_PASSWORD)}@"
            f"{config.POSTGRES_HOST}:{config.POSTGRES_PORT}/{config.POSTGRES_DB}"
        )
        return
    url = config.DATABASE_URL.strip()
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg2://" + url[len(prefix):]
    config.DATABASE_URL = url


_resolve_database_url(settings)


def is_local(url: str) -> bool:
    return urlparse(url).hostname in {"localhost", "127.0.0.1", "::1", "ollama", "searxng", "host.docker.internal"}


def ollama_problem(base_url: str, model: str) -> Optional[str]:
    """Why this model config would send data off the machine, or None if it is local."""
    if not is_local(base_url):
        return "OLLAMA_BASE_URL must point at this machine."
    if model.lower().endswith("cloud"):
        return f"'{model}' runs in Ollama's cloud, not locally. Set OLLAMA_MODEL to a local model."
    return None
