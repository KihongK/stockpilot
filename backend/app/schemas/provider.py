from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator

from app.provider_labels import normalize_credential_provider
from app.schemas.base import BaseSchema


class ProviderCredentialCreate(BaseSchema):
    provider: str = Field(max_length=40)
    token: str = Field(description="Plaintext token — encrypted server-side before storage")

    @field_validator("provider")
    @classmethod
    def _normalize_provider(cls, value: str) -> str:
        return normalize_credential_provider(value)


class ProviderCredentialResponse(BaseSchema):
    id: UUID
    user_id: UUID
    provider: str
    last_validated_at: datetime | None
    created_at: datetime

    @field_validator("provider", mode="before")
    @classmethod
    def _normalize_provider(cls, value: str) -> str:
        return normalize_credential_provider(value)


class ProviderTestRequest(BaseSchema):
    provider: str = Field(max_length=40)

    @field_validator("provider")
    @classmethod
    def _normalize_provider(cls, value: str) -> str:
        return normalize_credential_provider(value)


class ProviderTestResponse(BaseSchema):
    provider: str
    valid: bool
    detail: str | None = None

    @field_validator("provider", mode="before")
    @classmethod
    def _normalize_provider(cls, value: str) -> str:
        return normalize_credential_provider(value)
