"""
Built-in watchlist management tools (3 tools).

These require a user_id which the skill_invoker injects from the auth context.
"""
from typing import Any

from agents.runtime.tool_registry import register_tool


@register_tool(
    name="list_watchlists",
    description="List all watchlists belonging to the current user.",
    parameters={
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID of the authenticated user (injected by invoker)",
            },
        },
        "required": ["user_id"],
    },
)
async def list_watchlists(user_id: str) -> list[dict[str, Any]]:
    """Return watchlist summaries for the user.

    TODO(Wave 2a integration): wire to WatchlistService.list_watchlists()
    """
    return []


@register_tool(
    name="add_stock_to_watchlist",
    description="Add a stock to one of the current user's watchlists.",
    parameters={
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID of the authenticated user (injected by invoker)",
            },
            "watchlist_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID of the target watchlist",
            },
            "stock_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID of the stock to add",
            },
        },
        "required": ["user_id", "watchlist_id", "stock_id"],
    },
)
async def add_stock_to_watchlist(
    user_id: str, watchlist_id: str, stock_id: str
) -> dict[str, Any]:
    """Add stock to watchlist via WatchlistService.

    TODO(Wave 2a integration): wire to WatchlistService.add_stock()
    """
    return {"watchlist_id": watchlist_id, "stock_id": stock_id, "added": False, "stub": True}


@register_tool(
    name="remove_stock_from_watchlist",
    description="Remove a stock from one of the current user's watchlists.",
    parameters={
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID of the authenticated user (injected by invoker)",
            },
            "watchlist_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID of the target watchlist",
            },
            "stock_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID of the stock to remove",
            },
        },
        "required": ["user_id", "watchlist_id", "stock_id"],
    },
)
async def remove_stock_from_watchlist(
    user_id: str, watchlist_id: str, stock_id: str
) -> dict[str, Any]:
    """Remove stock from watchlist via WatchlistService.

    TODO(Wave 2a integration): wire to WatchlistService.remove_stock()
    """
    return {"watchlist_id": watchlist_id, "stock_id": stock_id, "removed": False, "stub": True}
