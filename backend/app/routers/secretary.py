from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.activity_log import ActivityLog
from app.models.chat import ChatSession
from app.models.user import User
from app.services.activity_service import ActivityService

router = APIRouter(prefix="/secretary", tags=["secretary"])


class ActivityLogResponse(BaseModel):
    id: UUID
    session_id: UUID | None
    persona_id: UUID | None
    workspace_id: UUID | None
    action_type: str
    summary: str
    extra_metadata: dict
    created_at: datetime

    model_config = {"from_attributes": True}


class ActivitySummaryResponse(BaseModel):
    total_count: int
    by_action_type: dict[str, int]
    by_workspace: dict[str, int]


@router.get("/activities", response_model=list[ActivityLogResponse])
async def list_activities(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    workspace_id: UUID | None = Query(None),
    persona_id: UUID | None = Query(None),
    since: datetime | None = Query(None),
    limit: int = Query(50, ge=1, le=500),
) -> list[ActivityLogResponse]:
    logs = await ActivityService(db).query(
        workspace_id=workspace_id,
        persona_id=persona_id,
        since=since,
        limit=limit,
    )
    return [ActivityLogResponse.model_validate(log) for log in logs]


@router.get("/summary", response_model=ActivitySummaryResponse)
async def get_summary(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    since: datetime | None = Query(None),
) -> ActivitySummaryResponse:
    if since is None:
        since = datetime.now(tz=timezone.utc) - timedelta(hours=24)

    logs = await ActivityService(db).query(since=since, limit=1000)

    by_action_type: Counter[str] = Counter()
    by_workspace: Counter[str] = Counter()

    for log in logs:
        by_action_type[log.action_type] += 1
        if log.workspace_id is not None:
            by_workspace[str(log.workspace_id)] += 1

    return ActivitySummaryResponse(
        total_count=len(logs),
        by_action_type=dict(by_action_type),
        by_workspace=dict(by_workspace),
    )


@router.delete("/sessions/{session_id}", status_code=204)
async def archive_session(
    session_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    result = await db.execute(select(ChatSession).where(ChatSession.id == session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    session.is_active = False
    await db.flush()
