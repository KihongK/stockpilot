from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.cron_job import (
    CronJobCreate,
    CronJobResponse,
    CronJobRunResponse,
    CronJobUpdate,
)

router = APIRouter(prefix="/cron-jobs", tags=["cron-jobs"])


@router.get("", response_model=list[CronJobResponse])
async def list_cron_jobs(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    workspace_id: UUID | None = Query(None),
    target_persona_id: UUID | None = Query(None),
    is_active: bool | None = Query(None),
) -> list[CronJobResponse]:
    from app.services.cron_service import CronService
    return await CronService(db).list_all(
        workspace_id=workspace_id,
        target_persona_id=target_persona_id,
        is_active=is_active,
    )


@router.post("", response_model=CronJobResponse, status_code=201)
async def create_cron_job(
    body: CronJobCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> CronJobResponse:
    from app.services.cron_service import CronService
    return await CronService(db).create(body)


@router.get("/{cron_job_id}", response_model=CronJobResponse)
async def get_cron_job(
    cron_job_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> CronJobResponse:
    from app.services.cron_service import CronService
    return await CronService(db).get(cron_job_id)


@router.patch("/{cron_job_id}", response_model=CronJobResponse)
async def update_cron_job(
    cron_job_id: UUID,
    body: CronJobUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> CronJobResponse:
    from app.services.cron_service import CronService
    return await CronService(db).update(cron_job_id, body)


@router.delete("/{cron_job_id}", status_code=204)
async def delete_cron_job(
    cron_job_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    from app.services.cron_service import CronService
    await CronService(db).delete(cron_job_id)


@router.post("/{cron_job_id}/trigger", response_model=CronJobRunResponse, status_code=201)
async def trigger_cron_job(
    cron_job_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> CronJobRunResponse:
    from app.services.cron_service import CronService
    return await CronService(db).trigger_now(cron_job_id)


@router.get("/{cron_job_id}/runs", response_model=list[CronJobRunResponse])
async def get_cron_job_runs(
    cron_job_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    limit: int = Query(20),
) -> list[CronJobRunResponse]:
    from app.services.cron_service import CronService
    return await CronService(db).get_runs(cron_job_id, limit=limit)
