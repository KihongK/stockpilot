# backend/app/schemas/cron_job.py
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CronJobCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="")
    target_persona_id: UUID
    workspace_id: UUID | None = None
    cron_expression: str = Field(min_length=1, max_length=100)
    task_template: dict


class CronJobUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    cron_expression: str | None = Field(None, min_length=1, max_length=100)
    task_template: dict | None = None
    is_active: bool | None = None


class CronJobResponse(BaseModel):
    id: UUID
    name: str
    description: str
    creator_type: str
    creator_persona_id: UUID | None
    target_persona_id: UUID
    workspace_id: UUID | None
    cron_expression: str
    task_template: dict
    is_active: bool
    last_run_at: datetime | None
    next_run_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CronJobRunResponse(BaseModel):
    id: UUID
    cron_job_id: UUID
    status: str
    result_summary: str | None
    output_session_id: UUID | None
    output_report_id: UUID | None
    duration_ms: int | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None

    model_config = {"from_attributes": True}
