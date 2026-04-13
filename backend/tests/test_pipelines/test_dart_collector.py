"""
Tests for DartCollector.

All HTTP calls are mocked via pytest-httpx (0.36+).
DB interactions use the real test DB (PostgreSQL).
"""
import io
import zipfile

import pytest_asyncio
from pytest_httpx import HTTPXMock
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.financial_statement import FinancialStatement
from app.models.stock import Stock
from pipelines.dart_collector import DartCollector


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_corp_zip(entries: list[tuple[str, str]]) -> bytes:
    """Build a DART-format CORPCODE.xml zip in memory.

    Each entry is (stock_code, corp_code).  Unlisted companies can be
    simulated by passing an empty stock_code.
    """
    lines = ["<result>"]
    for stock_code, corp_code in entries:
        lines.append(
            f"  <list>"
            f"<corp_code>{corp_code}</corp_code>"
            f"<stock_code>{stock_code}</stock_code>"
            f"</list>"
        )
    lines.append("</result>")
    xml_bytes = "\n".join(lines).encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("CORPCODE.xml", xml_bytes)
    return buf.getvalue()


_DART_FIN_OK = {
    "status": "000",
    "message": "OK",
    "list": [
        {
            "account_nm": "매출액",
            "thstrm_amount": "259,000,000,000,000",
            "rcept_no": "20240101000001",
        },
        {
            "account_nm": "영업이익",
            "thstrm_amount": "15,000,000,000,000",
            "rcept_no": "20240101000001",
        },
        {
            "account_nm": "당기순이익",
            "thstrm_amount": "12,000,000,000,000",
            "rcept_no": "20240101000001",
        },
        {
            "account_nm": "자산총계",
            "thstrm_amount": "426,000,000,000,000",
            "rcept_no": "20240101000001",
        },
        {
            "account_nm": "영업활동 현금흐름",
            "thstrm_amount": "45,000,000,000,000",
            "rcept_no": "20240101000001",
        },
    ],
}


# ---------------------------------------------------------------------------
# Fixture
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def collector(httpx_mock: HTTPXMock, db: AsyncSession) -> DartCollector:
    """DartCollector using the test DB; httpx dependency ensures mock is active."""
    c = DartCollector(api_key="test-api-key", db=db)
    yield c
    await c.close()


# ---------------------------------------------------------------------------
# fetch_corp_codes
# ---------------------------------------------------------------------------


async def test_fetch_corp_codes_returns_mapping(
    httpx_mock: HTTPXMock,
    collector: DartCollector,
) -> None:
    """fetch_corp_codes should parse the zip XML and return {stock_code: corp_code}."""
    httpx_mock.add_response(content=_make_corp_zip([("005930", "00126380"), ("000660", "00164779")]))

    mapping = await collector.fetch_corp_codes()

    assert mapping["005930"] == "00126380"
    assert mapping["000660"] == "00164779"


async def test_fetch_corp_codes_excludes_unlisted_companies(
    httpx_mock: HTTPXMock,
    collector: DartCollector,
) -> None:
    """Entries without a stock_code (unlisted companies) must be excluded."""
    httpx_mock.add_response(
        content=_make_corp_zip([("", "99999999"), ("005930", "00126380")])
    )

    mapping = await collector.fetch_corp_codes()

    assert "005930" in mapping
    assert len(mapping) == 1


# ---------------------------------------------------------------------------
# populate_corp_codes
# ---------------------------------------------------------------------------


async def test_populate_corp_codes_updates_stock(
    httpx_mock: HTTPXMock,
    db: AsyncSession,
    test_stock: Stock,
    collector: DartCollector,
) -> None:
    """populate_corp_codes should write dart_corp_code onto matching stocks."""
    test_stock.dart_corp_code = None
    await db.flush()

    httpx_mock.add_response(content=_make_corp_zip([("005930", "00126380")]))

    updated = await collector.populate_corp_codes()

    assert updated == 1
    await db.refresh(test_stock)
    assert test_stock.dart_corp_code == "00126380"


async def test_populate_corp_codes_skips_unknown_symbol(
    httpx_mock: HTTPXMock,
    db: AsyncSession,
    test_stock: Stock,
    collector: DartCollector,
) -> None:
    """Stocks whose symbol is absent from the DART mapping are untouched."""
    httpx_mock.add_response(content=_make_corp_zip([("999999", "99999999")]))

    original_code = test_stock.dart_corp_code
    updated = await collector.populate_corp_codes()

    assert updated == 0
    await db.refresh(test_stock)
    assert test_stock.dart_corp_code == original_code


# ---------------------------------------------------------------------------
# _fetch_financial_statements + _upsert_financial_data
# ---------------------------------------------------------------------------


async def test_fetch_financial_statements_upserts_row(
    httpx_mock: HTTPXMock,
    db: AsyncSession,
    test_stock: Stock,
    collector: DartCollector,
) -> None:
    """A successful DART response should insert a FinancialStatement row with correct values."""
    httpx_mock.add_response(json=_DART_FIN_OK)

    await collector._fetch_financial_statements(test_stock)

    rows = (
        await db.execute(
            select(FinancialStatement).where(FinancialStatement.stock_id == test_stock.id)
        )
    ).scalars().all()

    assert len(rows) == 1
    row = rows[0]
    assert row.revenue == 259_000_000_000_000
    assert row.operating_profit == 15_000_000_000_000
    assert row.net_income == 12_000_000_000_000
    assert row.total_assets == 426_000_000_000_000
    assert row.operating_cash_flow == 45_000_000_000_000
    assert row.fiscal_quarter == 4
    assert row.report_type == "consolidated"
    assert row.dart_receipt_no == "20240101000001"


async def test_fetch_financial_statements_nonzero_status_skips_upsert(
    httpx_mock: HTTPXMock,
    db: AsyncSession,
    test_stock: Stock,
    collector: DartCollector,
) -> None:
    """DART status != '000' (e.g. no data available) must not insert any rows."""
    httpx_mock.add_response(json={"status": "013", "message": "조회된 데이터가 없습니다."})

    await collector._fetch_financial_statements(test_stock)

    rows = (
        await db.execute(
            select(FinancialStatement).where(FinancialStatement.stock_id == test_stock.id)
        )
    ).scalars().all()
    assert rows == []


async def test_upsert_financial_data_is_idempotent(
    httpx_mock: HTTPXMock,
    db: AsyncSession,
    test_stock: Stock,
    collector: DartCollector,
) -> None:
    """Running _fetch_financial_statements twice must not create duplicate rows."""
    httpx_mock.add_response(json=_DART_FIN_OK)
    await collector._fetch_financial_statements(test_stock)

    httpx_mock.add_response(json=_DART_FIN_OK)
    await collector._fetch_financial_statements(test_stock)

    rows = (
        await db.execute(
            select(FinancialStatement).where(FinancialStatement.stock_id == test_stock.id)
        )
    ).scalars().all()
    assert len(rows) == 1  # still exactly one row after two upserts
