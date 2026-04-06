from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.watchlist import (
    AddStockToWatchlist,
    AlertCreate,
    AlertResponse,
    AlertUpdate,
    WatchlistCreate,
    WatchlistResponse,
    WatchlistUpdate,
)

router = APIRouter(prefix="/watchlists", tags=["watchlists"])
alerts_router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[WatchlistResponse])
async def list_watchlists(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[WatchlistResponse]:
    from app.services.watchlist_service import WatchlistService
    return await WatchlistService(db).list_watchlists(current_user.id)


@router.post("", response_model=WatchlistResponse, status_code=201)
async def create_watchlist(
    body: WatchlistCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WatchlistResponse:
    from app.services.watchlist_service import WatchlistService
    return await WatchlistService(db).create_watchlist(current_user.id, body)


@router.get("/{watchlist_id}", response_model=WatchlistResponse)
async def get_watchlist(
    watchlist_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WatchlistResponse:
    from app.services.watchlist_service import WatchlistService
    return await WatchlistService(db).get_watchlist(watchlist_id, current_user.id)


@router.put("/{watchlist_id}", response_model=WatchlistResponse)
async def update_watchlist(
    watchlist_id: UUID,
    body: WatchlistUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WatchlistResponse:
    from app.services.watchlist_service import WatchlistService
    return await WatchlistService(db).update_watchlist(watchlist_id, current_user.id, body)


@router.delete("/{watchlist_id}", status_code=204)
async def delete_watchlist(
    watchlist_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    from app.services.watchlist_service import WatchlistService
    await WatchlistService(db).delete_watchlist(watchlist_id, current_user.id)


@router.post("/{watchlist_id}/stocks", status_code=204)
async def add_stock(
    watchlist_id: UUID,
    body: AddStockToWatchlist,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    from app.services.watchlist_service import WatchlistService
    await WatchlistService(db).add_stock(watchlist_id, current_user.id, body.stock_id)


@router.delete("/{watchlist_id}/stocks/{stock_id}", status_code=204)
async def remove_stock(
    watchlist_id: UUID,
    stock_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    from app.services.watchlist_service import WatchlistService
    await WatchlistService(db).remove_stock(watchlist_id, current_user.id, stock_id)


# Alert endpoints
@alerts_router.get("", response_model=list[AlertResponse])
async def list_alerts(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[AlertResponse]:
    from app.services.alert_service import AlertService
    return await AlertService(db).list_alerts(current_user.id)


@alerts_router.post("", response_model=AlertResponse, status_code=201)
async def create_alert(
    body: AlertCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AlertResponse:
    from app.services.alert_service import AlertService
    return await AlertService(db).create_alert(current_user.id, body)


@alerts_router.put("/{alert_id}", response_model=AlertResponse)
async def update_alert(
    alert_id: UUID,
    body: AlertUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AlertResponse:
    from app.services.alert_service import AlertService
    return await AlertService(db).update_alert(alert_id, current_user.id, body)


@alerts_router.delete("/{alert_id}", status_code=204)
async def delete_alert(
    alert_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    from app.services.alert_service import AlertService
    await AlertService(db).delete_alert(alert_id, current_user.id)
