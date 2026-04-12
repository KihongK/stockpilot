"""
Built-in AI report tools (3 tools).
"""
from typing import Any

from agents.runtime.tool_registry import register_tool


@register_tool(
    name="create_ai_report",
    description="Trigger AI-generated analysis report for one or more stocks.",
    parameters={
        "type": "object",
        "properties": {
            "symbols": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of KRX ticker symbols to analyse",
            },
            "user_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID of the requesting user (injected by invoker)",
            },
            "include_community": {
                "type": "boolean",
                "description": "Include community sentiment data in the report (default: false)",
                "default": False,
            },
        },
        "required": ["symbols", "user_id"],
    },
)
async def create_ai_report(
    symbols: list[str], user_id: str, include_community: bool = False
) -> dict[str, Any]:
    """Enqueue a report generation job via ReportService.

    TODO(Wave 2a integration): wire to ReportService.create_report() + Orchestrator
    """
    return {"symbols": symbols, "queued": False, "stub": True}


@register_tool(
    name="get_report",
    description="Retrieve a previously generated AI report by its ID.",
    parameters={
        "type": "object",
        "properties": {
            "report_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID of the report to fetch",
            },
            "user_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID of the requesting user (injected by invoker)",
            },
        },
        "required": ["report_id", "user_id"],
    },
)
async def get_report(report_id: str, user_id: str) -> dict[str, Any]:
    """Fetch a report from the reports table.

    TODO(Wave 2a integration): wire to ReportService.get_report()
    """
    return {"report_id": report_id, "stub": True}


@register_tool(
    name="list_reports",
    description="List recent AI-generated reports for the current user.",
    parameters={
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID of the requesting user (injected by invoker)",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of reports to return (default: 20)",
                "default": 20,
            },
        },
        "required": ["user_id"],
    },
)
async def list_reports(user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    """List reports owned by the user.

    TODO(Wave 2a integration): wire to ReportService.list_reports()
    """
    return []
