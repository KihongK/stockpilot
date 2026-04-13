import json
from collections.abc import AsyncGenerator
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.chat import ChatMessage, ChatSession
from app.models.stock import Stock
from app.schemas.chat import (
    ChatMessageRequest,
    ChatSessionCreate,
    ChatSessionResponse,
)
from app.schemas.stock import StockResponse


class ChatService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_session(self, user_id: UUID, body: ChatSessionCreate) -> ChatSessionResponse:
        """Create a new chat session."""
        stock_id = None
        stock_response = None

        if body.stock_symbol:
            result = await self.db.execute(
                select(Stock).where(Stock.symbol == body.stock_symbol)
            )
            stock = result.scalar_one_or_none()
            if stock:
                stock_id = stock.id
                stock_response = StockResponse.model_validate(stock)

        session = ChatSession(
            user_id=user_id,
            title=body.title,
            stock_context=stock_id,
        )
        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)

        return ChatSessionResponse(
            id=session.id,
            title=session.title,
            stock_context=stock_response,
            message_count=0,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )

    async def list_sessions(self, user_id: UUID) -> list[ChatSessionResponse]:
        """List all chat sessions for a user."""
        result = await self.db.execute(
            select(ChatSession)
            .where(ChatSession.user_id == user_id, ChatSession.is_active.is_(True))
            .order_by(ChatSession.updated_at.desc())
        )
        sessions = result.scalars().all()
        return [
            ChatSessionResponse(
                id=s.id,
                title=s.title,
                stock_context=None,
                message_count=s.message_count,
                created_at=s.created_at,
                updated_at=s.updated_at,
            )
            for s in sessions
        ]

    async def get_session(self, session_id: UUID, user_id: UUID) -> ChatSessionResponse:
        """Get a session with messages."""
        session = await self._get_owned(session_id, user_id)
        return ChatSessionResponse(
            id=session.id,
            title=session.title,
            stock_context=None,
            message_count=session.message_count,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )

    async def delete_session(self, session_id: UUID, user_id: UUID) -> None:
        """Soft-delete a chat session."""
        session = await self._get_owned(session_id, user_id)
        session.is_active = False

    async def stream_response(
        self, session_id: UUID, user_id: UUID, body: ChatMessageRequest
    ) -> AsyncGenerator[str, None]:
        """Stream assistant response as SSE."""
        session = await self._get_owned(session_id, user_id)

        # Save user message
        user_msg = ChatMessage(
            session_id=session.id,
            role="user",
            content=body.content,
        )
        self.db.add(user_msg)
        await self.db.flush()

        # TODO: invoke agent orchestrator with body.content
        # For now, yield a placeholder SSE stream
        placeholder = "이 기능은 현재 개발 중입니다. AI 에이전트가 곧 활성화됩니다."
        yield f"data: {json.dumps({'type': 'text', 'content': placeholder})}\n\n"

        # Save assistant message
        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=placeholder,
        )
        self.db.add(assistant_msg)
        session.message_count += 2
        await self.db.flush()

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    async def list_messages(
        self, session_id: UUID, user_id: UUID, page: int, size: int
    ) -> tuple[list[ChatMessage], int]:
        """List messages for a session with pagination (ASC order)."""
        await self._get_owned(session_id, user_id)

        count_result = await self.db.execute(
            select(func.count()).select_from(ChatMessage).where(ChatMessage.session_id == session_id)
        )
        total = count_result.scalar_one()

        result = await self.db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
            .offset((page - 1) * size)
            .limit(size)
        )
        messages = list(result.scalars().all())
        return messages, total

    async def _get_owned(self, session_id: UUID, user_id: UUID) -> ChatSession:
        result = await self.db.execute(
            select(ChatSession).where(ChatSession.id == session_id)
        )
        session = result.scalar_one_or_none()
        if session is None:
            raise NotFoundError(f"Chat session {session_id} not found")
        if session.user_id != user_id:
            raise ForbiddenError()
        return session
