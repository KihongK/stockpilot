from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.chat import ChatMessage, ChatSession
from app.models.stock import Stock
from app.schemas.chat import (
    ChatMessageRequest,
    ChatMessageResponse,
    ChatSessionDetailResponse,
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

    async def get_session(self, session_id: UUID, user_id: UUID) -> ChatSessionDetailResponse:
        """Get a session with its message history."""
        session = await self._get_owned(session_id, user_id)
        stock_response = StockResponse.model_validate(session.stock) if session.stock else None
        ordered_messages = sorted(session.messages, key=lambda message: message.created_at)
        return ChatSessionDetailResponse(
            session=ChatSessionResponse(
                id=session.id,
                title=session.title,
                stock_context=stock_response,
                message_count=session.message_count,
                created_at=session.created_at,
                updated_at=session.updated_at,
            ),
            messages=[
                ChatMessageResponse.model_validate(message)
                for message in ordered_messages
            ],
        )

    async def delete_session(self, session_id: UUID, user_id: UUID) -> None:
        """Soft-delete a chat session."""
        session = await self._get_owned(session_id, user_id)
        session.is_active = False

    async def send_message(
        self, session_id: UUID, user_id: UUID, body: ChatMessageRequest
    ) -> ChatMessageResponse:
        """Persist a user message and a placeholder assistant response."""
        session = await self._get_owned(session_id, user_id)

        # Save user message
        user_msg = ChatMessage(
            session_id=session.id,
            role="user",
            content=body.content,
        )
        self.db.add(user_msg)
        await self.db.flush()

        # TODO: invoke aligned agent orchestrator with body.content
        placeholder = "이 기능은 현재 개발 중입니다. AI 에이전트가 곧 활성화됩니다."

        # Save assistant message
        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=placeholder,
        )
        self.db.add(assistant_msg)
        session.message_count += 2
        await self.db.flush()
        await self.db.refresh(assistant_msg)
        return ChatMessageResponse.model_validate(assistant_msg)

    async def _get_owned(self, session_id: UUID, user_id: UUID) -> ChatSession:
        result = await self.db.execute(
            select(ChatSession)
            .where(ChatSession.id == session_id)
            .options(
                selectinload(ChatSession.stock),
                selectinload(ChatSession.messages),
            )
        )
        session = result.scalar_one_or_none()
        if session is None:
            raise NotFoundError(f"Chat session {session_id} not found")
        if session.user_id != user_id:
            raise ForbiddenError()
        return session
