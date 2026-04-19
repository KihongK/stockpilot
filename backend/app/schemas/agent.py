from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from agents.base import LLMProvider


class AgentTaskResponse(BaseModel):
    id: UUID
    report_id: UUID | None
    chat_message_id: UUID | None
    agent_type: str
    status: str
    llm_provider: str | None = Field(
        default=None,
        description="Optional normalized inference provider telemetry ('openai' or 'local').",
    )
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

    @field_validator("llm_provider", mode="before")
    @classmethod
    def normalize_llm_provider(cls, value: str | None) -> str | None:
        normalized_provider = LLMProvider.normalize(value)
        return normalized_provider.value if normalized_provider else None

    model_config = {"from_attributes": True}
