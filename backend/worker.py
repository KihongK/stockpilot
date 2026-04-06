"""
Background worker process for async report generation.

Dequeues report jobs from Redis and runs the Orchestrator pipeline.
Run with: python worker.py
"""

import asyncio
import json
import logging
import os
import signal
from uuid import UUID

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from agents.task_queue import TaskQueue
from agents.orchestrator import Orchestrator, OrchestratorError
from agents.llm_router import LLMRouter
from agents.base import AgentType
from agents.financial_agent import FinancialAgent
from agents.news_agent import NewsAgent
from agents.research_agent import ResearchAgent
from agents.community_agent import CommunityAgent
from agents.analyst_agent import AnalystAgent
from agents.report_agent import ReportAgent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("worker")


def build_orchestrator(llm_router: LLMRouter) -> Orchestrator:
    """Instantiate all agents and build the orchestrator."""
    agents = {
        AgentType.FINANCIAL: FinancialAgent(llm_router),
        AgentType.NEWS: NewsAgent(llm_router),
        AgentType.RESEARCH: ResearchAgent(llm_router),
        AgentType.COMMUNITY: CommunityAgent(llm_router),
        AgentType.ANALYST: AnalystAgent(llm_router),
        AgentType.REPORT: ReportAgent(llm_router),
    }
    return Orchestrator(agents=agents, llm_router=llm_router)


async def process_report(
    job_id: str,
    orchestrator: Orchestrator,
    task_queue: TaskQueue,
    db: AsyncSession,
) -> None:
    """Process a single report generation job."""
    report_id = UUID(job_id)
    logger.info("Processing report %s", job_id)

    # Get job params from Redis
    progress = await task_queue.get_progress(report_id)
    if not progress:
        logger.error("No job data found for report %s", job_id)
        return

    params = json.loads(progress.get("params", "{}"))
    stock_symbols = params.get("stock_symbols", [])
    user_id = UUID(params.get("user_id", "00000000-0000-0000-0000-000000000000"))
    include_community = params.get("include_community", False)

    # Update DB: report status -> generating
    try:
        await _update_report_status(db, report_id, "generating")
    except Exception as e:
        logger.error("Failed to update report status: %s", e)

    async def on_progress(current_agents: list[str], status: str, pct: float) -> None:
        agent_str = ", ".join(current_agents)
        await task_queue.update_progress(report_id, pct, agent_str, "generating")

    try:
        context = await orchestrator.run_report(
            stock_symbols=stock_symbols,
            report_id=report_id,
            user_id=user_id,
            include_community=include_community,
            on_progress=on_progress,
        )

        # Save report content to DB
        report_content = context.results.get(AgentType.REPORT, {})
        await _save_report_content(db, report_id, report_content)
        await _update_report_status(db, report_id, "completed")
        await task_queue.update_progress(report_id, 1.0, "", "completed")
        logger.info("Report %s completed successfully", job_id)

    except OrchestratorError as e:
        logger.error("Orchestrator error for report %s: %s", job_id, e)
        await _update_report_status(db, report_id, "failed", error_message=str(e))
        await task_queue.update_progress(report_id, 0.0, "", "failed")
    except Exception as e:
        logger.exception("Unexpected error processing report %s: %s", job_id, e)
        await _update_report_status(db, report_id, "failed", error_message=str(e))
        await task_queue.update_progress(report_id, 0.0, "", "failed")


async def _update_report_status(
    db: AsyncSession,
    report_id: UUID,
    status: str,
    error_message: str | None = None,
) -> None:
    """Update report status in the database."""
    # TODO: Use SQLAlchemy ORM model once backend/app/models/ is complete
    from sqlalchemy import text
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    if status == "completed":
        await db.execute(
            text("""
                UPDATE reports
                SET status = :status, completed_at = :now, updated_at = :now
                WHERE id = :id
            """),
            {"status": status, "now": now, "id": str(report_id)},
        )
    elif status == "generating":
        await db.execute(
            text("""
                UPDATE reports
                SET status = :status, started_at = :now, updated_at = :now
                WHERE id = :id
            """),
            {"status": status, "now": now, "id": str(report_id)},
        )
    else:
        await db.execute(
            text("""
                UPDATE reports
                SET status = :status, error_message = :error, updated_at = :now
                WHERE id = :id
            """),
            {"status": status, "error": error_message, "now": now, "id": str(report_id)},
        )
    await db.commit()


async def _save_report_content(db: AsyncSession, report_id: UUID, content: dict) -> None:
    """Save generated report content to the database."""
    # TODO: Use SQLAlchemy ORM model once backend/app/models/ is complete
    import json as _json
    from sqlalchemy import text

    await db.execute(
        text("""
            UPDATE reports
            SET content = :content, content_markdown = :markdown
            WHERE id = :id
        """),
        {
            "content": _json.dumps(content.get("content", {}), ensure_ascii=False),
            "markdown": content.get("content_markdown", ""),
            "id": str(report_id),
        },
    )
    await db.commit()


async def main() -> None:
    """Main worker loop."""
    database_url = os.environ.get(
        "DATABASE_URL",
        "postgresql+asyncpg://stockpilot:stockpilot@localhost:5432/stockpilot",
    )
    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379")
    claude_api_key = os.environ.get("CLAUDE_API_KEY", "")
    vllm_base_url = os.environ.get("VLLM_BASE_URL", "http://localhost:8080/v1")
    vllm_model = os.environ.get("VLLM_MODEL", "LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct")

    # Set up DB
    engine = create_async_engine(database_url, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    # Set up LLM router and orchestrator
    llm_router = LLMRouter(
        claude_api_key=claude_api_key,
        vllm_base_url=vllm_base_url,
        vllm_model=vllm_model,
    )
    orchestrator = build_orchestrator(llm_router)
    task_queue = TaskQueue(redis_url=redis_url)

    # Graceful shutdown
    shutdown_event = asyncio.Event()

    def _handle_signal() -> None:
        logger.info("Shutdown signal received")
        shutdown_event.set()

    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, _handle_signal)

    logger.info("Worker started. Waiting for jobs...")

    while not shutdown_event.is_set():
        try:
            job_id = await task_queue.dequeue_report()
            if job_id:
                async with async_session() as db:
                    await process_report(job_id, orchestrator, task_queue, db)
        except Exception as e:
            logger.exception("Worker loop error: %s", e)
            await asyncio.sleep(5)  # Back off on unexpected errors

    # Cleanup
    logger.info("Worker shutting down...")
    await task_queue.close()
    await llm_router.close()
    await engine.dispose()
    logger.info("Worker stopped.")


if __name__ == "__main__":
    asyncio.run(main())
