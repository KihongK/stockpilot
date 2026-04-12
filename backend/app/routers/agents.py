from functools import lru_cache
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.agent import AgentTaskResponse
from app.schemas.skill import (
    AgentResponse,
    AgentSkillBindingResponse,
    AgentSkillBindingUpdate,
    AgentSkillMatrixResponse,
)

router = APIRouter(prefix="/agents", tags=["agents"])

SUB_AGENTS_DIR: Path = Path(__file__).resolve().parents[2] / "agents" / "sub_agents"


@lru_cache(maxsize=1)
def _load_all_agents() -> list[AgentResponse]:
    """Load sub-agent definitions from filesystem once per process."""
    from agents.runtime.agent_loader import load_agents_from_dir

    defs = load_agents_from_dir(SUB_AGENTS_DIR)
    responses: list[AgentResponse] = []
    for d in defs:
        meta = d.metadata or {}
        prompt = d.system_prompt or ""
        preview = prompt.strip().split("\n\n", 1)[0][:300] if prompt else ""
        responses.append(
            AgentResponse(
                name=d.name,
                display_name=meta.get("display_name", d.name.capitalize()),
                default_skills=list(meta.get("default_skills", [])),
                allowed_skills=list(meta.get("allowed_skills", [])),
                default_model=meta.get("default_model", d.model or "gpt-5"),
                system_prompt_preview=preview,
            )
        )
    return responses


def _get_agent_names() -> list[str]:
    return [a.name for a in _load_all_agents()]


# --- Legacy task endpoints (literal routes must come before /{name}) ---


@router.get("/tasks", response_model=list[AgentTaskResponse])
async def list_tasks(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[AgentTaskResponse]:
    """List recent agent tasks (admin use)."""
    from sqlalchemy import select

    from app.models.agent_task import AgentTask

    result = await db.execute(
        select(AgentTask).order_by(AgentTask.created_at.desc()).limit(50)
    )
    return [AgentTaskResponse.model_validate(t) for t in result.scalars().all()]


@router.get("/tasks/{task_id}", response_model=AgentTaskResponse)
async def get_task(
    task_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AgentTaskResponse:
    from sqlalchemy import select

    from app.core.exceptions import NotFoundError
    from app.models.agent_task import AgentTask

    result = await db.execute(select(AgentTask).where(AgentTask.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise NotFoundError(f"Agent task {task_id} not found")
    return AgentTaskResponse.model_validate(task)


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "agents": _get_agent_names()}


# --- Sub-agent endpoints ---


@router.get("", response_model=list[AgentResponse])
async def list_agents(
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[AgentResponse]:
    """List all sub-agent definitions loaded from filesystem."""
    return _load_all_agents()


@router.get("/{name}/skills", response_model=AgentSkillMatrixResponse)
async def get_agent_skills(
    name: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AgentSkillMatrixResponse:
    """Return skill binding matrix for an agent + user."""
    from app.core.exceptions import NotFoundError
    from app.services.skill_service import SkillService

    if name not in _get_agent_names():
        raise NotFoundError(f"Agent '{name}' not found")
    bindings = await SkillService(db).get_bindings(current_user.id, name)
    return AgentSkillMatrixResponse(agent_name=name, bindings=bindings)


@router.patch("/{name}/skills/{skill_name}", response_model=AgentSkillBindingResponse)
async def update_agent_skill_binding(
    name: str,
    skill_name: str,
    body: AgentSkillBindingUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AgentSkillBindingResponse:
    """Enable/disable a skill for a given agent + user."""
    from app.core.exceptions import NotFoundError
    from app.services.skill_service import SkillService

    if name not in _get_agent_names():
        raise NotFoundError(f"Agent '{name}' not found")
    return await SkillService(db).upsert_binding(
        current_user.id, name, skill_name, body.enabled, body.model_override
    )


@router.get("/{name}", response_model=AgentResponse)
async def get_agent(
    name: str,
    current_user: Annotated[User, Depends(get_current_user)],
) -> AgentResponse:
    from app.core.exceptions import NotFoundError

    for a in _load_all_agents():
        if a.name == name:
            return a
    raise NotFoundError(f"Agent '{name}' not found")
