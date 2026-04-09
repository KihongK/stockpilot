# backend/app/schemas/persona.py
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class PersonaCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100, pattern=r"^[a-z0-9\-]+$")
    display_name: str = Field(min_length=1, max_length=200)
    avatar: str | None = None
    system_prompt: str = Field(min_length=1)
    llm_provider: str = Field(pattern=r"^(claude|vllm)$")
    llm_model: str = Field(min_length=1, max_length=100)
    persona_type: str = Field(default="user_custom", pattern=r"^(system_preset|user_custom)$")
    role: str = Field(default="agent", pattern=r"^(secretary|manager|agent)$")
    workspace_id: UUID | None = None
    config: dict = Field(default_factory=dict)


class PersonaUpdate(BaseModel):
    display_name: str | None = Field(None, min_length=1, max_length=200)
    avatar: str | None = None
    system_prompt: str | None = Field(None, min_length=1)
    llm_provider: str | None = Field(None, pattern=r"^(claude|vllm)$")
    llm_model: str | None = Field(None, min_length=1, max_length=100)
    config: dict | None = None
    is_active: bool | None = None


class PersonaModelUpdate(BaseModel):
    llm_provider: str = Field(pattern=r"^(claude|vllm)$")
    llm_model: str = Field(min_length=1, max_length=100)


class PersonaResponse(BaseModel):
    id: UUID
    name: str
    display_name: str
    avatar: str | None
    system_prompt: str
    llm_provider: str
    llm_model: str
    persona_type: str
    role: str
    workspace_id: UUID | None
    config: dict
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PersonaStatusResponse(BaseModel):
    persona_id: UUID
    status: str  # idle | working | waiting | error
    task_summary: str | None = None
