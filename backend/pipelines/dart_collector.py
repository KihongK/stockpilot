import asyncio
import io
import logging
import uuid
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import func

from app.models.financial_statement import FinancialStatement
from app.models.stock import Stock

logger = logging.getLogger(__name__)

# Maps DART account names to FinancialStatement ORM field names
_ACCOUNT_MAP: dict[str, str] = {
    "매출액": "revenue",
    "수익(매출액)": "revenue",
    "영업이익": "operating_profit",
    "영업이익(손실)": "operating_profit",
    "당기순이익": "net_income",
    "당기순이익(손실)": "net_income",
    "자산총계": "total_assets",
    "부채총계": "total_liabilities",
    "자본총계": "total_equity",
    "영업활동 현금흐름": "operating_cash_flow",
    "투자활동 현금흐름": "investing_cash_flow",
    "재무활동 현금흐름": "financing_cash_flow",
}


class DartCollector:
    """Collects financial statements from DART OpenAPI."""

    BASE_URL = "https://opendart.fss.or.kr/api"

    def __init__(
        self,
        api_key: str,
        db: AsyncSession,
        http: httpx.AsyncClient | None = None,
    ):
        self.api_key = api_key
        self.db = db
        self.http = http or httpx.AsyncClient(timeout=30.0)

    async def fetch_corp_codes(self) -> dict[str, str]:
        """
        Download corp code zip from DART and return {stock_code: corp_code}.

        DART returns a zip file containing CORPCODE.xml with <list> elements
        for each listed company. Only entries with a non-empty stock_code are
        included (unlisted companies are excluded).
        """
        resp = await self.http.get(
            f"{self.BASE_URL}/corpCode.xml",
            params={"crtfc_key": self.api_key},
        )
        resp.raise_for_status()

        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            xml_name = next(n for n in zf.namelist() if n.endswith(".xml"))
            with zf.open(xml_name) as f:
                tree = ET.parse(f)

        root = tree.getroot()
        mapping: dict[str, str] = {}
        for item in root.findall("list"):
            stock_code = (item.findtext("stock_code") or "").strip()
            corp_code = (item.findtext("corp_code") or "").strip()
            if stock_code:
                mapping[stock_code] = corp_code
        return mapping

    async def populate_corp_codes(self) -> int:
        """
        Update stocks table with dart_corp_code values fetched from DART.

        Returns:
            Number of stocks whose dart_corp_code was updated.
        """
        mapping = await self.fetch_corp_codes()
        result = await self.db.execute(select(Stock).where(Stock.is_active.is_(True)))
        stocks = result.scalars().all()

        updated = 0
        for stock in stocks:
            corp_code = mapping.get(stock.symbol)
            if corp_code and stock.dart_corp_code != corp_code:
                stock.dart_corp_code = corp_code
                updated += 1

        await self.db.flush()
        return updated

    async def collect_all_stocks(self) -> None:
        """
        Quarterly batch: fetch financials for all tracked stocks.

        Rate limit: DART allows ~10,000 requests/day; throttle to 5 concurrent.
        Schedule: 4x/year (Jan, Apr, Jul, Oct — ~45 days after quarter end).
        """
        stocks = await self._get_tracked_stocks()
        semaphore = asyncio.Semaphore(5)

        async def fetch_one(stock: Any) -> None:
            async with semaphore:
                try:
                    await self._fetch_financial_statements(stock)
                except Exception as e:
                    logger.error("Failed to fetch DART data for %s: %s", stock.symbol, e)
                await asyncio.sleep(0.2)  # rate limit buffer

        await asyncio.gather(*[fetch_one(s) for s in stocks])

    async def _get_tracked_stocks(self) -> list[Any]:
        """Query all active stocks that have a dart_corp_code set."""
        result = await self.db.execute(
            select(Stock).where(
                Stock.is_active.is_(True),
                Stock.dart_corp_code.isnot(None),
            )
        )
        return list(result.scalars().all())

    async def _fetch_financial_statements(self, stock: Any) -> None:
        """
        Fetch annual financial report from DART for a single company.

        Uses fnlttSinglAcntAll.json endpoint (consolidated financials, CFS).
        reprt_code 11011 = 사업보고서 (annual report).
        """
        fiscal_year = datetime.now().year - 1
        params = {
            "crtfc_key": self.api_key,
            "corp_code": stock.dart_corp_code,
            "bsns_year": str(fiscal_year),
            "reprt_code": "11011",  # annual report
            "fs_div": "CFS",        # consolidated
        }
        resp = await self.http.get(
            f"{self.BASE_URL}/fnlttSinglAcntAll.json", params=params
        )
        resp.raise_for_status()
        data = resp.json()

        if data.get("status") != "000":
            logger.warning(
                "DART returned non-success status for %s: %s %s",
                stock.symbol,
                data.get("status"),
                data.get("message"),
            )
            return

        await self._upsert_financial_data(stock.id, data, fiscal_year)

    async def _upsert_financial_data(
        self, stock_id: Any, data: dict, fiscal_year: int
    ) -> None:
        """
        Parse DART response and upsert into financial_statements table.

        Uses ON CONFLICT (stock_id, fiscal_year, fiscal_quarter, report_type)
        DO UPDATE to handle re-runs without duplicates.
        """
        fields: dict[str, Any] = {}
        for item in data.get("list", []):
            acct = (item.get("account_nm") or "").strip()
            field = _ACCOUNT_MAP.get(acct)
            if field and field not in fields:
                raw = (item.get("thstrm_amount") or "").replace(",", "")
                if raw:
                    try:
                        fields[field] = int(raw)
                    except ValueError:
                        logger.debug("Cannot parse amount for %s: %r", acct, raw)

        items = data.get("list", [])
        receipt_no = items[0].get("rcept_no") if items else None

        stmt = (
            pg_insert(FinancialStatement)
            .values(
                id=uuid.uuid4(),
                stock_id=stock_id,
                fiscal_year=fiscal_year,
                fiscal_quarter=4,
                report_type="consolidated",
                dart_receipt_no=receipt_no,
                raw_data=data,
                **fields,
            )
            .on_conflict_do_update(
                constraint="uq_financial_statement",
                set_={
                    **fields,
                    "dart_receipt_no": receipt_no,
                    "raw_data": data,
                    "updated_at": func.now(),
                },
            )
        )
        await self.db.execute(stmt)
        await self.db.flush()

    async def close(self) -> None:
        await self.http.aclose()
