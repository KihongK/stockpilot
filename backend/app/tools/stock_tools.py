"""
Built-in stock data tools (4 tools).

Tools are registered at import time via @register_tool.
Service calls are stubbed — full wiring happens after Wave 1 services land.
"""
from typing import Any

from agents.runtime.tool_registry import register_tool


@register_tool(
    name="get_stock_info",
    description="Get detailed information about a stock by its KRX ticker symbol.",
    parameters={
        "type": "object",
        "properties": {
            "symbol": {
                "type": "string",
                "description": "KRX ticker symbol (e.g. '005930' for Samsung Electronics)",
            },
        },
        "required": ["symbol"],
    },
)
async def get_stock_info(symbol: str) -> dict[str, Any]:
    """Return stock metadata from the stocks table.

    TODO(Wave 2a integration): wire to StockService.get_stock_by_symbol()
    """
    return {"symbol": symbol, "stub": True}


@register_tool(
    name="get_stock_price_history",
    description="Get historical OHLCV price data for a stock.",
    parameters={
        "type": "object",
        "properties": {
            "symbol": {
                "type": "string",
                "description": "KRX ticker symbol",
            },
            "days": {
                "type": "integer",
                "description": "Number of calendar days of history to return (default: 30)",
                "default": 30,
            },
        },
        "required": ["symbol"],
    },
)
async def get_stock_price_history(symbol: str, days: int = 30) -> dict[str, Any]:
    """Return OHLCV rows from the stock_prices table.

    TODO(Wave 2a integration): wire to StockService.get_price_history()
    """
    return {"symbol": symbol, "days": days, "prices": [], "stub": True}


@register_tool(
    name="search_stocks",
    description="Search for stocks by Korean name or ticker symbol.",
    parameters={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Partial name or ticker to search for",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results (default: 10)",
                "default": 10,
            },
        },
        "required": ["query"],
    },
)
async def search_stocks(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Full-text search over stocks.name_ko / stocks.symbol.

    TODO(Wave 2a integration): wire to StockService.search()
    """
    return []


@register_tool(
    name="get_financial_statements",
    description=(
        "Get financial statements (income statement, balance sheet, cash flow) "
        "for a stock from DART filings."
    ),
    parameters={
        "type": "object",
        "properties": {
            "symbol": {
                "type": "string",
                "description": "KRX ticker symbol",
            },
            "year": {
                "type": "integer",
                "description": "Fiscal year (e.g. 2023)",
            },
            "quarter": {
                "type": "integer",
                "description": "Quarter 1-4; omit for full-year annual report",
            },
        },
        "required": ["symbol", "year"],
    },
)
async def get_financial_statements(
    symbol: str, year: int, quarter: int | None = None
) -> dict[str, Any]:
    """Return financial statement rows from the financial_statements table.

    TODO(Wave 2a integration): wire to FinancialService
    """
    return {"symbol": symbol, "year": year, "quarter": quarter, "data": {}, "stub": True}
