import asyncio
import logging
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class NaverNewsCollector:
    """
    Crawls Naver Finance news for stock-related articles.

    Schedule:
    - Every 1 hour during market hours (09:00-16:00 KST)
    - Every 4 hours off-hours
    """

    BASE_URL = "https://finance.naver.com"

    def __init__(self, db: AsyncSession, llm_router: Any = None):
        self.db = db
        self.llm_router = llm_router
        self.http = httpx.AsyncClient(
            timeout=30.0,
            headers={"User-Agent": "Mozilla/5.0 (compatible; StockPilot/1.0)"},
        )

    async def collect_all_tracked_stocks(self) -> None:
        """
        Collect news for all active tracked stocks.

        Respects crawling rate limits (1 req/sec per stock).
        """
        # TODO: Implement
        # 1. Query all active stocks from DB
        # 2. For each stock, call collect_news_for_stock() with asyncio.Semaphore(3)
        # 3. Log results to pipeline_runs table
        raise NotImplementedError

    async def collect_news_for_stock(self, stock_symbol: str, pages: int = 3) -> list[dict]:
        """
        Crawl recent news articles for a stock from Naver Finance.

        Args:
            stock_symbol: Stock symbol (e.g., '005930')
            pages: Number of pages to crawl (default 3, ~45 articles)

        Returns:
            List of article dicts with title, source_url, published_at, content
        """
        # TODO: Implement
        # url = f"{self.BASE_URL}/item/news.naver?code={stock_symbol}"
        # For each page: GET url?page=N, parse with BeautifulSoup
        # Select "table.type5 tr" rows, extract title + href + date
        # Fetch full content with _fetch_article_content()
        # Deduplicate by source_url and upsert to news_articles table
        raise NotImplementedError

    async def run_sentiment_analysis(self, unprocessed_limit: int = 50) -> None:
        """
        Run sentiment analysis on unprocessed articles through the default OpenAI-first LLM lane.

        Batch processes articles where is_processed=False.
        """
        # TODO: Implement
        # 1. Query news_articles where is_processed=False (limit=unprocessed_limit)
        # 2. For each article, call self.llm_router with SIMPLE complexity.
        #    V1 default: OpenAI lightweight sentiment/classification pass.
        #    Optional post-V1: swap OPENAI_BASE_URL to an OpenAI-compatible endpoint.
        #    Prompt: "Analyze sentiment: {title}\n{content[:1000]}\nReturn JSON: {score, label}"
        # 3. Update article: sentiment_score, sentiment_label, is_processed=True
        raise NotImplementedError

    async def _fetch_article_content(self, source_url: str) -> str:
        """Fetch and extract full article text from article URL."""
        # TODO: Implement
        # GET source_url, parse article body with BeautifulSoup
        # Return cleaned text content
        raise NotImplementedError

    async def _upsert_articles(self, stock_symbol: str, articles: list[dict]) -> int:
        """
        Deduplicate and upsert articles to news_articles table.

        Returns:
            Number of new articles inserted
        """
        # TODO: Implement
        # Use ON CONFLICT (source_url) DO NOTHING for deduplication
        raise NotImplementedError

    async def _parse_date(self, row: Any) -> Any:
        """Parse published date from Naver News HTML row."""
        # TODO: Implement Naver date format parsing
        raise NotImplementedError

    async def close(self) -> None:
        await self.http.aclose()
