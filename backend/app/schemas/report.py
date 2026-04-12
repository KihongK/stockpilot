from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.base import BaseSchema

from app.schemas.stock import StockResponse


class ReportCreateRequest(BaseSchema):
    stock_symbols: list[str] = Field(min_length=1, max_length=5)
    report_type: Literal["comprehensive", "financial_only", "news_summary", "comparison"] = "comprehensive"
    include_community: bool = False


class ReportListParams(BaseSchema):
    status: str | None = None
    stock_symbol: str | None = None
    report_type: str | None = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=50)


class ReportResponse(BaseSchema):
    id: UUID
    title: str
    report_type: str
    status: str
    stocks: list[StockResponse] = []
    tags: list[str] = []
    created_at: datetime
    completed_at: datetime | None


class ReportDetailResponse(ReportResponse):
    content: dict | None
    content_markdown: str | None
    error_message: str | None = None


class ReportStatusResponse(BaseSchema):
    id: UUID
    status: str
    progress: float = 0.0
    current_agent: str | None = None
    error_message: str | None = None


class CompareRequest(BaseSchema):
    stock_symbols: list[str] = Field(min_length=2, max_length=5)


class ReportSearchParams(BaseSchema):
    q: str
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=50)
