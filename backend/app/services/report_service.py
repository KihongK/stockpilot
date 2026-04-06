from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.report import Report, ReportStock
from app.models.stock import Stock
from app.schemas.report import (
    ReportCreateRequest,
    ReportDetailResponse,
    ReportListParams,
    ReportResponse,
    ReportSearchParams,
    ReportStatusResponse,
)
from app.schemas.stock import StockResponse


class ReportService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_report(self, user_id: UUID, body: ReportCreateRequest) -> ReportResponse:
        """Create a new report generation job."""
        # Resolve stock symbols to IDs
        stocks_result = await self.db.execute(
            select(Stock).where(Stock.symbol.in_(body.stock_symbols))
        )
        stocks = stocks_result.scalars().all()
        if not stocks:
            from app.core.exceptions import BadRequestError
            raise BadRequestError("No valid stock symbols provided")

        title = f"{body.report_type.title()} Analysis: {', '.join(s.symbol for s in stocks)}"
        report = Report(
            user_id=user_id,
            title=title,
            report_type=body.report_type,
            status="pending",
            tags=[s.symbol for s in stocks],
        )
        self.db.add(report)
        await self.db.flush()

        for stock in stocks:
            self.db.add(ReportStock(report_id=report.id, stock_id=stock.id))

        await self.db.flush()
        await self.db.refresh(report)

        # TODO: enqueue background report generation task
        return self._to_response(report, stocks)

    async def list_reports(self, user_id: UUID, params: ReportListParams) -> list[ReportResponse]:
        """List reports for a user with optional filters."""
        query = (
            select(Report)
            .where(Report.user_id == user_id)
            .options(selectinload(Report.report_stocks).selectinload(ReportStock.stock))
            .order_by(Report.created_at.desc())
        )
        if params.status:
            query = query.where(Report.status == params.status)
        if params.report_type:
            query = query.where(Report.report_type == params.report_type)
        query = query.offset((params.page - 1) * params.size).limit(params.size)

        result = await self.db.execute(query)
        reports = result.scalars().all()
        return [self._to_response(r, [rs.stock for rs in r.report_stocks]) for r in reports]

    async def get_report(self, report_id: UUID, user_id: UUID) -> ReportDetailResponse:
        """Get full report detail."""
        report = await self._get_owned(report_id, user_id)
        stocks = [rs.stock for rs in report.report_stocks]
        return ReportDetailResponse(
            id=report.id,
            title=report.title,
            report_type=report.report_type,
            status=report.status,
            stocks=[StockResponse.model_validate(s) for s in stocks],
            tags=report.tags or [],
            created_at=report.created_at,
            completed_at=report.completed_at,
            content=report.content,
            content_markdown=report.content_markdown,
            error_message=report.error_message,
        )

    async def delete_report(self, report_id: UUID, user_id: UUID) -> None:
        """Delete a report."""
        report = await self._get_owned(report_id, user_id)
        await self.db.delete(report)

    async def get_report_status(self, report_id: UUID, user_id: UUID) -> ReportStatusResponse:
        """Poll report generation status."""
        report = await self._get_owned(report_id, user_id)
        progress_map = {"pending": 0.0, "generating": 0.5, "completed": 1.0, "failed": 0.0}
        return ReportStatusResponse(
            id=report.id,
            status=report.status,
            progress=progress_map.get(report.status, 0.0),
            error_message=report.error_message,
        )

    async def search_reports(self, user_id: UUID, params: ReportSearchParams) -> list[ReportResponse]:
        """Full-text search across user's reports."""
        query = (
            select(Report)
            .where(
                Report.user_id == user_id,
                Report.title.ilike(f"%{params.q}%"),
            )
            .options(selectinload(Report.report_stocks).selectinload(ReportStock.stock))
            .order_by(Report.created_at.desc())
            .offset((params.page - 1) * params.size)
            .limit(params.size)
        )
        result = await self.db.execute(query)
        reports = result.scalars().all()
        return [self._to_response(r, [rs.stock for rs in r.report_stocks]) for r in reports]

    async def _get_owned(self, report_id: UUID, user_id: UUID) -> Report:
        result = await self.db.execute(
            select(Report)
            .where(Report.id == report_id)
            .options(selectinload(Report.report_stocks).selectinload(ReportStock.stock))
        )
        report = result.scalar_one_or_none()
        if report is None:
            raise NotFoundError(f"Report {report_id} not found")
        if report.user_id != user_id:
            raise ForbiddenError()
        return report

    def _to_response(self, report: Report, stocks: list) -> ReportResponse:
        return ReportResponse(
            id=report.id,
            title=report.title,
            report_type=report.report_type,
            status=report.status,
            stocks=[StockResponse.model_validate(s) for s in stocks if s],
            tags=report.tags or [],
            created_at=report.created_at,
            completed_at=report.completed_at,
        )
