from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.base import BaseSchema

from app.schemas.stock import StockResponse


class WatchlistCreate(BaseSchema):
    name: str = Field(max_length=100)


class WatchlistUpdate(BaseSchema):
    name: str | None = Field(default=None, max_length=100)
    display_order: int | None = None


class WatchlistResponse(BaseSchema):
    id: UUID
    name: str
    is_default: bool
    stocks: list[StockResponse] = []
    created_at: datetime


class AddStockToWatchlist(BaseSchema):
    stock_id: UUID


class AlertCreate(BaseSchema):
    stock_id: UUID
    alert_type: Literal["price_above", "price_below", "percent_change", "volume_spike"]
    threshold_value: float


class AlertUpdate(BaseSchema):
    alert_type: Literal["price_above", "price_below", "percent_change", "volume_spike"] | None = None
    threshold_value: float | None = None
    status: Literal["active", "disabled"] | None = None


class AlertResponse(BaseSchema):
    id: UUID
    stock: StockResponse
    alert_type: str
    threshold_value: float
    status: str
    triggered_at: datetime | None
    created_at: datetime
