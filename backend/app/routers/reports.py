from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.report import (
    CompareRequest,
    ReportCreateRequest,
    ReportDetailResponse,
    ReportListParams,
    ReportResponse,
    ReportSearchParams,
    ReportStatusResponse,
)

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("", response_model=ReportResponse, status_code=202)
async def create_report(
    body: ReportCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ReportResponse:
    from app.services.report_service import ReportService
    return await ReportService(db).create_report(current_user.id, body)


@router.get("", response_model=list[ReportResponse])
async def list_reports(
    params: Annotated[ReportListParams, Query()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ReportResponse]:
    from app.services.report_service import ReportService
    return await ReportService(db).list_reports(current_user.id, params)


@router.get("/search", response_model=list[ReportResponse])
async def search_reports(
    params: Annotated[ReportSearchParams, Query()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ReportResponse]:
    from app.services.report_service import ReportService
    return await ReportService(db).search_reports(current_user.id, params)


@router.post("/compare", response_model=ReportResponse, status_code=202)
async def compare_stocks(
    body: CompareRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ReportResponse:
    from app.services.report_service import ReportService
    req = ReportCreateRequest(stock_symbols=body.stock_symbols, report_type="comparison")
    return await ReportService(db).create_report(current_user.id, req)


@router.get("/{report_id}", response_model=ReportDetailResponse)
async def get_report(
    report_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ReportDetailResponse:
    from app.services.report_service import ReportService
    return await ReportService(db).get_report(report_id, current_user.id)


@router.delete("/{report_id}", status_code=204)
async def delete_report(
    report_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    from app.services.report_service import ReportService
    await ReportService(db).delete_report(report_id, current_user.id)


@router.get("/{report_id}/status", response_model=ReportStatusResponse)
async def get_report_status(
    report_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ReportStatusResponse:
    from app.services.report_service import ReportService
    return await ReportService(db).get_report_status(report_id, current_user.id)


@router.get("/{report_id}/stream")
async def stream_report_status(
    report_id: UUID,
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StreamingResponse:
    from app.services.report_service import ReportService

    service = ReportService(db)
    return StreamingResponse(
        service.stream_report_status(
            report_id,
            current_user.id,
            request.is_disconnected,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
