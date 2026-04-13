from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.base import BaseSchema


class StockListParams(BaseSchema):
    q: str | None = None
    market: Literal["KOSPI", "KOSDAQ"] | None = None
    sector: str | None = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)


class StockResponse(BaseSchema):
    id: UUID
    symbol: str
    name_ko: str
    name_en: str | None
    market: str
    sector: str | None
    current_price: int | None = None
    change_rate: float | None = None
    volume: int | None = None


class FinancialSummary(BaseSchema):
    fiscal_year: int
    fiscal_quarter: int
    revenue: int | None
    operating_profit: int | None
    net_income: int | None
    per: float | None
    pbr: float | None
    roe: float | None
    debt_ratio: float | None


class PricePoint(BaseSchema):
    date: date
    open: int
    high: int
    low: int
    close: int
    volume: int
    change_rate: float | None


class StockDetailResponse(StockResponse):
    industry: str | None
    listing_date: date | None
    latest_financials: FinancialSummary | None = None
    price_history_30d: list[PricePoint] = []


class PriceHistoryParams(BaseSchema):
    start_date: date | None = None
    end_date: date | None = None
    interval: Literal["day", "week", "month"] = "day"


class NewsResponse(BaseSchema):
    id: UUID
    title: str
    source: str
    source_url: str
    published_at: datetime


class MarketNewsParams(BaseSchema):
    size: int = Field(default=20, ge=1, le=100)
