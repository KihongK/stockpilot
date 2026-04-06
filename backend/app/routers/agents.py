from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.agent import AgentTaskResponse

router = APIRouter(prefix="/agents", tags=["agents"])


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
    from app.models.agent_task import AgentTask
    from app.core.exceptions import NotFoundError
    result = await db.execute(select(AgentTask).where(AgentTask.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise NotFoundError(f"Agent task {task_id} not found")
    return AgentTaskResponse.model_validate(task)


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "agents": ["financial", "news", "research", "analyst", "report"]}
