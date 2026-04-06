from datetime import datetime

from pydantic import BaseModel


class PipelineStatusResponse(BaseModel):
    pipeline_name: str
    status: str
    last_run_at: datetime | None
    next_run_at: datetime | None
    records_processed: int | None

    model_config = {"from_attributes": True}


class PipelineTriggerResponse(BaseModel):
    pipeline_name: str
    message: str
    run_id: str
