from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_create_persona(db: AsyncSession):
    from app.models.persona import Persona

    persona = Persona(
        name="news-analyst",
        display_name="뉴스 분석가",
        system_prompt="You are a Korean stock market news analyst.",
        llm_provider="claude",
        llm_model="claude-sonnet-4-20250514",
        persona_type="system_preset",
        role="agent",
    )
    db.add(persona)
    await db.flush()
    await db.refresh(persona)

    assert persona.id is not None
    assert persona.name == "news-analyst"
    assert persona.role == "agent"
    assert persona.is_active is True
    assert persona.config == {}
    assert persona.workspace_id is None


@pytest.mark.asyncio
async def test_persona_unique_name(db: AsyncSession):
    from app.models.persona import Persona

    p1 = Persona(
        name="unique-test",
        display_name="Test 1",
        system_prompt="prompt",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
        persona_type="user_custom",
        role="agent",
    )
    db.add(p1)
    await db.flush()

    p2 = Persona(
        name="unique-test",
        display_name="Test 2",
        system_prompt="prompt",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
        persona_type="user_custom",
        role="agent",
    )
    db.add(p2)

    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError):
        await db.flush()


@pytest.mark.asyncio
async def test_create_workspace(db: AsyncSession):
    from app.models.persona import Persona
    from app.models.workspace import Workspace

    manager = Persona(
        name="research-manager",
        display_name="리서치 매니저",
        system_prompt="You manage the research workspace.",
        llm_provider="claude",
        llm_model="claude-sonnet-4-20250514",
        persona_type="system_preset",
        role="manager",
    )
    db.add(manager)
    await db.flush()

    ws = Workspace(
        name="research",
        description="주식 리서치 워크스페이스",
        manager_persona_id=manager.id,
    )
    db.add(ws)
    await db.flush()
    await db.refresh(ws)

    assert ws.id is not None
    assert ws.name == "research"
    assert ws.manager_persona_id == manager.id
    assert ws.is_active is True
    assert ws.config == {}


@pytest.mark.asyncio
async def test_workspace_persona_relationship(db: AsyncSession):
    from app.models.persona import Persona
    from app.models.workspace import Workspace

    manager = Persona(
        name="trading-manager",
        display_name="트레이딩 매니저",
        system_prompt="You manage the trading workspace.",
        llm_provider="claude",
        llm_model="claude-sonnet-4-20250514",
        persona_type="system_preset",
        role="manager",
    )
    db.add(manager)
    await db.flush()

    ws = Workspace(
        name="trading",
        description="트레이딩 워크스페이스",
        manager_persona_id=manager.id,
    )
    db.add(ws)
    await db.flush()

    # Link manager to workspace
    manager.workspace_id = ws.id
    await db.flush()

    agent = Persona(
        name="strategy-agent",
        display_name="전략 에이전트",
        system_prompt="You analyze trading strategies.",
        llm_provider="vllm",
        llm_model="EXAONE-3.5-7.8B-Instruct",
        persona_type="system_preset",
        role="agent",
        workspace_id=ws.id,
    )
    db.add(agent)
    await db.flush()

    await db.refresh(ws, ["personas"])
    assert len(ws.personas) == 2
    assert {p.name for p in ws.personas} == {"trading-manager", "strategy-agent"}


@pytest.mark.asyncio
async def test_create_activity_log(db: AsyncSession):
    from app.models.activity_log import ActivityLog

    log = ActivityLog(
        action_type="message",
        summary="사용자가 뉴스 에이전트에게 메시지 전송",
        extra_metadata={"content_preview": "반도체 뉴스 요약해줘"},
    )
    db.add(log)
    await db.flush()
    await db.refresh(log)

    assert log.id is not None
    assert log.action_type == "message"
    assert log.session_id is None
    assert log.persona_id is None


