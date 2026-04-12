"""
Built-in market overview tools (1 tool).
"""
from typing import Any

from agents.runtime.tool_registry import register_tool


@register_tool(
    name="get_market_overview",
    description=(
        "Get a summary of current Korean market conditions including "
        "KOSPI and KOSDAQ index levels, top movers, and market breadth."
    ),
    parameters={
        "type": "object",
        "properties": {
            "include_top_movers": {
                "type": "boolean",
                "description": "Include top gainers and losers (default: true)",
                "default": True,
            },
        },
        "required": [],
    },
)
async def get_market_overview(include_top_movers: bool = True) -> dict[str, Any]:
    """Return KOSPI/KOSDAQ summary and top movers.

    TODO(Wave 2a integration): wire to StockService / pykrx pipeline data
    """
    return {
        "kospi": {"level": None, "change_pct": None},
        "kosdaq": {"level": None, "change_pct": None},
        "top_gainers": [],
        "top_losers": [],
        "stub": True,
    }
