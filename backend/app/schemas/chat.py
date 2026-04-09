from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.stock import StockResponse


class ChatSessionCreate(BaseModel):
    stock_symbol: str | None = None
    title: str | None = None
    persona_id: UUID | None = None
    workspace_id: UUID | None = None


class ChatSessionResponse(BaseModel):
    id: UUID
    title: str | None
    stock_context: StockResponse | None = None
    message_count: int
    persona_id: UUID | None = None
    workspace_id: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChatMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class ChatMessageResponse(BaseModel):
    id: UUID
    role: str
    content: str
    agent_context: dict | None
    tokens_used: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}
