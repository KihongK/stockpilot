"""
Built-in news and brokerage report tools (2 tools).
"""
from typing import Any

from agents.runtime.tool_registry import register_tool


@register_tool(
    name="get_stock_news",
    description="Get recent news articles related to a stock.",
    parameters={
        "type": "object",
        "properties": {
            "symbol": {
                "type": "string",
                "description": "KRX ticker symbol",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of articles to return (default: 20)",
                "default": 20,
            },
        },
        "required": ["symbol"],
    },
)
async def get_stock_news(symbol: str, limit: int = 20) -> list[dict[str, Any]]:
    """Return news_articles rows for the given stock.

    TODO(Wave 2a integration): wire to NewsService
    """
    return []


@register_tool(
    name="get_brokerage_reports",
    description="Get brokerage analyst reports for a stock.",
    parameters={
        "type": "object",
        "properties": {
            "symbol": {
                "type": "string",
                "description": "KRX ticker symbol",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of reports to return (default: 10)",
                "default": 10,
            },
        },
        "required": ["symbol"],
    },
)
async def get_brokerage_reports(symbol: str, limit: int = 10) -> list[dict[str, Any]]:
    """Return brokerage_reports rows for the given stock.

    TODO(Wave 2a integration): wire to BrokerageReportService
    """
    return []
