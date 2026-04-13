from typing import Annotated

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.base import PaginatedResponse
from app.schemas.stock import (
    MarketNewsParams,
    NewsResponse,
    PriceHistoryParams,
    PricePoint,
    StockDetailResponse,
    StockListParams,
    StockResponse,
)

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("", response_model=PaginatedResponse[StockResponse])
async def list_stocks(
    params: Annotated[StockListParams, Query()],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PaginatedResponse[StockResponse]:
    from app.services.stock_service import StockService
    return await StockService(db).list_stocks(params)


@router.get("/market/news", response_model=list[NewsResponse])
async def get_market_news(
    params: Annotated[MarketNewsParams, Query()],
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> list[NewsResponse]:
    from app.services.stock_service import StockService
    return await StockService(db).get_market_news(params)


@router.get("/{symbol}", response_model=StockDetailResponse)
async def get_stock(
    symbol: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StockDetailResponse:
    from app.services.stock_service import StockService
    return await StockService(db).get_stock(symbol)


@router.get("/{symbol}/prices", response_model=list[PricePoint])
async def get_prices(
    symbol: str,
    params: Annotated[PriceHistoryParams, Query()],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[PricePoint]:
    from app.services.stock_service import StockService
    return await StockService(db).get_prices(symbol, params)


@router.get("/{symbol}/financials")
async def get_financials(
    symbol: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[dict]:
    from app.services.stock_service import StockService
    return await StockService(db).get_financials(symbol)


@router.get("/{symbol}/news")
async def get_news(
    symbol: str,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return {"items": [], "total": 0, "page": page, "size": size, "pages": 0}


@router.get("/{symbol}/reports")
async def get_brokerage_reports(
    symbol: str,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return {"items": [], "total": 0, "page": page, "size": size, "pages": 0}


@router.websocket("/ws/prices")
async def ws_prices(websocket: WebSocket) -> None:
    """WebSocket endpoint for real-time price updates."""
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()
            symbols: list[str] = data.get("symbols", [])
            # TODO: subscribe to Redis pub/sub channels for these symbols
            await websocket.send_json({"subscribed": symbols})
    except WebSocketDisconnect:
        pass
