from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.base import BaseSchema


class ProviderCredentialCreate(BaseSchema):
    provider: str = Field(max_length=40)
    token: str = Field(description="Plaintext token — encrypted server-side before storage")


class ProviderCredentialResponse(BaseSchema):
    id: UUID
    user_id: UUID
    provider: str
    last_validated_at: datetime | None
    created_at: datetime


class ProviderTestRequest(BaseSchema):
    provider: str = Field(max_length=40)


class ProviderTestResponse(BaseSchema):
    provider: str
    valid: bool
    detail: str | None = None
