from datetime import date, timedelta
from uuid import UUID

import math

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.financial_statement import FinancialStatement
from app.models.news_article import NewsArticle
from app.models.stock import Stock
from app.models.stock_price import StockPrice, StockPriceRealtime
from app.schemas.base import PaginatedResponse
from app.schemas.stock import (
    FinancialSummary,
    MarketNewsParams,
    NewsResponse,
    PriceHistoryParams,
    PricePoint,
    StockDetailResponse,
    StockListParams,
    StockResponse,
)


class StockService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_stocks(self, params: StockListParams) -> PaginatedResponse[StockResponse]:
        """List stocks with optional filtering and pagination."""
        base_filter = [Stock.is_active.is_(True)]
        if params.market:
            base_filter.append(Stock.market == params.market)
        if params.sector:
            base_filter.append(Stock.sector == params.sector)
        if params.q:
            base_filter.append(
                Stock.name_ko.ilike(f"%{params.q}%") | Stock.symbol.ilike(f"%{params.q}%")
            )

        count_result = await self.db.execute(select(func.count()).select_from(Stock).where(*base_filter))
        total = count_result.scalar_one()

        query = select(Stock).where(*base_filter).offset((params.page - 1) * params.size).limit(params.size)
        result = await self.db.execute(query)
        stocks = result.scalars().all()

        items = [await self._enrich_stock_response(s) for s in stocks]
        return PaginatedResponse(items=items, total=total, page=params.page, size=params.size, pages=math.ceil(total / params.size) if total else 0)

    async def get_stock(self, symbol: str) -> StockDetailResponse:
        """Get full stock detail with latest price and 30-day history."""
        result = await self.db.execute(select(Stock).where(Stock.symbol == symbol))
        stock = result.scalar_one_or_none()
        if stock is None:
            raise NotFoundError(f"Stock '{symbol}' not found")

        realtime = await self._get_realtime(stock.id)
        financials = await self._get_latest_financials(stock.id)
        history = await self._get_price_history(stock.id, days=30)

        return StockDetailResponse(
            id=stock.id,
            symbol=stock.symbol,
            name_ko=stock.name_ko,
            name_en=stock.name_en,
            market=stock.market,
            sector=stock.sector,
            industry=stock.industry,
            listing_date=stock.listing_date,
            current_price=realtime.current_price if realtime else None,
            change_rate=float(realtime.change_rate) if realtime else None,
            volume=realtime.volume if realtime else None,
            latest_financials=financials,
            price_history_30d=history,
        )

    async def get_prices(self, symbol: str, params: PriceHistoryParams) -> list[PricePoint]:
        """Get historical OHLCV data for a symbol."""
        result = await self.db.execute(select(Stock.id).where(Stock.symbol == symbol))
        stock_id = result.scalar_one_or_none()
        if stock_id is None:
            raise NotFoundError(f"Stock '{symbol}' not found")

        query = select(StockPrice).where(StockPrice.stock_id == stock_id)
        if params.start_date:
            query = query.where(StockPrice.price_date >= params.start_date)
        if params.end_date:
            query = query.where(StockPrice.price_date <= params.end_date)
        query = query.order_by(StockPrice.price_date.asc())

        rows = await self.db.execute(query)
        return [
            PricePoint(
                date=r.price_date,
                open=r.open_price,
                high=r.high_price,
                low=r.low_price,
                close=r.close_price,
                volume=r.volume,
                change_rate=float(r.change_rate) if r.change_rate else None,
            )
            for r in rows.scalars().all()
        ]

    async def get_market_news(self, params: MarketNewsParams) -> list[NewsResponse]:
        """Get market-wide news (articles not tied to a specific stock)."""
        result = await self.db.execute(
            select(NewsArticle)
            .where(NewsArticle.stock_id.is_(None))
            .order_by(NewsArticle.published_at.desc())
            .limit(params.size)
        )
        return [NewsResponse.model_validate(a) for a in result.scalars().all()]

    async def get_financials(self, symbol: str) -> list[dict]:
        """Get all financial statements for a symbol."""
        result = await self.db.execute(select(Stock.id).where(Stock.symbol == symbol))
        stock_id = result.scalar_one_or_none()
        if stock_id is None:
            raise NotFoundError(f"Stock '{symbol}' not found")

        rows = await self.db.execute(
            select(FinancialStatement)
            .where(FinancialStatement.stock_id == stock_id)
            .order_by(
                FinancialStatement.fiscal_year.desc(),
                FinancialStatement.fiscal_quarter.desc(),
            )
        )
        return [FinancialSummary.model_validate(r).model_dump() for r in rows.scalars().all()]

    # --- Helpers ---

    async def _get_realtime(self, stock_id: UUID) -> StockPriceRealtime | None:
        result = await self.db.execute(
            select(StockPriceRealtime).where(StockPriceRealtime.stock_id == stock_id)
        )
        return result.scalar_one_or_none()

    async def _get_latest_financials(self, stock_id: UUID) -> FinancialSummary | None:
        result = await self.db.execute(
            select(FinancialStatement)
            .where(FinancialStatement.stock_id == stock_id)
            .order_by(
                FinancialStatement.fiscal_year.desc(),
                FinancialStatement.fiscal_quarter.desc(),
            )
            .limit(1)
        )
        stmt = result.scalar_one_or_none()
        return FinancialSummary.model_validate(stmt) if stmt else None

    async def _get_price_history(self, stock_id: UUID, days: int = 30) -> list[PricePoint]:
        since = date.today() - timedelta(days=days)
        result = await self.db.execute(
            select(StockPrice)
            .where(StockPrice.stock_id == stock_id, StockPrice.price_date >= since)
            .order_by(StockPrice.price_date.asc())
        )
        return [
            PricePoint(
                date=r.price_date,
                open=r.open_price,
                high=r.high_price,
                low=r.low_price,
                close=r.close_price,
                volume=r.volume,
                change_rate=float(r.change_rate) if r.change_rate else None,
            )
            for r in result.scalars().all()
        ]

    async def _enrich_stock_response(self, stock: Stock) -> StockResponse:
        realtime = await self._get_realtime(stock.id)
        return StockResponse(
            id=stock.id,
            symbol=stock.symbol,
            name_ko=stock.name_ko,
            name_en=stock.name_en,
            market=stock.market,
            sector=stock.sector,
            current_price=realtime.current_price if realtime else None,
            change_rate=float(realtime.change_rate) if realtime else None,
            volume=realtime.volume if realtime else None,
        )
