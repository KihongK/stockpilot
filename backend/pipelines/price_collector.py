import asyncio
import logging
import math
from datetime import date, datetime, timezone
from typing import Any

import redis.asyncio as redis
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.pipeline_run import PipelineRun
from app.models.stock import Stock
from app.models.stock_price import StockPrice, StockPriceRealtime

logger = logging.getLogger(__name__)

# pykrx DataFrame column name mapping (Korean → DB field)
_OHLCV_COLUMNS = {
    "시가": "open_price",
    "고가": "high_price",
    "저가": "low_price",
    "종가": "close_price",
    "거래량": "volume",
    "등락률": "change_rate",
    "시가총액": "market_cap",
}

# Columns that stay as integer (not float/Decimal)
_INT_COLUMNS = {"open_price", "high_price", "low_price", "close_price", "volume", "market_cap"}


class PriceCollector:
    """
    Collects stock prices.

    Two modes:
    - Realtime: KIS WebSocket during market hours (09:00-15:30 KST, weekdays)
    - Historical: pykrx batch at 16:00 KST daily (after market close)
    """

    KIS_WS_URL = "ws://ops.koreainvestment.com:21000"

    def __init__(
        self,
        db: AsyncSession,
        redis_url: str,
        kis_app_key: str = "",
        kis_app_secret: str = "",
    ):
        self.db = db
        self.redis_client = redis.from_url(redis_url)
        self.kis_app_key = kis_app_key
        self.kis_app_secret = kis_app_secret

    async def start_realtime_stream(self, symbols: list[str]) -> None:
        """
        Connect to KIS WebSocket for realtime price updates.

        Publishes price updates to Redis pub/sub channel price:{symbol}
        for fanout to connected WebSocket clients.
        """
        raise NotImplementedError("KIS WebSocket realtime stream not yet implemented")

    async def collect_daily_close(self) -> None:
        """
        Collect end-of-day prices for all tracked stocks via pykrx.

        Runs daily at 16:00 KST after market close.
        pykrx is synchronous, runs in thread pool executor.
        """
        today = date.today().strftime("%Y%m%d")
        stocks = await self._get_tracked_stocks()

        run = PipelineRun(
            pipeline_name="price_collector_daily",
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        self.db.add(run)
        await self.db.flush()

        processed = 0
        failed = 0
        for stock in stocks:
            try:
                await self.collect_historical(stock.symbol, today, today)
                processed += 1
            except Exception as exc:
                logger.error("Failed to collect price for %s: %s", stock.symbol, exc)
                failed += 1

        run.status = "completed"
        run.records_processed = processed
        run.records_failed = failed
        run.completed_at = datetime.now(timezone.utc)
        await self.db.flush()

    async def collect_historical(self, symbol: str, start_date: str, end_date: str) -> None:
        """
        Fetch historical OHLCV data using pykrx.

        Args:
            symbol: Stock symbol (e.g., '005930')
            start_date: Format 'YYYYMMDD'
            end_date: Format 'YYYYMMDD'
        """
        loop = asyncio.get_event_loop()
        try:
            from pykrx import stock as pykrx_stock  # noqa: PLC0415

            df = await loop.run_in_executor(
                None,
                lambda: pykrx_stock.get_market_ohlcv_by_date(start_date, end_date, symbol),
            )
        except IndexError:
            logger.warning(
                "pykrx IndexError for symbol=%s (%s–%s) — skipping",
                symbol,
                start_date,
                end_date,
            )
            return

        if df is None or df.empty:
            logger.debug("No price data for symbol=%s (%s–%s)", symbol, start_date, end_date)
            return

        await self._bulk_upsert_prices(symbol, df)

    async def _bulk_upsert_prices(self, symbol: str, df: Any) -> None:
        """Bulk upsert OHLCV data into stock_prices table."""
        result = await self.db.execute(select(Stock).where(Stock.symbol == symbol))
        stock = result.scalars().first()
        if stock is None:
            logger.warning("Stock not found in DB: %s", symbol)
            return

        rows = []
        for price_date, row in df.iterrows():
            record: dict[str, Any] = {
                "stock_id": stock.id,
                "price_date": price_date.date() if hasattr(price_date, "date") else price_date,
            }
            for kr_col, db_col in _OHLCV_COLUMNS.items():
                if kr_col not in row.index:
                    continue
                raw = row[kr_col]
                if raw is None or (isinstance(raw, float) and math.isnan(raw)):
                    record[db_col] = None
                elif db_col in _INT_COLUMNS:
                    record[db_col] = int(raw)
                else:
                    record[db_col] = float(raw)

            # open_price is required — skip row if missing
            if "open_price" not in record:
                continue
            rows.append(record)

        if not rows:
            return

        stmt = insert(StockPrice).values(rows)
        stmt = stmt.on_conflict_do_update(
            constraint="idx_stock_prices_unique",
            set_={
                "open_price": stmt.excluded.open_price,
                "high_price": stmt.excluded.high_price,
                "low_price": stmt.excluded.low_price,
                "close_price": stmt.excluded.close_price,
                "volume": stmt.excluded.volume,
                "change_rate": stmt.excluded.change_rate,
                "market_cap": stmt.excluded.market_cap,
            },
        )
        await self.db.execute(stmt)
        await self.db.flush()
        logger.info("Upserted %d price rows for %s", len(rows), symbol)

    async def _get_tracked_stocks(self) -> list[Any]:
        """Query all active stocks from DB."""
        result = await self.db.execute(select(Stock).where(Stock.is_active.is_(True)))
        return list(result.scalars().all())

    async def _update_realtime_price(self, price_data: dict) -> None:
        """Upsert single realtime price into stock_prices_realtime table."""
        stmt = insert(StockPriceRealtime).values(**price_data)
        stmt = stmt.on_conflict_do_update(
            index_elements=["stock_id"],
            set_={k: v for k, v in price_data.items() if k != "stock_id"},
        )
        await self.db.execute(stmt)
        await self.db.flush()

    def _build_subscribe_msg(self, symbol: str) -> str:
        """Build KIS WebSocket subscription message for a symbol."""
        raise NotImplementedError

    def _parse_price_message(self, message: str) -> dict | None:
        """Parse incoming KIS WebSocket price message."""
        raise NotImplementedError

    async def close(self) -> None:
        await self.redis_client.aclose()
