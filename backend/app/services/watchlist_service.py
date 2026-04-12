from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.watchlist import Watchlist, WatchlistItem
from app.schemas.stock import StockResponse
from app.schemas.watchlist import (
    WatchlistCreate,
    WatchlistResponse,
    WatchlistUpdate,
)


class WatchlistService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_watchlists(self, user_id: UUID) -> list[WatchlistResponse]:
        """List all watchlists for a user."""
        result = await self.db.execute(
            select(Watchlist)
            .where(Watchlist.user_id == user_id)
            .options(selectinload(Watchlist.items))
            .order_by(Watchlist.display_order.asc())
        )
        watchlists = result.scalars().all()
        return [self._to_response(w) for w in watchlists]

    async def create_watchlist(self, user_id: UUID, body: WatchlistCreate) -> WatchlistResponse:
        """Create a new watchlist."""
        watchlist = Watchlist(user_id=user_id, name=body.name)
        self.db.add(watchlist)
        await self.db.flush()
        await self.db.refresh(watchlist)
        # Newly created watchlist has no items — return explicitly to avoid lazy-load
        return WatchlistResponse(
            id=watchlist.id,
            name=watchlist.name,
            is_default=watchlist.is_default,
            stocks=[],
            created_at=watchlist.created_at,
        )

    async def get_watchlist(self, watchlist_id: UUID, user_id: UUID) -> WatchlistResponse:
        """Get a watchlist by ID, verifying ownership."""
        result = await self.db.execute(
            select(Watchlist)
            .where(Watchlist.id == watchlist_id)
            .options(selectinload(Watchlist.items).selectinload(WatchlistItem.stock))
        )
        watchlist = result.scalar_one_or_none()
        if watchlist is None:
            raise NotFoundError(f"Watchlist {watchlist_id} not found")
        if watchlist.user_id != user_id:
            raise ForbiddenError()
        return self._to_response(watchlist)

    async def update_watchlist(
        self, watchlist_id: UUID, user_id: UUID, body: WatchlistUpdate
    ) -> WatchlistResponse:
        """Update watchlist name or display order."""
        watchlist = await self._get_owned(watchlist_id, user_id)
        if body.name is not None:
            watchlist.name = body.name
        if body.display_order is not None:
            watchlist.display_order = body.display_order
        await self.db.flush()
        # Re-fetch with selectinload to avoid lazy-load error in _to_response
        return await self.get_watchlist(watchlist_id, user_id)

    async def delete_watchlist(self, watchlist_id: UUID, user_id: UUID) -> None:
        """Delete a watchlist."""
        watchlist = await self._get_owned(watchlist_id, user_id)
        await self.db.delete(watchlist)

    async def add_stock(self, watchlist_id: UUID, user_id: UUID, stock_id: UUID) -> None:
        """Add a stock to a watchlist."""
        await self._get_owned(watchlist_id, user_id)
        item = WatchlistItem(watchlist_id=watchlist_id, stock_id=stock_id)
        self.db.add(item)
        await self.db.flush()

    async def remove_stock(self, watchlist_id: UUID, user_id: UUID, stock_id: UUID) -> None:
        """Remove a stock from a watchlist."""
        await self._get_owned(watchlist_id, user_id)
        result = await self.db.execute(
            select(WatchlistItem).where(
                WatchlistItem.watchlist_id == watchlist_id,
                WatchlistItem.stock_id == stock_id,
            )
        )
        item = result.scalar_one_or_none()
        if item:
            await self.db.delete(item)

    async def _get_owned(self, watchlist_id: UUID, user_id: UUID) -> Watchlist:
        result = await self.db.execute(select(Watchlist).where(Watchlist.id == watchlist_id))
        watchlist = result.scalar_one_or_none()
        if watchlist is None:
            raise NotFoundError(f"Watchlist {watchlist_id} not found")
        if watchlist.user_id != user_id:
            raise ForbiddenError()
        return watchlist

    def _to_response(self, watchlist: Watchlist) -> WatchlistResponse:
        stocks = []
        for item in getattr(watchlist, "items", []):
            if hasattr(item, "stock") and item.stock:
                stocks.append(StockResponse.model_validate(item.stock))
        return WatchlistResponse(
            id=watchlist.id,
            name=watchlist.name,
            is_default=watchlist.is_default,
            stocks=stocks,
            created_at=watchlist.created_at,
        )
