import asyncio
import logging
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class DartCollector:
    """Collects financial statements from DART OpenAPI."""

    BASE_URL = "https://opendart.fss.or.kr/api"

    def __init__(self, api_key: str, db: AsyncSession):
        self.api_key = api_key
        self.db = db
        self.http = httpx.AsyncClient(timeout=30.0)

    async def collect_all_stocks(self) -> None:
        """
        Quarterly batch: fetch financials for all tracked stocks.

        Rate limit: DART allows ~10,000 requests/day, throttle to 5 req/sec.
        Schedule: 4x/year (Jan, Apr, Jul, Oct - about 45 days after quarter end).
        """
        # TODO: Implement
        # 1. Query stocks table for all active stocks with dart_corp_code
        # 2. Create asyncio.Semaphore(5) for rate limiting
        # 3. For each stock, call _fetch_financial_statements with semaphore
        # 4. Log results to pipeline_runs table
        stocks = await self._get_tracked_stocks()
        semaphore = asyncio.Semaphore(5)

        async def fetch_one(stock: Any) -> None:
            async with semaphore:
                try:
                    await self._fetch_financial_statements(stock)
                except Exception as e:
                    logger.error("Failed to fetch DART data for %s: %s", stock.symbol, e)
                await asyncio.sleep(0.3)  # rate limit buffer

        await asyncio.gather(*[fetch_one(s) for s in stocks])

    async def _get_tracked_stocks(self) -> list[Any]:
        """Query all active stocks from DB."""
        # TODO: Implement - query stocks table where is_active=True
        raise NotImplementedError

    async def _fetch_financial_statements(self, stock: Any) -> None:
        """
        Fetch single company financial report from DART.

        Endpoints used:
        - /fnlttSinglAcntAll.json - Full financial statements
        - /fnlttMultiAcnt.json   - Multi-company comparison
        """
        # TODO: Implement
        # params = {
        #     "crtfc_key": self.api_key,
        #     "corp_code": stock.dart_corp_code,
        #     "bsns_year": str(current_year),
        #     "reprt_code": "11014",  # Q4 annual report
        #     "fs_div": "CFS",        # consolidated
        # }
        # resp = await self.http.get(f"{self.BASE_URL}/fnlttSinglAcntAll.json", params=params)
        # resp.raise_for_status()
        # data = resp.json()
        # await self._upsert_financial_data(stock.id, data)
        raise NotImplementedError

    async def _upsert_financial_data(self, stock_id: Any, data: dict) -> None:
        """Parse DART response and upsert into financial_statements table."""
        # TODO: Implement
        # Parse DART response fields, map to financial_statements columns
        # Use ON CONFLICT (stock_id, fiscal_year, fiscal_quarter, report_type) DO UPDATE
        raise NotImplementedError

    async def close(self) -> None:
        await self.http.aclose()
