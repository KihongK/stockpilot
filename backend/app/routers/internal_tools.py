"""
Internal tool dispatch router.

Endpoints:
  GET  /api/v1/internal/tools           — list all registered in-process tools
  POST /api/v1/internal/tools/{name}    — dispatch a named tool call

All endpoints require authenticated users (Bearer token).
The user_id is automatically injected into tool calls that accept it.
"""
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.base import BaseSchema

router = APIRouter(prefix="/internal/tools", tags=["internal-tools"])


class ToolCallRequest(BaseSchema):
    kwargs: dict[str, Any] = Field(default_factory=dict)


class ToolSchemaResponse(BaseSchema):
    name: str
    description: str
    parameters: dict[str, Any]


@router.get("", response_model=list[ToolSchemaResponse])
async def list_registered_tools(
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[ToolSchemaResponse]:
    """List all in-process tools registered via @register_tool."""
    from agents.runtime.tool_registry import list_tools

    return [
        ToolSchemaResponse(
            name=m.name,
            description=m.description,
            parameters=m.parameters,
        )
        for m in list_tools()
    ]


@router.post("/{tool_name}")
async def dispatch_tool_endpoint(
    tool_name: str,
    body: ToolCallRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """Dispatch a named tool call with the provided kwargs.

    ``user_id`` is injected automatically from the authenticated user.
    Returns ``{"result": <tool_return_value>}``.
    Raises 404 if the tool is not registered.
    """
    from agents.runtime.skill_invoker import SkillInvoker

    try:
        result = await SkillInvoker(db, current_user.id).invoke(tool_name, **body.kwargs)
        return {"result": result}
    except KeyError as exc:
        raise NotFoundError(str(exc)) from exc
