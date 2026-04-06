import json
from uuid import UUID

import redis.asyncio as redis


class TaskQueue:
    """Redis-based task queue for agent orchestration."""

    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis = redis.from_url(redis_url, decode_responses=True)

    async def enqueue_report(self, report_id: UUID, params: dict) -> str:
        """Enqueue a report generation job."""
        job_id = str(report_id)
        await self.redis.hset(f"report:{job_id}", mapping={
            "status": "queued",
            "progress": "0.0",
            "current_agent": "",
            "params": json.dumps(params),
        })
        await self.redis.lpush("queue:reports", job_id)
        return job_id

    async def update_progress(
        self, report_id: UUID, progress: float, current_agent: str, status: str = "generating"
    ):
        """Update report generation progress."""
        await self.redis.hset(f"report:{str(report_id)}", mapping={
            "status": status,
            "progress": str(progress),
            "current_agent": current_agent,
        })
        # Publish progress event for SSE
        await self.redis.publish(
            f"progress:{str(report_id)}",
            json.dumps({"progress": progress, "current_agent": current_agent, "status": status}),
        )

    async def get_progress(self, report_id: UUID) -> dict | None:
        """Get current progress for a report."""
        data = await self.redis.hgetall(f"report:{str(report_id)}")
        if not data:
            return None
        return data

    async def dequeue_report(self) -> str | None:
        """Dequeue next report job (blocking pop)."""
        result = await self.redis.brpop("queue:reports", timeout=5)
        if result:
            return result[1]
        return None

    async def close(self) -> None:
        await self.redis.aclose()
