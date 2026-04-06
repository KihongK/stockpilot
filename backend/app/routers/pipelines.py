from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.pipeline import PipelineStatusResponse, PipelineTriggerResponse

router = APIRouter(prefix="/pipelines", tags=["pipelines"])

PIPELINE_NAMES = ["dart_financials", "stock_prices", "naver_news", "brokerage_reports"]


@router.get("", response_model=list[PipelineStatusResponse])
async def list_pipelines(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[PipelineStatusResponse]:
    from sqlalchemy import select
    from app.models.pipeline_run import PipelineRun
    statuses = []
    for name in PIPELINE_NAMES:
        result = await db.execute(
            select(PipelineRun)
            .where(PipelineRun.pipeline_name == name)
            .order_by(PipelineRun.started_at.desc())
            .limit(1)
        )
        run = result.scalar_one_or_none()
        statuses.append(
            PipelineStatusResponse(
                pipeline_name=name,
                status=run.status if run else "idle",
                last_run_at=run.started_at if run else None,
                next_run_at=run.next_run_at if run else None,
                records_processed=run.records_processed if run else None,
            )
        )
    return statuses


@router.post("/{pipeline_name}/trigger", response_model=PipelineTriggerResponse)
async def trigger_pipeline(
    pipeline_name: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PipelineTriggerResponse:
    from app.core.exceptions import NotFoundError
    if pipeline_name not in PIPELINE_NAMES:
        raise NotFoundError(f"Pipeline '{pipeline_name}' not found")
    # TODO: enqueue pipeline job via APScheduler / Redis queue
    return PipelineTriggerResponse(
        pipeline_name=pipeline_name,
        message=f"Pipeline '{pipeline_name}' triggered",
        run_id="pending",
    )


@router.get("/{pipeline_name}/history", response_model=list[PipelineStatusResponse])
async def pipeline_history(
    pipeline_name: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[PipelineStatusResponse]:
    from sqlalchemy import select
    from app.models.pipeline_run import PipelineRun
    result = await db.execute(
        select(PipelineRun)
        .where(PipelineRun.pipeline_name == pipeline_name)
        .order_by(PipelineRun.started_at.desc())
        .limit(20)
    )
    runs = result.scalars().all()
    return [
        PipelineStatusResponse(
            pipeline_name=r.pipeline_name,
            status=r.status,
            last_run_at=r.started_at,
            next_run_at=r.next_run_at,
            records_processed=r.records_processed,
        )
        for r in runs
    ]
