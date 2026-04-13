"""
Tests for BrokerageReportCollector.

HTTP calls are mocked via pytest-httpx (httpx_mock fixture).
DB interactions use the real test DB (PostgreSQL).
"""
import textwrap
from datetime import datetime, timezone

import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.brokerage_report import BrokerageReport
from app.models.stock import Stock
from pipelines.brokerage_collector import BrokerageReportCollector


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def collector(db: AsyncSession) -> BrokerageReportCollector:
    c = BrokerageReportCollector(db=db)
    yield c
    await c.close()


_SAMPLE_HTML = textwrap.dedent("""\
    <html><body>
    <table class="type_1">
      <tbody>
        <tr>
          <th>종목명</th><th>리포트 제목</th><th>증권사</th>
          <th>투자의견</th><th>목표주가</th><th>애널리스트</th>
          <th>날짜</th><th>PDF</th>
        </tr>
        <tr>
          <td><a href="/item/main.naver?code=005930">삼성전자</a></td>
          <td><a href="/research/company_read.naver?nid=12345">2024 실적 전망</a></td>
          <td>미래에셋증권</td>
          <td>매수</td>
          <td>95,000</td>
          <td>홍길동</td>
          <td>2024.01.15</td>
          <td><a href="http://example.com/report.pdf">PDF</a></td>
        </tr>
        <tr>
          <td></td><td></td><td></td><td></td><td></td>
        </tr>
      </tbody>
    </table>
    </body></html>
""")


# ---------------------------------------------------------------------------
# collect_reports
# ---------------------------------------------------------------------------


async def test_collect_reports_inserts_one_row(
    db: AsyncSession,
    test_stock: Stock,
    collector: BrokerageReportCollector,
    httpx_mock,
) -> None:
    """Single valid HTML row → 1 BrokerageReport inserted with correct fields."""
    httpx_mock.add_response(
        url="https://finance.naver.com/research/company_list.naver?page=1",
        text=_SAMPLE_HTML,
    )

    await collector.collect_reports(report_type="company", pages=1)

    reports = (await db.execute(select(BrokerageReport))).scalars().all()
    assert len(reports) == 1
    r = reports[0]
    assert r.title == "2024 실적 전망"
    assert r.brokerage_firm == "미래에셋증권"
    assert r.analyst_name == "홍길동"
    assert r.target_price == 95000
    assert r.opinion == "매수"
    assert r.source_url == "https://finance.naver.com/research/company_read.naver?nid=12345"
    assert r.pdf_url == "http://example.com/report.pdf"
    assert r.published_at == datetime(2024, 1, 15, tzinfo=timezone.utc)
    # Stock resolved by exact name_ko match
    assert r.stock_id == test_stock.id


async def test_collect_reports_no_table_in_html(
    db: AsyncSession,
    collector: BrokerageReportCollector,
    httpx_mock,
) -> None:
    """Page with no table.type_1 → no rows inserted, no exception."""
    httpx_mock.add_response(
        url="https://finance.naver.com/research/company_list.naver?page=1",
        text="<html><body><p>no table here</p></body></html>",
    )
    await collector.collect_reports(pages=1)
    rows = (await db.execute(select(BrokerageReport))).scalars().all()
    assert rows == []


async def test_collect_reports_http_error_skips_page(
    db: AsyncSession,
    collector: BrokerageReportCollector,
    httpx_mock,
) -> None:
    """HTTP 500 on a page → page skipped, no exception."""
    httpx_mock.add_response(
        url="https://finance.naver.com/research/company_list.naver?page=1",
        status_code=500,
    )
    await collector.collect_reports(pages=1)
    rows = (await db.execute(select(BrokerageReport))).scalars().all()
    assert rows == []


# ---------------------------------------------------------------------------
# _resolve_stock_id
# ---------------------------------------------------------------------------


async def test_resolve_stock_id_exact_match(
    db: AsyncSession, test_stock: Stock, collector: BrokerageReportCollector
) -> None:
    """Exact name_ko match returns correct UUID."""
    result = await collector._resolve_stock_id("삼성전자")
    assert result == test_stock.id


async def test_resolve_stock_id_no_match(
    db: AsyncSession, collector: BrokerageReportCollector
) -> None:
    """Unknown name returns None."""
    result = await collector._resolve_stock_id("존재하지않는종목")
    assert result is None


async def test_resolve_stock_id_empty_string(
    db: AsyncSession, collector: BrokerageReportCollector
) -> None:
    """Empty string returns None without querying DB."""
    result = await collector._resolve_stock_id("")
    assert result is None


