import asyncio
import json
import logging
from typing import Any

import httpx
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class PriceCollector:
    """
    Collects stock prices.

    Two modes:
    - Realtime: KIS WebSocket during market hours (09:00-15:30 KST, weekdays)
    - Historical: pykrx batch at 16:00 KST daily (after market close)
    """

    KIS_WS_URL = "ws://ops.koreainvestment.com:21000"

    def __init__(self, db: AsyncSession, redis_url: str, kis_app_key: str = "", kis_app_secret: str = ""):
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
        # TODO: Implement
        # 1. Connect to KIS WebSocket (requires app_key + app_secret for auth)
        # 2. For each symbol, send subscribe message with _build_subscribe_msg()
        # 3. Parse incoming messages with _parse_price_message()
        # 4. Update stock_prices_realtime table (upsert)
        # 5. Publish to Redis: await self.redis_client.publish(f"price:{symbol}", json.dumps(data))
        # 6. Handle reconnection on disconnect with exponential backoff
        raise NotImplementedError("KIS WebSocket realtime stream not yet implemented")

    async def collect_daily_close(self) -> None:
        """
        Collect end-of-day prices for all tracked stocks via pykrx.

        Runs daily at 16:00 KST after market close.
        pykrx is synchronous, runs in thread pool executor.
        """
        # TODO: Implement
        # 1. Query all active stocks from DB
        # 2. Get today's date
        # 3. For each stock, call collect_historical(symbol, today, today)
        # 4. Log to pipeline_runs table
        raise NotImplementedError

    async def collect_historical(self, symbol: str, start_date: str, end_date: str) -> None:
        """
        Fetch historical OHLCV data using pykrx.

        Args:
            symbol: Stock symbol (e.g., '005930')
            start_date: Format 'YYYYMMDD'
            end_date: Format 'YYYYMMDD'
        """
        # TODO: Implement
        # pykrx is synchronous, run in thread pool:
        # loop = asyncio.get_event_loop()
        # from pykrx import stock
        # df = await loop.run_in_executor(
        #     None,
        #     lambda: stock.get_market_ohlcv_by_date(start_date, end_date, symbol)
        # )
        # await self._bulk_upsert_prices(symbol, df)
        raise NotImplementedError

    async def _bulk_upsert_prices(self, symbol: str, df: Any) -> None:
        """Bulk upsert OHLCV data into stock_prices table."""
        # TODO: Implement
        # Map pykrx DataFrame columns to stock_prices table columns
        # Use ON CONFLICT (stock_id, price_date) DO UPDATE
        raise NotImplementedError

    async def _update_realtime_price(self, price_data: dict) -> None:
        """Upsert single realtime price into stock_prices_realtime table."""
        # TODO: Implement
        raise NotImplementedError

    def _build_subscribe_msg(self, symbol: str) -> str:
        """Build KIS WebSocket subscription message for a symbol."""
        # TODO: Implement KIS WebSocket protocol message format
        raise NotImplementedError

    def _parse_price_message(self, message: str) -> dict | None:
        """Parse incoming KIS WebSocket price message."""
        # TODO: Implement KIS WebSocket message parsing
        raise NotImplementedError

    async def close(self) -> None:
        await self.redis_client.aclose()
