from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity_log import ActivityLog


class ActivityService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def log(
        self,
        action_type: str,
        summary: str,
        session_id: UUID | None = None,
        persona_id: UUID | None = None,
        workspace_id: UUID | None = None,
        metadata: dict | None = None,
    ) -> None:
        entry = ActivityLog(
            session_id=session_id,
            persona_id=persona_id,
            workspace_id=workspace_id,
            action_type=action_type,
            summary=summary,
            extra_metadata=metadata or {},
        )
        self.db.add(entry)
        await self.db.flush()

    async def query(
        self,
        workspace_id: UUID | None = None,
        persona_id: UUID | None = None,
        since: datetime | None = None,
        limit: int = 50,
    ) -> list[ActivityLog]:
        stmt = select(ActivityLog)
        if workspace_id:
            stmt = stmt.where(ActivityLog.workspace_id == workspace_id)
        if persona_id:
            stmt = stmt.where(ActivityLog.persona_id == persona_id)
        if since:
            stmt = stmt.where(ActivityLog.created_at >= since)
        stmt = stmt.order_by(ActivityLog.created_at.desc()).limit(limit)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())
