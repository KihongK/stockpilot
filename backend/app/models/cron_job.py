from __future__ import annotations

from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class CronJob(Base):
    __tablename__ = "cron_jobs"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    creator_type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # secretary | manager | agent | user
    creator_persona_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("personas.id", ondelete="SET NULL"),
        nullable=True,
    )
    target_persona_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("personas.id", ondelete="CASCADE"),
        nullable=False,
    )
    workspace_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="SET NULL"),
        nullable=True,
    )
    cron_expression: Mapped[str] = mapped_column(String(100), nullable=False)
    task_template: Mapped[dict] = mapped_column(JSONB, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_run_at: Mapped[str | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    next_run_at: Mapped[str | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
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
    creator_persona = relationship("Persona", foreign_keys=[creator_persona_id])
    target_persona = relationship("Persona", foreign_keys=[target_persona_id])
    runs = relationship("CronJobRun", back_populates="cron_job", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_cron_jobs_target_persona", "target_persona_id"),
        Index("idx_cron_jobs_workspace", "workspace_id"),
        Index("idx_cron_jobs_is_active", "is_active"),
    )


class CronJobRun(Base):
    __tablename__ = "cron_job_runs"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    cron_job_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cron_jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="queued"
    )  # queued | running | completed | failed
    result_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_session_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    output_report_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("reports.id", ondelete="SET NULL"),
        nullable=True,
    )
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[str | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[str | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    cron_job = relationship("CronJob", back_populates="runs")

    __table_args__ = (
        Index("idx_cron_job_runs_job_started", "cron_job_id", "started_at"),
        Index("idx_cron_job_runs_status", "status"),
    )
