"""
Tests for NaverNewsCollector.

All HTTP calls are mocked via pytest-httpx (0.36+).
DB interactions use the real test DB (PostgreSQL).
"""
import pytest_asyncio
from pytest_httpx import HTTPXMock
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.news_article import NewsArticle
from app.models.stock import Stock
from pipelines.news_collector import NaverNewsCollector


# ---------------------------------------------------------------------------
# HTML fixtures
# ---------------------------------------------------------------------------

_LIST_HTML_1_ARTICLE = """\
<!DOCTYPE html>
<html>
<body>
<table class="type5">
<tbody>
<tr>
  <td class="title">
    <a href="/item/news_read.naver?code=005930&amp;office_id=001&amp;article_id=0000001">
      삼성전자 2분기 실적 호조
    </a>
  </td>
  <td class="source">연합뉴스</td>
  <td class="date">2024.07.10 09:30</td>
</tr>
</tbody>
</table>
</body>
</html>
"""

_LIST_HTML_2_ARTICLES = """\
<!DOCTYPE html>
<html>
<body>
<table class="type5">
<tbody>
<tr>
  <td class="title">
    <a href="/item/news_read.naver?code=005930&amp;office_id=001&amp;article_id=0000001">
      삼성전자 실적 발표
    </a>
  </td>
  <td class="source">연합뉴스</td>
  <td class="date">2024.07.10 09:30</td>
</tr>
<tr>
  <td class="title">
    <a href="/item/news_read.naver?code=005930&amp;office_id=002&amp;article_id=0000002">
      반도체 업황 개선 전망
    </a>
  </td>
  <td class="source">한국경제</td>
  <td class="date">2024.07.09 15:00</td>
</tr>
</tbody>
</table>
</body>
</html>
"""

_ARTICLE_HTML = """\
<!DOCTYPE html>
<html>
<body>
<div id="articleBodyContents">
삼성전자가 2분기 연결 기준 매출 74조원을 기록했다고 밝혔습니다.
</div>
</body>
</html>
"""

