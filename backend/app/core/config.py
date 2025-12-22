from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    DATABASE_URL: str = "sqlite:///./app.db"
    
    # JWT
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # n8n Integration
    N8N_WEBHOOK_URL: str
    
    # AI Provider Selection
    AI_PROVIDER: str = "openai"  # Options: "openai", "gemini", or "azure_openai"
    
    # Gemini AI
    GEMINI_API_KEY: str = ""
    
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
    
    # PostgreSQL Configuration (optional, defaults to SQLite)
    POSTGRES_HOST: Optional[str] = None
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: Optional[str] = None
    POSTGRES_USER: Optional[str] = None
    POSTGRES_PASSWORD: Optional[str] = None
    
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
    
    # RapidAPI (for Yelp Fusion and other services)
    RAPIDAPI_KEY: Optional[str] = None
    
    # CORS
    ALLOWED_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


settings = Settings()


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
