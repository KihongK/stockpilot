"""
Shared fixtures for pipeline collector tests.

NOTE: The parent conftest.py (tests/conftest.py) already provides:
  - engine  (session-scoped)
  - db      (function-scoped AsyncSession with rollback)
  - test_user, test_workspace
"""
import uuid

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

# Ensure these models are registered in Base.metadata before engine.create_all
from app.models.financial_statement import FinancialStatement  # noqa: F401
from app.models.news_article import NewsArticle  # noqa: F401
from app.models.stock import Stock


@pytest_asyncio.fixture
async def test_stock(db: AsyncSession) -> Stock:
    """Create a minimal active stock with dart_corp_code for pipeline tests."""
    stock = Stock(
        id=uuid.uuid4(),
        symbol="005930",
        name_ko="삼성전자",
        name_en="Samsung Electronics",
        market="KOSPI",
        dart_corp_code="00126380",
        is_active=True,
    )
    db.add(stock)
    await db.flush()
    return stock
