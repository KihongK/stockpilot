from datetime import datetime

from app.schemas.base import BaseSchema


class PipelineStatusResponse(BaseSchema):
    pipeline_name: str
    status: str
    last_run_at: datetime | None
    next_run_at: datetime | None
    records_processed: int | None


class PipelineTriggerResponse(BaseSchema):
    pipeline_name: str
    message: str
    run_id: str
