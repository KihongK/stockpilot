from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "StockPilot"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://stockpilot:stockpilot@localhost:5432/stockpilot"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Qdrant
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: str | None = None

    # LLM provider registry defaults (V1 default = OpenAI/Codex-first)
    LLM_OPENAI_API_KEY: str = ""
    LLM_OPENAI_MODEL: str = "gpt-5"
    LLM_OPENAI_BASE_URL: str | None = None
    LLM_CLAUDE_API_KEY: str = ""
    LLM_CLAUDE_MODEL: str = "claude-sonnet-4-20250514"
    LLM_VLLM_BASE_URL: str = "http://localhost:8080/v1"
    LLM_VLLM_MODEL: str = "mistralai/Mistral-7B-Instruct-v0.3"

    # DART (Korea Financial Data)
    DART_API_KEY: str = ""

    # KIS (Korea Investment & Securities)
    KIS_APP_KEY: str = ""
    KIS_APP_SECRET: str = ""
    KIS_BASE_URL: str = "https://openapi.koreainvestment.com:9443"

    # JWT
    JWT_SECRET_KEY: str = "change-me-in-production-use-a-long-random-string"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    CORS_ALLOW_ALL: bool = False

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 60

    # Encryption (Fernet key — generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
    # Default is a valid dev/test key — MUST be overridden in production via .env
    ENCRYPTION_KEY: str = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="

    # Codex sidecar
    CODEX_SIDECAR_URL: str = "http://localhost:4001"
    SIDECAR_TOKEN: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