# ---------------------------------------------------------------------------
# _upsert_reports — idempotency
# ---------------------------------------------------------------------------


async def test_upsert_reports_idempotent(
    db: AsyncSession, test_stock: Stock, collector: BrokerageReportCollector
) -> None:
    """Inserting the same source_url twice keeps only one row (ON CONFLICT DO NOTHING)."""
    report = {
        "stock_name": "삼성전자",
        "title": "중복 리포트",
        "brokerage_firm": "KB증권",
        "analyst_name": None,
        "target_price": None,
        "opinion": None,
        "source_url": "https://finance.naver.com/research/company_read.naver?nid=99999",
        "pdf_url": None,
        "published_at": datetime(2024, 3, 1, tzinfo=timezone.utc),
    }
    await collector._upsert_reports([dict(report)])
    await collector._upsert_reports([dict(report)])  # duplicate

    rows = (await db.execute(select(BrokerageReport))).scalars().all()
    assert len(rows) == 1


async def test_upsert_reports_returns_new_only(
    db: AsyncSession, collector: BrokerageReportCollector
) -> None:
    """First call returns 1 new report; second call for same URL returns 0."""
    report = {
        "stock_name": "",
        "title": "신규 리포트",
        "brokerage_firm": "신한증권",
        "analyst_name": None,
        "target_price": None,
        "opinion": None,
        "source_url": "https://finance.naver.com/research/company_read.naver?nid=88888",
        "pdf_url": None,
        "published_at": datetime(2024, 4, 1, tzinfo=timezone.utc),
    }
    new1 = await collector._upsert_reports([dict(report)])
    new2 = await collector._upsert_reports([dict(report)])
    assert len(new1) == 1
    assert len(new2) == 0


# ---------------------------------------------------------------------------
# _parse_report_row
# ---------------------------------------------------------------------------


def test_parse_report_row_valid(collector: BrokerageReportCollector) -> None:
    """Valid HTML row parses correctly."""
    from bs4 import BeautifulSoup

    html = textwrap.dedent("""\
        <tr>
          <td>삼성전자</td>
          <td><a href="/research/company_read.naver?nid=1">리포트 제목</a></td>
          <td>하나증권</td>
          <td>매수</td>
          <td>80,000</td>
          <td>김철수</td>
          <td>2024.06.10</td>
          <td><a href="http://pdf.example.com/a.pdf">PDF</a></td>
        </tr>
    """)
    row = BeautifulSoup(html, "html.parser").find("tr")
    result = collector._parse_report_row(row)

    assert result is not None
    assert result["title"] == "리포트 제목"
    assert result["brokerage_firm"] == "하나증권"
    assert result["opinion"] == "매수"
    assert result["target_price"] == 80000
    assert result["analyst_name"] == "김철수"
    assert result["published_at"] == datetime(2024, 6, 10, tzinfo=timezone.utc)
    assert result["pdf_url"] == "http://pdf.example.com/a.pdf"


def test_parse_report_row_too_few_cells(collector: BrokerageReportCollector) -> None:
    """Row with fewer than 6 cells returns None."""
    from bs4 import BeautifulSoup

    html = "<tr><td>one</td><td>two</td></tr>"
    row = BeautifulSoup(html, "html.parser").find("tr")
    assert collector._parse_report_row(row) is None


def test_parse_report_row_no_title_link(collector: BrokerageReportCollector) -> None:
    """Row without an <a> in the title cell returns None."""
    from bs4 import BeautifulSoup

    html = "<tr><td>삼성</td><td>링크없음</td><td>증권</td><td>매수</td><td>-</td><td>2024.01.01</td></tr>"
    row = BeautifulSoup(html, "html.parser").find("tr")
    assert collector._parse_report_row(row) is None


# ---------------------------------------------------------------------------
# _parse_date
# ---------------------------------------------------------------------------


def test_parse_date_full_format(collector: BrokerageReportCollector) -> None:
    assert collector._parse_date("2024.06.15") == datetime(2024, 6, 15, tzinfo=timezone.utc)


def test_parse_date_short_year(collector: BrokerageReportCollector) -> None:
    assert collector._parse_date("24.06.15") == datetime(2024, 6, 15, tzinfo=timezone.utc)


def test_parse_date_slash_separator(collector: BrokerageReportCollector) -> None:
    assert collector._parse_date("2024/06/15") == datetime(2024, 6, 15, tzinfo=timezone.utc)


def test_parse_date_invalid(collector: BrokerageReportCollector) -> None:
    assert collector._parse_date("not-a-date") is None


def test_parse_date_empty(collector: BrokerageReportCollector) -> None:
    assert collector._parse_date("") is None
