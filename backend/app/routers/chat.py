import math
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.base import PaginatedResponse
from app.schemas.chat import (
    ChatMessageRequest,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionResponse,
)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/sessions", response_model=ChatSessionResponse, status_code=201)
async def create_session(
    body: ChatSessionCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ChatSessionResponse:
    from app.services.chat_service import ChatService
    return await ChatService(db).create_session(current_user.id, body)


@router.get("/sessions", response_model=list[ChatSessionResponse])
async def list_sessions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ChatSessionResponse]:
    from app.services.chat_service import ChatService
    return await ChatService(db).list_sessions(current_user.id)


@router.get("/sessions/{session_id}", response_model=ChatSessionResponse)
async def get_session(
    session_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ChatSessionResponse:
    from app.services.chat_service import ChatService
    return await ChatService(db).get_session(session_id, current_user.id)


@router.delete("/sessions/{session_id}", status_code=204)
async def delete_session(
    session_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    from app.services.chat_service import ChatService
    await ChatService(db).delete_session(session_id, current_user.id)


@router.get(
    "/sessions/{session_id}/messages",
    response_model=PaginatedResponse[ChatMessageResponse],
)
async def list_messages(
    session_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
) -> PaginatedResponse[ChatMessageResponse]:
    from app.services.chat_service import ChatService

    messages, total = await ChatService(db).list_messages(session_id, current_user.id, page, size)
    return PaginatedResponse(
        items=[ChatMessageResponse.model_validate(m) for m in messages],
        total=total,
        page=page,
        size=size,
        pages=math.ceil(total / size) if total > 0 else 0,
    )


@router.post("/sessions/{session_id}/messages")
async def send_message(
    session_id: UUID,
    body: ChatMessageRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StreamingResponse:
    """Send a message and receive SSE streamed response."""
    from app.services.chat_service import ChatService
    return StreamingResponse(
        ChatService(db).stream_response(session_id, current_user.id, body),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
