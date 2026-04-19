from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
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

    # OpenAI runtime
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str | None = None
    OPENAI_MODEL: str = "gpt-5"
    OPENAI_SIMPLE_MODEL: str = "gpt-5-mini"
    OPENAI_ORGANIZATION: str | None = Field(
        default=None,
        validation_alias=AliasChoices("OPENAI_ORGANIZATION", "OPENAI_ORG_ID"),
    )
    OPENAI_PROJECT: str | None = Field(
        default=None,
        validation_alias=AliasChoices("OPENAI_PROJECT", "OPENAI_PROJECT_ID"),
    )
    OPENAI_TIMEOUT_SECONDS: float = Field(default=120.0, ge=1.0)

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
    CORS_ALLOW_ALL: bool = True

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
