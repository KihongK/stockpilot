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