_EMPTY_LIST_HTML = """\
<!DOCTYPE html>
<html>
<body>
<table class="type5">
<tbody>
</tbody>
</table>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Fixture
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def collector(httpx_mock: HTTPXMock, db: AsyncSession) -> NaverNewsCollector:
    """NaverNewsCollector using the test DB; httpx dependency ensures mock is active."""
    c = NaverNewsCollector(db=db)
    yield c
    await c.close()


# ---------------------------------------------------------------------------
# collect_news_for_stock
# ---------------------------------------------------------------------------


async def test_collect_news_for_stock_parses_articles(
    httpx_mock: HTTPXMock,
    db: AsyncSession,
    test_stock: Stock,
    collector: NaverNewsCollector,
) -> None:
    """collect_news_for_stock should parse articles from the list page and upsert them."""
    # List page
    httpx_mock.add_response(text=_LIST_HTML_1_ARTICLE)
    # Article content page
    httpx_mock.add_response(text=_ARTICLE_HTML)

    articles = await collector.collect_news_for_stock("005930", pages=1)

    assert len(articles) == 1
    assert articles[0]["title"] == "삼성전자 2분기 실적 호조"
    assert articles[0]["source"] == "연합뉴스"
    assert articles[0]["published_at"].year == 2024
    assert articles[0]["published_at"].month == 7
    assert "매출" in articles[0]["content"]


async def test_collect_news_for_stock_upserts_to_db(
    httpx_mock: HTTPXMock,
    db: AsyncSession,
    test_stock: Stock,
    collector: NaverNewsCollector,
) -> None:
    """Articles must be persisted to news_articles with correct stock_id."""
    httpx_mock.add_response(text=_LIST_HTML_1_ARTICLE)
    httpx_mock.add_response(text=_ARTICLE_HTML)

    await collector.collect_news_for_stock("005930", pages=1)

    rows = (
        await db.execute(
            select(NewsArticle).where(NewsArticle.stock_id == test_stock.id)
        )
    ).scalars().all()

    assert len(rows) == 1
    assert rows[0].title == "삼성전자 2분기 실적 호조"
    assert rows[0].source == "연합뉴스"
    assert rows[0].is_processed is False


async def test_collect_news_empty_page_returns_empty_list(
    httpx_mock: HTTPXMock,
    db: AsyncSession,
    test_stock: Stock,
    collector: NaverNewsCollector,
) -> None:
    """An empty news table page should yield an empty article list and no DB rows."""
    httpx_mock.add_response(text=_EMPTY_LIST_HTML)

    articles = await collector.collect_news_for_stock("005930", pages=1)

    assert articles == []
    rows = (await db.execute(select(NewsArticle))).scalars().all()
    assert rows == []


# ---------------------------------------------------------------------------
# _upsert_articles — deduplication
# ---------------------------------------------------------------------------


async def test_upsert_articles_deduplicates_by_source_url(
    httpx_mock: HTTPXMock,
    db: AsyncSession,
    test_stock: Stock,
    collector: NaverNewsCollector,
) -> None:
    """Calling collect_news_for_stock twice with the same articles must not duplicate rows."""
    # First call
    httpx_mock.add_response(text=_LIST_HTML_1_ARTICLE)
    httpx_mock.add_response(text=_ARTICLE_HTML)
    await collector.collect_news_for_stock("005930", pages=1)

    # Second call — same data
    httpx_mock.add_response(text=_LIST_HTML_1_ARTICLE)
    httpx_mock.add_response(text=_ARTICLE_HTML)
    await collector.collect_news_for_stock("005930", pages=1)

    rows = (
        await db.execute(
            select(NewsArticle).where(NewsArticle.stock_id == test_stock.id)
        )
    ).scalars().all()
    assert len(rows) == 1  # only one row despite two calls


async def test_upsert_articles_multiple_articles(
    httpx_mock: HTTPXMock,
    db: AsyncSession,
    test_stock: Stock,
    collector: NaverNewsCollector,
) -> None:
    """All unique articles from a page should be inserted."""
    httpx_mock.add_response(text=_LIST_HTML_2_ARTICLES)
    # Two content page fetches
    httpx_mock.add_response(text=_ARTICLE_HTML)
    httpx_mock.add_response(text=_ARTICLE_HTML)

    articles = await collector.collect_news_for_stock("005930", pages=1)

    assert len(articles) == 2
    rows = (
        await db.execute(
            select(NewsArticle).where(NewsArticle.stock_id == test_stock.id)
        )
    ).scalars().all()
    assert len(rows) == 2


# ---------------------------------------------------------------------------
# _parse_date_text
# ---------------------------------------------------------------------------


async def test_parse_date_text_with_time(
    collector: NaverNewsCollector,
) -> None:
    """Date strings with HH:MM should be parsed correctly."""
    dt = collector._parse_date_text("2024.07.10 09:30")
    assert dt.year == 2024
    assert dt.month == 7
    assert dt.day == 10
    assert dt.hour == 9
    assert dt.minute == 30
    assert dt.tzinfo is not None  # KST-aware


async def test_parse_date_text_date_only(
    collector: NaverNewsCollector,
) -> None:
    """Date-only strings (no time) should default to midnight."""
    dt = collector._parse_date_text("2024.07.10")
    assert dt.year == 2024
    assert dt.month == 7
    assert dt.day == 10
    assert dt.hour == 0
    assert dt.tzinfo is not None


async def test_parse_date_text_invalid_falls_back_to_now(
    collector: NaverNewsCollector,
) -> None:
    """Unparseable date strings must not raise; they return a now() datetime."""
    from datetime import datetime, timezone

    before = datetime.now(tz=timezone.utc)
    dt = collector._parse_date_text("not-a-date")
    after = datetime.now(tz=timezone.utc)

    assert before <= dt.astimezone(timezone.utc) <= after
