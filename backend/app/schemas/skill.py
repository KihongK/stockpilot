from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.base import BaseSchema


class SkillCreate(BaseSchema):
    name: str = Field(max_length=120)
    agent_types: list[str] = Field(default_factory=list)
    body: str = ""
    frontmatter: dict[str, Any] = Field(default_factory=dict)


class SkillUpdate(BaseSchema):
    name: str | None = Field(default=None, max_length=120)
    agent_types: list[str] | None = None
    body: str | None = None
    frontmatter: dict[str, Any] | None = None


class SkillResponse(BaseSchema):
    id: UUID
    name: str
    source: str
    agent_types: list[str]
    body: str
    frontmatter: dict[str, Any]
    owner_user_id: UUID | None
    version: int
    created_at: datetime
    updated_at: datetime


class SkillRevisionResponse(BaseSchema):
    id: UUID
    skill_id: UUID
    body: str
    frontmatter: dict[str, Any]
    created_by_user_id: UUID
    created_at: datetime


class AgentSkillBindingUpdate(BaseSchema):
    enabled: bool
    model_override: str | None = None


class AgentSkillBindingResponse(BaseSchema):
    id: UUID
    user_id: UUID
    agent_name: str
    skill_name: str
    enabled: bool
    model_override: str | None
    created_at: datetime


class AgentResponse(BaseSchema):
    name: str
    display_name: str
    default_skills: list[str]
    allowed_skills: list[str]
    default_model: str
    system_prompt_preview: str


class AgentSkillMatrixResponse(BaseSchema):
    agent_name: str
    bindings: list[AgentSkillBindingResponse]
