from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.cron_job import CronJob, CronJobRun
from app.schemas.cron_job import (
    CronJobCreate,
    CronJobResponse,
    CronJobRunResponse,
    CronJobUpdate,
)


class CronService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        body: CronJobCreate,
        creator_type: str = "user",
        creator_persona_id: UUID | None = None,
    ) -> CronJobResponse:
        cron_job = CronJob(
            name=body.name,
            description=body.description,
            creator_type=creator_type,
            creator_persona_id=creator_persona_id,
            target_persona_id=body.target_persona_id,
            workspace_id=body.workspace_id,
            cron_expression=body.cron_expression,
            task_template=body.task_template,
        )
        self.db.add(cron_job)
        await self.db.flush()
        await self.db.refresh(cron_job)
        return CronJobResponse.model_validate(cron_job)

    async def get(self, cron_job_id: UUID) -> CronJobResponse:
        cron_job = await self._get_or_raise(cron_job_id)
        return CronJobResponse.model_validate(cron_job)

    async def list_all(
        self,
        workspace_id: UUID | None = None,
        target_persona_id: UUID | None = None,
        is_active: bool | None = None,
    ) -> list[CronJobResponse]:
        stmt = select(CronJob)
        if workspace_id is not None:
            stmt = stmt.where(CronJob.workspace_id == workspace_id)
        if target_persona_id is not None:
            stmt = stmt.where(CronJob.target_persona_id == target_persona_id)
        if is_active is not None:
            stmt = stmt.where(CronJob.is_active.is_(is_active))
        stmt = stmt.order_by(CronJob.created_at)

        result = await self.db.execute(stmt)
        cron_jobs = result.scalars().all()
        return [CronJobResponse.model_validate(j) for j in cron_jobs]

    async def update(self, cron_job_id: UUID, body: CronJobUpdate) -> CronJobResponse:
        cron_job = await self._get_or_raise(cron_job_id)
        update_data = body.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(cron_job, field, value)
        await self.db.flush()
        await self.db.refresh(cron_job)
        return CronJobResponse.model_validate(cron_job)

    async def delete(self, cron_job_id: UUID) -> None:
        cron_job = await self._get_or_raise(cron_job_id)
        await self.db.delete(cron_job)
        await self.db.flush()

    async def get_runs(
        self, cron_job_id: UUID, limit: int = 20
    ) -> list[CronJobRunResponse]:
        await self._get_or_raise(cron_job_id)
        stmt = (
            select(CronJobRun)
            .where(CronJobRun.cron_job_id == cron_job_id)
            .order_by(CronJobRun.started_at.desc().nullslast())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        runs = result.scalars().all()
        return [CronJobRunResponse.model_validate(r) for r in runs]

    async def trigger_now(self, cron_job_id: UUID) -> CronJobRunResponse:
        await self._get_or_raise(cron_job_id)
        run = CronJobRun(
            cron_job_id=cron_job_id,
            status="queued",
        )
        self.db.add(run)
        await self.db.flush()
        await self.db.refresh(run)
        return CronJobRunResponse.model_validate(run)

    async def _get_or_raise(self, cron_job_id: UUID) -> CronJob:
        result = await self.db.execute(
            select(CronJob).where(CronJob.id == cron_job_id)
        )
        cron_job = result.scalar_one_or_none()
        if cron_job is None:
            raise NotFoundError(f"CronJob {cron_job_id} not found")
        return cron_job
