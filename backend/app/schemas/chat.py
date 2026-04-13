from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.base import BaseSchema

from app.schemas.stock import StockResponse


class ChatSessionCreate(BaseSchema):
    stock_symbol: str | None = None
    title: str | None = None
    persona_id: UUID | None = None
    workspace_id: UUID | None = None


class ChatSessionResponse(BaseSchema):
    id: UUID
    title: str | None
    stock_context: StockResponse | None = None
    message_count: int
    persona_id: UUID | None = None
    workspace_id: UUID | None = None
    created_at: datetime
    updated_at: datetime


class ChatMessageRequest(BaseSchema):
    content: str = Field(min_length=1, max_length=4000)


class ChatMessageResponse(BaseSchema):
    id: UUID
    session_id: UUID
    role: str
    content: str
    agent_context: dict | None
    tokens_used: int = 0
    created_at: datetime
