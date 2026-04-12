# backend/app/schemas/workspace.py
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.base import BaseSchema

from app.schemas.persona import PersonaResponse


class WorkspaceCreate(BaseSchema):
    name: str = Field(min_length=1, max_length=100, pattern=r"^[a-z0-9\-]+$")
    description: str = Field(default="")
    config: dict = Field(default_factory=dict)


class WorkspaceUpdate(BaseSchema):
    description: str | None = None
    config: dict | None = None
    is_active: bool | None = None


class WorkspaceResponse(BaseSchema):
    id: UUID
    name: str
    description: str
    manager_persona_id: UUID | None
    config: dict
    is_active: bool
    created_at: datetime
    updated_at: datetime


class WorkspaceDetailResponse(WorkspaceResponse):
    manager: PersonaResponse | None = None
    personas: list[PersonaResponse] = []
