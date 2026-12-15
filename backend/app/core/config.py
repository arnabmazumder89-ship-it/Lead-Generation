from typing import Optional
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    # Leave DATABASE_URL unset to have it assembled from the POSTGRES_* values
    # below. Set it explicitly to point at a managed instance (or anything else
    # SQLAlchemy speaks) and it wins outright.
    DATABASE_URL: Optional[str] = None

    # JWT
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # n8n Integration
    N8N_WEBHOOK_URL: str
    
    # AI Provider Selection
    AI_PROVIDER: str = "openai"  # openai | gemini | azure_openai | ollama

    # Gemini AI
    GEMINI_API_KEY: str = ""

    # Ollama (local / OpenAI-compatible). No API key needed; the model must be
    # pulled and Ollama running. Set OLLAMA_MODEL to whatever `ollama list`
    # shows (e.g. "llama3.1", "nemotron-mini", "minimax-m2.5:cloud").
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "llama3.1"
    # Reasoning models can be slow on the first token; keep the ceiling high.
    OLLAMA_TIMEOUT: int = 180
    
    # Azure OpenAI
    AZURE_OPENAI_API_KEY: str = ""
    AZURE_OPENAI_ENDPOINT: str = ""
    AZURE_OPENAI_API_VERSION: str = "2024-02-15-preview"
    AZURE_OPENAI_DEPLOYMENT_NAME: str = ""  # Default deployment (e.g., assurance_gpt4_32k)
    AZURE_OPENAI_GPT4O_DEPLOYMENT: str = ""  # GPT-4o deployment (e.g., assurance-gpt-4o)
    AZURE_OPENAI_GPT41_DEPLOYMENT: str = ""  # GPT-4.1 deployment (e.g., gpt-4.1)
    AZURE_OPENAI_VISION_DEPLOYMENT: str = ""  # Vision deployment (e.g., assurance_gpt_vision)
    AZURE_OPENAI_GPT4O_API_VERSION: str = "2024-08-01-preview"  # For GPT-4o
    AZURE_OPENAI_GPT41_API_VERSION: str = "2025-01-01-preview"  # For GPT-4.1

    # Generic OpenAI-style aliases (for Azure-hosted deployments)
    OPENAI_API_TYPE: Optional[str] = None
    OPENAI_API_VERSION: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: Optional[str] = None  # For OpenRouter, DeepSeek, or custom endpoints
    OPENAI_MODEL_NAME: Optional[str] = None  # Model name to use (e.g., deepseek/deepseek-chat)
    DEPLOYMENT_NAME: Optional[str] = None
    GPT4O_DEPLOYMENT_NAME: Optional[str] = None
    GPT41_DEPLOYMENT_NAME: Optional[str] = None
    VISION_DEPLOYMENT_NAME: Optional[str] = None
    GPT4O_API_VERSION: Optional[str] = None
    GPT41_API_VERSION: Optional[str] = None
    
    # Redis Configuration
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None
    
    # Celery Configuration
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    
    # PostgreSQL Configuration
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "lead_generation"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"

    # Connection pool. Postgres, unlike SQLite, holds real server-side
    # connections, so the pool has to be bounded and recycled.
    #
    # These are PER PROCESS. The ceiling is
    #   (uvicorn workers + celery workers) x (DB_POOL_SIZE + DB_MAX_OVERFLOW)
    # and it has to stay under the server's max_connections (default 100).
    # 5 + 10 leaves room for 4 uvicorn workers and a couple of Celery workers.
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30       # seconds to wait for a free connection
    DB_POOL_RECYCLE: int = 1800     # drop connections older than 30 min
    DB_ECHO: bool = False

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_STORAGE_URL: str = "redis://localhost:6379/2"
    
    # Performance
    ENABLE_GZIP: bool = True
    CACHE_ENABLED: bool = True
    CACHE_TTL_DEFAULT: int = 300  # 5 minutes
    
    # Google Custom Search API (for web lead search)
    GOOGLE_API_KEY: Optional[str] = None
    GOOGLE_SEARCH_ENGINE_ID: Optional[str] = None
    # Optional dedicated key for Custom Search, so it can be restricted to the
    # Custom Search API while GOOGLE_API_KEY stays a Maps-only (Places +
    # Geocoding) key. Custom Search is not a Maps Platform product, so it can't
    # live on a Maps-restricted key. When unset, Custom Search falls back to
    # GOOGLE_API_KEY — existing single-key setups keep working unchanged.
    GOOGLE_SEARCH_API_KEY: Optional[str] = None
    
    # RapidAPI (for Yelp Fusion and other services)
    RAPIDAPI_KEY: Optional[str] = None
    
    # CORS
    ALLOWED_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


settings = Settings()


def _resolve_database_url(config: Settings) -> None:
    """Fill in DATABASE_URL from the POSTGRES_* parts, and normalise the driver.

    Hosted Postgres providers hand out ``postgres://`` URLs, which SQLAlchemy 2
    no longer recognises, so rewrite those onto the psycopg2 driver rather than
    failing at engine construction with an opaque error.
    """
    if not config.DATABASE_URL:
        config.DATABASE_URL = (
            f"postgresql+psycopg2://{quote_plus(config.POSTGRES_USER)}:"
            f"{quote_plus(config.POSTGRES_PASSWORD)}@"
            f"{config.POSTGRES_HOST}:{config.POSTGRES_PORT}/{config.POSTGRES_DB}"
        )
        return

    url = config.DATABASE_URL.strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    config.DATABASE_URL = url


_resolve_database_url(settings)


def _apply_openai_aliases(config: Settings) -> None:
    """Normalize generic OpenAI-style env vars into Azure-specific settings."""
    if config.OPENAI_API_KEY:
        config.AZURE_OPENAI_API_KEY = config.OPENAI_API_KEY
    if config.OPENAI_API_VERSION:
        config.AZURE_OPENAI_API_VERSION = config.OPENAI_API_VERSION
    if config.DEPLOYMENT_NAME:
        config.AZURE_OPENAI_DEPLOYMENT_NAME = config.DEPLOYMENT_NAME
    if config.GPT4O_DEPLOYMENT_NAME:
        config.AZURE_OPENAI_GPT4O_DEPLOYMENT = config.GPT4O_DEPLOYMENT_NAME
    if config.GPT41_DEPLOYMENT_NAME:
        config.AZURE_OPENAI_GPT41_DEPLOYMENT = config.GPT41_DEPLOYMENT_NAME
    if config.VISION_DEPLOYMENT_NAME:
        config.AZURE_OPENAI_VISION_DEPLOYMENT = config.VISION_DEPLOYMENT_NAME
    if config.GPT4O_API_VERSION:
        config.AZURE_OPENAI_GPT4O_API_VERSION = config.GPT4O_API_VERSION
    if config.GPT41_API_VERSION:
        config.AZURE_OPENAI_GPT41_API_VERSION = config.GPT41_API_VERSION
    if config.OPENAI_API_TYPE == "azure" and config.AI_PROVIDER != "azure_openai":
        config.AI_PROVIDER = "azure_openai"


_apply_openai_aliases(settings)
