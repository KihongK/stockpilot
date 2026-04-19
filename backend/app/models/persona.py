from __future__ import annotations

from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Persona(Base):
    __tablename__ = "personas"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    avatar: Mapped[str | None] = mapped_column(String(500), nullable=True)
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    llm_provider: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # canonical: "openai" | "claude" | "local" (legacy values normalized in schema/service)
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False)
    persona_type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # "system_preset" | "user_custom"
    role: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # "secretary" | "manager" | "agent"
    workspace_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="SET NULL"),
        nullable=True,
    )
    config: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[str] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[str] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    workspace = relationship("Workspace", foreign_keys=[workspace_id], back_populates="personas")
    chat_sessions = relationship("ChatSession", back_populates="persona")

    __table_args__ = (
        Index("idx_personas_workspace_id", "workspace_id"),
        Index("idx_personas_role", "role"),
        Index("idx_personas_persona_type", "persona_type"),
    )
