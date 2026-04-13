import asyncio
import logging
import uuid
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.news_article import NewsArticle
from app.models.stock import Stock

logger = logging.getLogger(__name__)

_KST = ZoneInfo("Asia/Seoul")

_NAVER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)


class NaverNewsCollector:
    """
    Crawls Naver Finance news for stock-related articles.

    Schedule:
    - Every 1 hour during market hours (09:00-16:00 KST)
    - Every 4 hours off-hours
    """

    BASE_URL = "https://finance.naver.com"

    def __init__(
        self,
        db: AsyncSession,
        llm_router: Any = None,
        http: httpx.AsyncClient | None = None,
    ):
        self.db = db
        self.llm_router = llm_router
        self.http = http or httpx.AsyncClient(
            timeout=30.0,
            headers={
                "User-Agent": _NAVER_UA,
                "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
                "Referer": "https://finance.naver.com/",
            },
            follow_redirects=True,
        )

    async def collect_all_tracked_stocks(self) -> None:
        """
        Collect news for all active tracked stocks.

        Uses semaphore(3) to limit concurrent crawls; sleeps 1s between
        each stock to respect Naver's rate limits.
        """
        result = await self.db.execute(select(Stock).where(Stock.is_active.is_(True)))
        stocks = result.scalars().all()

        semaphore = asyncio.Semaphore(3)

        async def collect_one(stock: Stock) -> None:
            async with semaphore:
                try:
                    await self.collect_news_for_stock(stock.symbol)
                except Exception as e:
                    logger.error("Failed news collection for %s: %s", stock.symbol, e)
                await asyncio.sleep(1.0)

        await asyncio.gather(*[collect_one(s) for s in stocks])

    async def collect_news_for_stock(self, stock_symbol: str, pages: int = 3) -> list[dict]:
        """
        Crawl recent news articles for a stock from Naver Finance.

        Args:
            stock_symbol: KRX stock symbol (e.g., '005930')
            pages: Number of pages to crawl (default 3, ~45 articles)

        Returns:
            List of article dicts with title, source, source_url, published_at, content.
        """
        articles: list[dict] = []

        for page in range(1, pages + 1):
            resp = await self.http.get(
                f"{self.BASE_URL}/item/news.naver",
                params={"code": stock_symbol, "page": page},
            )
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            rows = soup.select("table.type5 tr")
            for row in rows:
                title_td = row.select_one("td.title")
                source_td = row.select_one("td.source")
                date_td = row.select_one("td.date")

                if not title_td or not date_td:
                    continue

                a_tag = title_td.select_one("a")
                if not a_tag:
                    continue

                title = a_tag.get_text(strip=True)
                href = a_tag.get("href", "")
                source_url = (
                    f"{self.BASE_URL}{href}" if href.startswith("/") else href
                )
                source = source_td.get_text(strip=True) if source_td else "Naver Finance"
                published_at = self._parse_date_text(date_td.get_text(strip=True))

                if not title or not source_url:
                    continue

                content = ""
                try:
                    content = await self._fetch_article_content(source_url)
                except Exception as e:
                    logger.debug(
                        "Failed to fetch article content for %s: %s", source_url, e
                    )

                articles.append(
                    {
                        "title": title,
                        "source": source,
                        "source_url": source_url,
                        "published_at": published_at,
                        "content": content,
                    }
                )

        inserted = await self._upsert_articles(stock_symbol, articles)
        logger.info(
            "Collected %d articles for %s (%d new)", len(articles), stock_symbol, inserted
        )
        return articles

    async def run_sentiment_analysis(self, unprocessed_limit: int = 50) -> None:
        """
        Run sentiment analysis on unprocessed articles using vLLM.

        Batch processes articles where is_processed=False.
        """
        if self.llm_router is None:
            logger.warning("llm_router not configured, skipping sentiment analysis")
            return

        result = await self.db.execute(
            select(NewsArticle)
            .where(NewsArticle.is_processed.is_(False))
            .limit(unprocessed_limit)
        )
        articles = result.scalars().all()

        for article in articles:
            try:
                prompt = (
                    f"Analyze sentiment: {article.title}\n"
                    f"{(article.content or '')[:1000]}\n"
                    'Return JSON: {"score": float, "label": "positive|negative|neutral"}'
                )
                response = await self.llm_router.complete(prompt, complexity="simple")
                import json

                parsed = json.loads(response)
                article.sentiment_score = parsed.get("score")
                article.sentiment_label = parsed.get("label")
                article.is_processed = True
            except Exception as e:
                logger.error(
                    "Sentiment analysis failed for article %s: %s", article.id, e
                )

        await self.db.flush()

    async def _fetch_article_content(self, source_url: str) -> str:
        """Fetch and extract full article text from article URL."""
        resp = await self.http.get(source_url)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        for selector in ("#articleBodyContents", "#articeBody", ".article_body", "article"):
            el = soup.select_one(selector)
            if el:
                return el.get_text(separator="\n", strip=True)

        # Fallback: all paragraph text
        paragraphs = soup.find_all("p")
        return "\n".join(
            p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)
        )

    async def _upsert_articles(self, stock_symbol: str, articles: list[dict]) -> int:
        """
        Deduplicate and upsert articles to news_articles table.

        Returns:
            Number of new articles inserted (skipped duplicates not counted).
        """
        if not articles:
            return 0

        result = await self.db.execute(
            select(Stock).where(Stock.symbol == stock_symbol)
        )
        stock = result.scalar_one_or_none()
        stock_id = stock.id if stock else None

        rows = [
            {
                "id": uuid.uuid4(),
                "stock_id": stock_id,
                "title": a["title"],
                "content": a.get("content") or None,
                "source": a["source"],
                "source_url": a["source_url"],
                "published_at": a["published_at"],
            }
            for a in articles
        ]

        stmt = (
            pg_insert(NewsArticle)
            .values(rows)
            .on_conflict_do_nothing(index_elements=["source_url"])
        )
        result = await self.db.execute(stmt)
        await self.db.flush()
        return result.rowcount

    def _parse_date_text(self, date_str: str) -> datetime:
        """Parse a Naver Finance date string into a KST-aware datetime."""
        date_str = date_str.strip()
        for fmt in ("%Y.%m.%d %H:%M", "%Y.%m.%d"):
            try:
                naive = datetime.strptime(date_str, fmt)
                return naive.replace(tzinfo=_KST)
            except ValueError:
                continue
        logger.debug("Cannot parse date: %r, using now()", date_str)
        return datetime.now(tz=_KST)

    async def _parse_date(self, row: Any) -> datetime:
        """Parse published date from a Naver News HTML row element."""
        date_td = row.select_one("td.date") if hasattr(row, "select_one") else None
        if date_td:
            return self._parse_date_text(date_td.get_text(strip=True))
        return datetime.now(tz=_KST)

    async def close(self) -> None:
        await self.http.aclose()
