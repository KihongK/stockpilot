#!/usr/bin/env python3
"""
Seed KOSPI/KOSDAQ top 200 stocks into the stocks table.

Usage:
    python scripts/seed_stocks.py

Requires:
    - DATABASE_URL environment variable (or .env file)
    - pykrx installed
"""

import asyncio
import os
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://stockpilot:stockpilot@localhost:5432/stockpilot",
)

# Raw psycopg URL (asyncpg format, strip the +asyncpg prefix)
PG_DSN = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")

# Well-known Korean stocks to ensure inclusion
PRIORITY_STOCKS = [
    # symbol, name_ko, name_en, market, sector
    ("005930", "삼성전자", "Samsung Electronics", "KOSPI", "반도체"),
    ("000660", "SK하이닉스", "SK Hynix", "KOSPI", "반도체"),
    ("373220", "LG에너지솔루션", "LG Energy Solution", "KOSPI", "2차전지"),
    ("207940", "삼성바이오로직스", "Samsung Biologics", "KOSPI", "바이오"),
    ("005380", "현대차", "Hyundai Motor", "KOSPI", "자동차"),
    ("000270", "기아", "Kia", "KOSPI", "자동차"),
    ("035420", "NAVER", "NAVER", "KOSPI", "IT서비스"),
    ("035720", "카카오", "Kakao", "KOSPI", "IT서비스"),
    ("051910", "LG화학", "LG Chem", "KOSPI", "화학"),
    ("006400", "삼성SDI", "Samsung SDI", "KOSPI", "2차전지"),
    ("068270", "셀트리온", "Celltrion", "KOSPI", "바이오"),
    ("105560", "KB금융", "KB Financial Group", "KOSPI", "금융"),
    ("055550", "신한지주", "Shinhan Financial Group", "KOSPI", "금융"),
    ("086790", "하나금융지주", "Hana Financial Group", "KOSPI", "금융"),
    ("316140", "우리금융지주", "Woori Financial Group", "KOSPI", "금융"),
    ("003550", "LG", "LG Corp", "KOSPI", "지주회사"),
    ("034220", "LG디스플레이", "LG Display", "KOSPI", "디스플레이"),
    ("066570", "LG전자", "LG Electronics", "KOSPI", "전자"),
    ("028260", "삼성물산", "Samsung C&T", "KOSPI", "건설/유통"),
    ("009150", "삼성전기", "Samsung Electro-Mechanics", "KOSPI", "전자부품"),
    ("032830", "삼성생명", "Samsung Life Insurance", "KOSPI", "보험"),
    ("003490", "대한항공", "Korean Air", "KOSPI", "항공"),
    ("015760", "한국전력", "KEPCO", "KOSPI", "유틸리티"),
    ("017670", "SK텔레콤", "SK Telecom", "KOSPI", "통신"),
    ("030200", "KT", "KT Corp", "KOSPI", "통신"),
    ("032640", "LG유플러스", "LG Uplus", "KOSPI", "통신"),
    ("011200", "HMM", "HMM", "KOSPI", "해운"),
    ("010950", "S-Oil", "S-Oil", "KOSPI", "정유"),
    ("096770", "SK이노베이션", "SK Innovation", "KOSPI", "정유/화학"),
    ("034730", "SK", "SK Holdings", "KOSPI", "지주회사"),
    # KOSDAQ
    ("247540", "에코프로비엠", "EcoPro BM", "KOSDAQ", "2차전지"),
    ("086520", "에코프로", "EcoPro", "KOSDAQ", "2차전지"),
    ("196170", "알테오젠", "Alteogen", "KOSDAQ", "바이오"),
    ("091990", "셀트리온헬스케어", "Celltrion Healthcare", "KOSDAQ", "바이오"),
    ("357780", "솔브레인", "Soulbrain", "KOSDAQ", "반도체소재"),
    ("293490", "카카오게임즈", "Kakao Games", "KOSDAQ", "게임"),
    ("263750", "펄어비스", "Pearl Abyss", "KOSDAQ", "게임"),
    ("112040", "위메이드", "Wemade", "KOSDAQ", "게임"),
    ("039030", "이오테크닉스", "EO Technics", "KOSDAQ", "반도체장비"),
    ("039760", "한국전자인증", "Korea Electronic Certificate", "KOSDAQ", "IT서비스"),
]


async def seed_stocks() -> None:
    """Seed stock data into the database."""
    conn = await asyncpg.connect(PG_DSN)

    try:
        print("Seeding priority stocks...")
        inserted = 0
        skipped = 0

        for symbol, name_ko, name_en, market, sector in PRIORITY_STOCKS:
            result = await conn.execute(
                """
                INSERT INTO stocks (symbol, name_ko, name_en, market, sector, is_active)
                VALUES ($1, $2, $3, $4, $5, TRUE)
                ON CONFLICT (symbol) DO NOTHING
                """,
                symbol, name_ko, name_en, market, sector,
            )
            if result == "INSERT 0 1":
                inserted += 1
            else:
                skipped += 1

        print(f"Priority stocks: {inserted} inserted, {skipped} already existed")

        # Try to seed additional stocks from pykrx
        try:
            await seed_from_pykrx(conn)
        except ImportError:
            print("pykrx not installed, skipping additional stock seeding")
        except Exception as e:
            print(f"pykrx seeding failed (non-critical): {e}")

        total = await conn.fetchval("SELECT COUNT(*) FROM stocks")
        print(f"Total stocks in database: {total}")

    finally:
        await conn.close()


async def seed_from_pykrx(conn: asyncpg.Connection) -> None:
    """Seed additional stocks from pykrx market data."""
    from pykrx import stock
    import asyncio
    from datetime import datetime

    today = datetime.now().strftime("%Y%m%d")
    print("Fetching KOSPI tickers from pykrx...")

    loop = asyncio.get_event_loop()

    # Get KOSPI tickers
    kospi_tickers = await loop.run_in_executor(
        None, lambda: stock.get_market_ticker_list(today, market="KOSPI")
    )
    # Get KOSDAQ tickers
    kosdaq_tickers = await loop.run_in_executor(
        None, lambda: stock.get_market_ticker_list(today, market="KOSDAQ")
    )

    all_tickers = [(t, "KOSPI") for t in kospi_tickers[:100]] + \
                  [(t, "KOSDAQ") for t in kosdaq_tickers[:100]]

    print(f"Found {len(all_tickers)} tickers from pykrx, seeding...")
    pykrx_inserted = 0

    for ticker, market in all_tickers:
        try:
            name = await loop.run_in_executor(
                None, lambda t=ticker, d=today: stock.get_market_ticker_name(t)
            )
            result = await conn.execute(
                """
                INSERT INTO stocks (symbol, name_ko, market, is_active)
                VALUES ($1, $2, $3, TRUE)
                ON CONFLICT (symbol) DO NOTHING
                """,
                ticker, name, market,
            )
            if result == "INSERT 0 1":
                pykrx_inserted += 1
        except Exception:
            pass

    print(f"pykrx: {pykrx_inserted} additional stocks inserted")


if __name__ == "__main__":
    asyncio.run(seed_stocks())
