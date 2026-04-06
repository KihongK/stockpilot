from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class AgentTaskResponse(BaseModel):
    id: UUID
    report_id: UUID | None
    chat_message_id: UUID | None
    agent_type: str
    status: str
    llm_provider: str | None
    input_params: dict
    output_data: dict | None
    error_message: str | None
    tokens_used: int
    cost_usd: Decimal
    duration_ms: int | None
    retry_count: int
    queued_at: datetime
    started_at: datetime | None
    completed_at: datetime | None

    model_config = {"from_attributes": True}
