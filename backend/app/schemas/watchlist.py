from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.stock import StockResponse


class WatchlistCreate(BaseModel):
    name: str = Field(max_length=100)


class WatchlistUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    display_order: int | None = None


class WatchlistResponse(BaseModel):
    id: UUID
    name: str
    is_default: bool
    stocks: list[StockResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class AddStockToWatchlist(BaseModel):
    stock_id: UUID


class AlertCreate(BaseModel):
    stock_id: UUID
    alert_type: Literal["price_above", "price_below", "percent_change", "volume_spike"]
    threshold_value: float


class AlertUpdate(BaseModel):
    alert_type: Literal["price_above", "price_below", "percent_change", "volume_spike"] | None = None
    threshold_value: float | None = None
    status: Literal["active", "disabled"] | None = None


class AlertResponse(BaseModel):
    id: UUID
    stock: StockResponse
    alert_type: str
    threshold_value: float
    status: str
    triggered_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}