@pytest.mark.asyncio
async def test_create_cron_job(db: AsyncSession):
    from app.models.persona import Persona
    from app.models.cron_job import CronJob

    persona = Persona(
        name="cron-target",
        display_name="크론 대상",
        system_prompt="prompt",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
        persona_type="system_preset",
        role="agent",
    )
    db.add(persona)
    await db.flush()

    job = CronJob(
        name="daily-news-summary",
        description="매일 9시 뉴스 요약",
        creator_type="user",
        target_persona_id=persona.id,
        cron_expression="0 9 * * 1-5",
        task_template={
            "action": "summarize_news",
            "params": {"symbols": ["005930"]},
            "output": "session",
        },
    )
    db.add(job)
    await db.flush()
    await db.refresh(job)

    assert job.id is not None
    assert job.is_active is True
    assert job.task_template["action"] == "summarize_news"


@pytest.mark.asyncio
async def test_create_cron_job_run(db: AsyncSession):
    from app.models.persona import Persona
    from app.models.cron_job import CronJob, CronJobRun

    persona = Persona(
        name="cron-run-target",
        display_name="실행 대상",
        system_prompt="prompt",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
        persona_type="system_preset",
        role="agent",
    )
    db.add(persona)
    await db.flush()

    job = CronJob(
        name="test-run-job",
        description="test",
        creator_type="user",
        target_persona_id=persona.id,
        cron_expression="0 9 * * *",
        task_template={"action": "analyze_stock", "params": {}, "output": "silent"},
    )
    db.add(job)
    await db.flush()

    run = CronJobRun(
        cron_job_id=job.id,
        status="completed",
        result_summary="분석 완료",
        duration_ms=1500,
    )
    db.add(run)
    await db.flush()
    await db.refresh(run)

    assert run.id is not None
    assert run.cron_job_id == job.id
    assert run.status == "completed"


@pytest.mark.asyncio
async def test_chat_session_with_persona(db: AsyncSession, test_user):
    from app.models.persona import Persona
    from app.models.workspace import Workspace
    from app.models.chat import ChatSession

    manager = Persona(
        name="chat-test-manager",
        display_name="매니저",
        system_prompt="prompt",
        llm_provider="claude",
        llm_model="claude-sonnet-4-20250514",
        persona_type="system_preset",
        role="manager",
    )
    db.add(manager)
    await db.flush()

    ws = Workspace(
        name="chat-test-ws",
        description="test workspace",
        manager_persona_id=manager.id,
    )
    db.add(ws)
    await db.flush()

    agent = Persona(
        name="chat-test-agent",
        display_name="에이전트",
        system_prompt="prompt",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
        persona_type="system_preset",
        role="agent",
        workspace_id=ws.id,
    )
    db.add(agent)
    await db.flush()

    session = ChatSession(
        user_id=test_user.id,
        title="Test chat",
        persona_id=agent.id,
        workspace_id=ws.id,
    )
    db.add(session)
    await db.flush()
    await db.refresh(session)

    assert session.persona_id == agent.id
    assert session.workspace_id == ws.id


@pytest.mark.asyncio
async def test_agent_task_with_delegation(db: AsyncSession):
    from app.models.persona import Persona
    from app.models.agent_task import AgentTask

    requester = Persona(
        name="task-requester",
        display_name="요청자",
        system_prompt="prompt",
        llm_provider="claude",
        llm_model="claude-sonnet-4-20250514",
        persona_type="system_preset",
        role="agent",
    )
    target = Persona(
        name="task-target",
        display_name="대상",
        system_prompt="prompt",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
        persona_type="system_preset",
        role="agent",
    )
    db.add_all([requester, target])
    await db.flush()

    task = AgentTask(
        agent_type="news",
        status="queued",
        llm_provider="vllm",
        requester_persona_id=requester.id,
        target_persona_id=target.id,
        delegated_via="secretary",
    )
    db.add(task)
    await db.flush()
    await db.refresh(task)

    assert task.requester_persona_id == requester.id
    assert task.target_persona_id == target.id
    assert task.delegated_via == "secretary"
    assert task.parent_task_id is None
