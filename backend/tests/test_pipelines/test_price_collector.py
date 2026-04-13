"""
Tests for PriceCollector.

All pykrx calls are mocked via unittest.mock.patch.
DB interactions use the real test DB (PostgreSQL).
"""
from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import pandas as pd
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.stock import Stock
from app.models.stock_price import StockPrice
from pipelines.price_collector import PriceCollector


def _make_ohlcv_df(price_date: str = "2024-01-15") -> pd.DataFrame:
    """Return a minimal pykrx-style OHLCV DataFrame."""
    return pd.DataFrame(
        {
            "시가": [70000],
            "고가": [71000],
            "저가": [69500],
            "종가": [70500],
            "거래량": [1_000_000],
            "등락률": [0.71],
        },
        index=pd.to_datetime([price_date]),
    )


@pytest_asyncio.fixture
async def collector(db: AsyncSession) -> PriceCollector:
    return PriceCollector(db=db, redis_url="redis://localhost:6379/0")


# ---------------------------------------------------------------------------
# collect_historical
# ---------------------------------------------------------------------------


async def test_collect_historical_inserts_rows(
    db: AsyncSession, test_stock: Stock, collector: PriceCollector
) -> None:
    """Happy-path: pykrx returns data → rows inserted into stock_prices."""
    mock_df = _make_ohlcv_df("2024-01-15")

    with patch("pipelines.price_collector.asyncio.get_event_loop") as mock_loop:
        mock_loop.return_value.run_in_executor = AsyncMock(return_value=mock_df)
        with patch("pykrx.stock.get_market_ohlcv_by_date", return_value=mock_df):
            # run_in_executor calls the lambda, so we patch at loop level
            loop = MagicMock()
            mock_loop.return_value = loop
            loop.run_in_executor = AsyncMock(return_value=mock_df)

            await collector.collect_historical("005930", "20240115", "20240115")

    rows = (
        await db.execute(
            select(StockPrice).where(StockPrice.stock_id == test_stock.id)
        )
    ).scalars().all()
    assert len(rows) == 1
    assert rows[0].close_price == 70500
    assert rows[0].volume == 1_000_000
    assert rows[0].price_date == date(2024, 1, 15)


async def test_collect_historical_index_error_is_swallowed(
    db: AsyncSession, test_stock: Stock, collector: PriceCollector
) -> None:
    """pykrx IndexError (invalid symbol / no data) must not propagate."""
    with patch("pipelines.price_collector.asyncio.get_event_loop") as mock_loop:
        loop = MagicMock()
        mock_loop.return_value = loop
        loop.run_in_executor = AsyncMock(side_effect=IndexError("no data"))

        # Should not raise
        await collector.collect_historical("INVALID", "20240115", "20240115")

    # No rows inserted
    count = (await db.execute(select(StockPrice))).scalars().all()
    assert count == []


async def test_collect_historical_empty_df(
    db: AsyncSession, test_stock: Stock, collector: PriceCollector
) -> None:
    """Empty DataFrame from pykrx results in no rows inserted."""
    empty_df = pd.DataFrame(
        columns=["시가", "고가", "저가", "종가", "거래량"],
    )

    with patch("pipelines.price_collector.asyncio.get_event_loop") as mock_loop:
        loop = MagicMock()
        mock_loop.return_value = loop
        loop.run_in_executor = AsyncMock(return_value=empty_df)

        await collector.collect_historical("005930", "20240115", "20240115")

    rows = (await db.execute(select(StockPrice))).scalars().all()
    assert rows == []


# ---------------------------------------------------------------------------
# _bulk_upsert_prices — idempotency
# ---------------------------------------------------------------------------


async def test_bulk_upsert_prices_idempotent(
    db: AsyncSession, test_stock: Stock, collector: PriceCollector
) -> None:
    """Calling _bulk_upsert_prices twice for the same date must not duplicate rows."""
    df = _make_ohlcv_df("2024-02-01")
    await collector._bulk_upsert_prices("005930", df)

    # Second call with updated close price — should update, not duplicate
    df2 = pd.DataFrame(
        {
            "시가": [71000],
            "고가": [72000],
            "저가": [70000],
            "종가": [71500],  # updated
            "거래량": [500_000],
            "등락률": [1.42],
        },
        index=pd.to_datetime(["2024-02-01"]),
    )
    await collector._bulk_upsert_prices("005930", df2)

    rows = (
        await db.execute(
            select(StockPrice).where(StockPrice.stock_id == test_stock.id)
        )
    ).scalars().all()
    assert len(rows) == 1
    assert rows[0].close_price == 71500  # updated value


async def test_bulk_upsert_prices_unknown_symbol_skipped(
    db: AsyncSession, collector: PriceCollector
) -> None:
    """Symbol not in stocks table → no rows inserted, no exception."""
    df = _make_ohlcv_df("2024-03-01")
    await collector._bulk_upsert_prices("UNKNOWN", df)
    rows = (await db.execute(select(StockPrice))).scalars().all()
    assert rows == []


# ---------------------------------------------------------------------------
# collect_daily_close
# ---------------------------------------------------------------------------


async def test_collect_daily_close_logs_pipeline_run(
    db: AsyncSession, test_stock: Stock, collector: PriceCollector
) -> None:
    """collect_daily_close creates a completed PipelineRun entry."""
    from app.models.pipeline_run import PipelineRun

    mock_df = _make_ohlcv_df()

    with patch("pipelines.price_collector.asyncio.get_event_loop") as mock_loop:
        loop = MagicMock()
        mock_loop.return_value = loop
        loop.run_in_executor = AsyncMock(return_value=mock_df)

        await collector.collect_daily_close()

    runs = (
        await db.execute(
            select(PipelineRun).where(
                PipelineRun.pipeline_name == "price_collector_daily"
            )
        )
    ).scalars().all()
    assert len(runs) == 1
    assert runs[0].status == "completed"
    assert runs[0].records_processed == 1
    assert runs[0].records_failed == 0
