#!/usr/bin/env python3
"""
Run the initial data collection for StockPilot.

Triggers:
1. DART collector for top 50 stocks (financial statements)
2. Price collector for 1 year of historical data
3. News collector for recent articles

Run this after seeding stocks and initializing Qdrant.

Usage:
    python scripts/run_initial_collection.py
"""

import asyncio
import logging
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("init_collection")

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://stockpilot:stockpilot@localhost:5432/stockpilot",
)
DART_API_KEY = os.environ.get("DART_API_KEY", "")
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")

# Top 50 symbols to collect initially
TOP_50_SYMBOLS = [
    "005930", "000660", "373220", "207940", "005380",
    "000270", "035420", "035720", "051910", "006400",
    "068270", "105560", "055550", "086790", "316140",
    "003550", "034220", "066570", "028260", "009150",
    "032830", "003490", "015760", "017670", "030200",
    "032640", "011200", "010950", "096770", "034730",
    "247540", "086520", "196170", "091990", "357780",
    "293490", "263750", "112040", "039030", "000100",
    "012330", "018880", "009540", "042660", "047050",
    "036460", "010130", "000810", "011070", "008770",
]


async def run_dart_collection(db) -> None:
    """Collect DART financial statements for top 50 stocks."""
    if not DART_API_KEY:
        logger.warning("DART_API_KEY not set, skipping DART collection")
        return

    from pipelines.dart_collector import DartCollector

    logger.info("Starting DART financial statement collection for top 50 stocks...")
    collector = DartCollector(api_key=DART_API_KEY, db=db)

    try:
        # TODO: DartCollector.collect_all_stocks() is not yet implemented
        # For now, log a placeholder
        logger.info("DART collector not yet implemented - skipping")
        # await collector.collect_all_stocks()
    except NotImplementedError:
        logger.info("DART collector not yet implemented - skipping")
    except Exception as e:
        logger.error("DART collection failed: %s", e)
    finally:
        await collector.close()


async def run_price_collection(db) -> None:
    """Collect 1 year of historical price data for top 50 stocks."""
    from pipelines.price_collector import PriceCollector

    logger.info("Starting historical price collection (1 year) for top 50 stocks...")

    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

    collector = PriceCollector(db=db, redis_url=REDIS_URL)

    success = 0
    failed = 0

    for symbol in TOP_50_SYMBOLS:
        try:
            logger.info("Collecting prices for %s (%s to %s)", symbol, start_date, end_date)
            # TODO: PriceCollector.collect_historical() is not yet implemented
            # await collector.collect_historical(symbol, start_date, end_date)
            logger.info("Price collector not yet implemented - skipping %s", symbol)
            await asyncio.sleep(1.1)  # pykrx rate limit: ~1 req/sec
        except NotImplementedError:
            logger.info("Price collector not yet implemented - skipping")
            break
        except Exception as e:
            logger.error("Failed to collect prices for %s: %s", symbol, e)
            failed += 1

    logger.info("Price collection complete: %d succeeded, %d failed", success, failed)
    await collector.close()


async def run_news_collection(db) -> None:
    """Collect recent news articles for top 50 stocks."""
    from pipelines.news_collector import NaverNewsCollector

    logger.info("Starting news collection for top 50 stocks...")

    collector = NaverNewsCollector(db=db)

    for symbol in TOP_50_SYMBOLS[:20]:  # Start with top 20 for initial run
        try:
            logger.info("Collecting news for %s", symbol)
            # TODO: NaverNewsCollector.collect_news_for_stock() is not yet implemented
            # await collector.collect_news_for_stock(symbol, pages=3)
            logger.info("News collector not yet implemented - skipping %s", symbol)
            await asyncio.sleep(3)  # polite crawling delay
        except NotImplementedError:
            logger.info("News collector not yet implemented - skipping")
            break
        except Exception as e:
            logger.error("Failed to collect news for %s: %s", symbol, e)

    await collector.close()


async def main() -> None:
    """Run all initial data collection tasks sequentially."""
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker

    logger.info("=== StockPilot Initial Data Collection ===")
    logger.info("Connecting to database: %s", DATABASE_URL.split("@")[-1])

    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        # Step 1: DART financial statements
        logger.info("\n[1/3] DART Financial Statements")
        await run_dart_collection(db)

        # Step 2: Historical stock prices
        logger.info("\n[2/3] Historical Stock Prices")
        await run_price_collection(db)

        # Step 3: News articles
        logger.info("\n[3/3] News Articles")
        await run_news_collection(db)

    await engine.dispose()
    logger.info("\n=== Initial collection complete ===")
    logger.info(
        "Note: Collector implementations are pending. "
        "Run again after implementing DartCollector, PriceCollector, and NaverNewsCollector."
    )


if __name__ == "__main__":
    asyncio.run(main())
