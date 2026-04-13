import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Any

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.brokerage_report import BrokerageReport
from app.models.stock import Stock

logger = logging.getLogger(__name__)

_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) "
    "Version/16.6 Safari/605.1.15"
)


class BrokerageReportCollector:
    """
    Collects brokerage reports from Naver Securities Research section.

    Schedule: Every 6 hours.
    Stores metadata in PostgreSQL; PDF/Qdrant embedding deferred to Phase 5.
    """

    BASE_URL = "https://finance.naver.com/research"

    def __init__(
        self,
        db: AsyncSession,
        embedding_service: Any = None,
        qdrant_client: Any = None,
    ):
        self.db = db
        self.embedding_service = embedding_service
        self.qdrant_client = qdrant_client
        self.http = httpx.AsyncClient(
            timeout=60.0,
            headers={"User-Agent": _USER_AGENT},
            follow_redirects=True,
        )

    async def collect_reports(self, report_type: str = "company", pages: int = 5) -> None:
        """
        Crawl brokerage reports listing page.

        Args:
            report_type: 'company' (종목분석), 'industry' (산업분석)
            pages: Number of listing pages to crawl
        """
        url = f"{self.BASE_URL}/{report_type}_list.naver"
        reports: list[dict] = []

        for page in range(1, pages + 1):
            try:
                resp = await self.http.get(url, params={"page": page})
                resp.raise_for_status()
                html = resp.text
            except httpx.HTTPError as exc:
                logger.error("HTTP error fetching %s page %d: %s", report_type, page, exc)
                continue

            soup = BeautifulSoup(html, "html.parser")
            table = soup.select_one("table.type_1")
            if not table:
                logger.warning("No table.type_1 found on %s page %d", report_type, page)
                continue

            for row in table.select("tr"):
                parsed = self._parse_report_row(row)
                if parsed:
                    reports.append(parsed)

        if reports:
            await self._upsert_reports(reports)

    def _parse_report_row(self, row: Any) -> dict | None:
        """
        Parse a single table row into a report dict.

        Expected cell order (company_list.naver):
          0: stock name, 1: report title+link, 2: brokerage firm,
          3: opinion, 4: target price, 5: analyst name, 6: date, 7: PDF link
        """
        cells = row.find_all("td")
        if len(cells) < 6:
            return None

        try:
            stock_name = cells[0].get_text(strip=True)

            title_tag = cells[1].find("a")
            if not title_tag:
                return None
            title = title_tag.get_text(strip=True)
            href = title_tag.get("href", "")
            if not href:
                return None
            source_url = (
                f"https://finance.naver.com{href}"
                if href.startswith("/")
                else href
            )

            brokerage_firm = cells[2].get_text(strip=True)
            if not brokerage_firm:
                return None

            opinion_text = cells[3].get_text(strip=True)
            opinion: str | None = opinion_text if opinion_text and opinion_text != "-" else None

            target_price_text = (
                cells[4].get_text(strip=True).replace(",", "").replace("원", "").strip()
            )
            target_price: int | None = None
            if target_price_text and target_price_text not in ("-", "N/A", ""):
                try:
                    target_price = int(target_price_text)
                except ValueError:
                    target_price = None

            analyst_name_text = cells[5].get_text(strip=True)
            analyst_name: str | None = (
                analyst_name_text if analyst_name_text and analyst_name_text != "-" else None
            )

            # Date is cell 6 when there are 7+ cells; else cell 5
            date_cell = cells[6] if len(cells) > 6 else cells[5]
            published_at = self._parse_date(date_cell.get_text(strip=True))
            if published_at is None:
                return None

            # PDF link is the last cell
            pdf_url: str | None = None
            pdf_tag = cells[-1].find("a")
            if pdf_tag:
                pdf_href = pdf_tag.get("href", "")
                if pdf_href and ("pdf" in pdf_href.lower() or pdf_href.endswith(".pdf")):
                    pdf_url = (
                        pdf_href
                        if pdf_href.startswith("http")
                        else f"https://finance.naver.com{pdf_href}"
                    )

            if not title or not source_url:
                return None

            return {
                "stock_name": stock_name,
                "title": title,
                "brokerage_firm": brokerage_firm,
                "analyst_name": analyst_name,
                "target_price": target_price,
                "opinion": opinion,
                "source_url": source_url,
                "pdf_url": pdf_url,
                "published_at": published_at,
            }
        except (IndexError, ValueError, AttributeError) as exc:
            logger.debug("Failed to parse report row: %s", exc)
            return None

    def _parse_date(self, date_text: str) -> datetime | None:
        """Parse published date from Naver Research HTML row (YYYY.MM.DD or YY.MM.DD)."""
        date_text = date_text.strip()
        m = re.match(r"(\d{2,4})[./](\d{2})[./](\d{2})", date_text)
        if not m:
            return None
        year_str, month, day = m.groups()
        year = int(year_str) if len(year_str) == 4 else 2000 + int(year_str)
        try:
            return datetime(year, int(month), int(day), tzinfo=timezone.utc)
        except ValueError:
            return None

    async def _resolve_stock_id(self, stock_name: str) -> uuid.UUID | None:
        """Resolve stock_id by exact match on name_ko in stocks table."""
        if not stock_name:
            return None
        result = await self.db.execute(
            select(Stock.id).where(Stock.name_ko == stock_name)
        )
        row = result.first()
        return row[0] if row else None

    async def _upsert_reports(self, reports: list[dict]) -> list[dict]:
        """
        Upsert report metadata to PostgreSQL.

        ON CONFLICT (source_url) DO NOTHING for idempotency.
        Returns list of newly inserted reports.
        """
        new_reports: list[dict] = []
        for report in reports:
            stock_name = report.pop("stock_name", None)
            stock_id = await self._resolve_stock_id(stock_name) if stock_name else None

            stmt = (
                insert(BrokerageReport)
                .values(
                    id=uuid.uuid4(),
                    stock_id=stock_id,
                    title=report["title"],
                    brokerage_firm=report["brokerage_firm"],
                    analyst_name=report.get("analyst_name"),
                    target_price=report.get("target_price"),
                    opinion=report.get("opinion"),
                    source_url=report["source_url"],
                    pdf_url=report.get("pdf_url"),
                    published_at=report["published_at"],
                )
                .on_conflict_do_nothing(index_elements=["source_url"])
                .returning(BrokerageReport.id)
            )
            result = await self.db.execute(stmt)
            inserted = result.first()
            if inserted:
                new_reports.append({**report, "id": str(inserted[0])})

        await self.db.flush()
        logger.info(
            "Upserted %d brokerage reports (%d new)", len(reports), len(new_reports)
        )
        return new_reports

    # --- Phase 5 deferred methods ---

    async def _process_and_embed(self, report: dict) -> None:
        """Download PDF, extract text, chunk, embed, store in Qdrant. (Phase 5)"""
        raise NotImplementedError("PDF embedding deferred to Phase 5")

    async def _download_pdf(self, pdf_url: str) -> bytes:
        """Download PDF content from URL with retry. (Phase 5)"""
        raise NotImplementedError("PDF download deferred to Phase 5")

    def _extract_text(self, pdf_content: bytes) -> str:
        """Extract text from PDF bytes using pdfplumber. (Phase 5)"""
        raise NotImplementedError("PDF text extraction deferred to Phase 5")

    def _chunk_text(self, text: str, chunk_size: int = 512, overlap: int = 50) -> list[str]:
        """Chunk text into overlapping segments. (Phase 5)"""
        raise NotImplementedError("Text chunking deferred to Phase 5")

    async def _store_in_qdrant(
        self,
        collection: str,
        chunks: list[str],
        embeddings: list[list[float]],
        metadata: dict,
    ) -> list[str]:
        """Store chunk embeddings in Qdrant. (Phase 5)"""
        raise NotImplementedError("Qdrant storage deferred to Phase 5")

    async def close(self) -> None:
        await self.http.aclose()
