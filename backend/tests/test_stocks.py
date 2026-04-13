import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.stock import MarketNewsParams


@pytest.mark.asyncio
async def test_get_market_news_empty(db: AsyncSession):
    """Returns empty list when no market-wide news exists."""
    from app.services.stock_service import StockService

    result = await StockService(db).get_market_news(MarketNewsParams(size=10))
    assert isinstance(result, list)


@pytest.mark.asyncio
async def test_get_market_news_returns_stock_null_articles(db: AsyncSession):
    """Returns articles where stock_id IS NULL, ordered by published_at desc."""
    from app.models.news_article import NewsArticle
    from app.services.stock_service import StockService

    # Insert two market-wide news articles (stock_id=None)
    article1 = NewsArticle(
        id=uuid.uuid4(),
        title="Market News Older",
        source="Reuters",
        source_url=f"https://reuters.com/news/{uuid.uuid4().hex}",
        published_at=datetime(2026, 4, 10, tzinfo=timezone.utc),
        stock_id=None,
    )
    article2 = NewsArticle(
        id=uuid.uuid4(),
        title="Market News Newer",
        source="Bloomberg",
        source_url=f"https://bloomberg.com/news/{uuid.uuid4().hex}",
        published_at=datetime(2026, 4, 13, tzinfo=timezone.utc),
        stock_id=None,
    )
    db.add(article1)
    db.add(article2)
    await db.flush()

    result = await StockService(db).get_market_news(MarketNewsParams(size=10))

    titles = [r.title for r in result]
    assert "Market News Newer" in titles
    assert "Market News Older" in titles
    # Newest first
    assert result[0].title == "Market News Newer"
    assert result[0].source == "Bloomberg"
    assert result[0].source_url is not None


@pytest.mark.asyncio
async def test_get_market_news_size_limit(db: AsyncSession):
    """Respects size parameter."""
    from app.models.news_article import NewsArticle
    from app.services.stock_service import StockService

    for i in range(5):
        db.add(NewsArticle(
            id=uuid.uuid4(),
            title=f"Article {i}",
            source="Test",
            source_url=f"https://test.com/article/{uuid.uuid4().hex}",
            published_at=datetime(2026, 4, i + 1, tzinfo=timezone.utc),
            stock_id=None,
        ))
    await db.flush()

    result = await StockService(db).get_market_news(MarketNewsParams(size=3))
    assert len(result) <= 3
