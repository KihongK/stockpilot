# Phase 1: DB Models + CRUD Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create Persona, Workspace, ActivityLog, CronJob/CronJobRun database models with Alembic migrations, extend ChatSession and AgentTask, and build CRUD APIs for personas and workspaces.

**Architecture:** New SQLAlchemy models follow existing patterns (UUID PKs, JSONB config, mapped_column). Services follow constructor DI with AsyncSession. Routers use Annotated dependencies. Alembic handles migrations.

**Tech Stack:** Python 3.12+, FastAPI, SQLAlchemy async, asyncpg, Alembic, Pydantic v2

**Spec:** `docs/superpowers/specs/2026-04-10-persona-workspace-cron-design.md`

---

## File Structure

### New Files

| File | Responsibility |
|------|---------------|
| `backend/app/models/persona.py` | Persona SQLAlchemy model |
| `backend/app/models/workspace.py` | Workspace SQLAlchemy model |
| `backend/app/models/activity_log.py` | ActivityLog SQLAlchemy model |
| `backend/app/models/cron_job.py` | CronJob + CronJobRun SQLAlchemy models |
| `backend/app/schemas/persona.py` | Persona Pydantic request/response schemas |
| `backend/app/schemas/workspace.py` | Workspace Pydantic request/response schemas |
| `backend/app/schemas/cron_job.py` | CronJob Pydantic schemas (for later use) |
| `backend/app/services/persona_service.py` | Persona CRUD + model hotswap |
| `backend/app/services/workspace_service.py` | Workspace CRUD + persona assignment |
| `backend/app/services/activity_service.py` | ActivityLog write/query |
| `backend/app/routers/personas.py` | Persona API endpoints |
| `backend/app/routers/workspaces.py` | Workspace API endpoints |
| `backend/tests/test_models.py` | Model unit tests |
| `backend/tests/test_persona_api.py` | Persona API integration tests |
| `backend/tests/test_workspace_api.py` | Workspace API integration tests |
| `backend/tests/conftest.py` | Test fixtures (DB session, test user) |

### Modified Files

| File | Change |
|------|--------|
| `backend/app/models/__init__.py` | Add new model imports |
| `backend/app/models/chat.py` | Add persona_id, workspace_id FKs to ChatSession |
| `backend/app/models/agent_task.py` | Add requester/target persona, workspace, delegation fields |
| `backend/app/schemas/chat.py` | Add persona_id, workspace_id to ChatSessionCreate/Response |
| `backend/app/main.py` | Register new routers |
| `backend/alembic/env.py` | Import new models |
| `docker/postgres/init.sql` | Add new tables DDL |

---

## Task 1: Persona Model

**Files:**
- Create: `backend/app/models/persona.py`
- Create: `backend/tests/test_models.py`
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Create test fixtures**

```python
# backend/tests/conftest.py
import asyncio
from collections.abc import AsyncGenerator
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.base import Base


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def engine():
    from app.config import settings

    eng = create_async_engine(settings.DATABASE_URL, echo=False)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await eng.dispose()


@pytest_asyncio.fixture
async def db(engine) -> AsyncGenerator[AsyncSession, None]:
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def test_user(db: AsyncSession):
    from app.models.user import User

    user = User(
        id=uuid4(),
        email="test@stockpilot.dev",
        password_hash="hashed",
        name="Test User",
    )
    db.add(user)
    await db.flush()
    return user
```

- [ ] **Step 2: Write failing test for Persona model**

```python
# backend/tests/test_models.py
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
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_models.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.models.persona'`

- [ ] **Step 4: Implement Persona model**

```python
# backend/app/models/persona.py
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
    )  # "claude" | "vllm"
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
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_models.py -v`
Expected: PASS (2 tests)

- [ ] **Step 6: Commit**

```bash
git add backend/app/models/persona.py backend/tests/test_models.py backend/tests/conftest.py
git commit -m "feat: add Persona SQLAlchemy model with tests"
```

---

## Task 2: Workspace Model

**Files:**
- Create: `backend/app/models/workspace.py`
- Modify: `backend/tests/test_models.py`

- [ ] **Step 1: Write failing test for Workspace model**

```python
# Append to backend/tests/test_models.py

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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_models.py::test_create_workspace -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.models.workspace'`

- [ ] **Step 3: Implement Workspace model**

```python
# backend/app/models/workspace.py
from __future__ import annotations

from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    manager_persona_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("personas.id", ondelete="SET NULL"),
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
    manager = relationship(
        "Persona",
        foreign_keys=[manager_persona_id],
        uselist=False,
    )
    personas = relationship(
        "Persona",
        foreign_keys="[Persona.workspace_id]",
        back_populates="workspace",
    )
    chat_sessions = relationship("ChatSession", back_populates="workspace")

    __table_args__ = (
        Index("idx_workspaces_manager_persona_id", "manager_persona_id"),
    )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_models.py -v`
Expected: PASS (4 tests)

- [ ] **Step 5: Commit**

```bash
git add backend/app/models/workspace.py backend/tests/test_models.py
git commit -m "feat: add Workspace SQLAlchemy model with tests"
```

---

## Task 3: ActivityLog and CronJob Models

**Files:**
- Create: `backend/app/models/activity_log.py`
- Create: `backend/app/models/cron_job.py`
- Modify: `backend/tests/test_models.py`

- [ ] **Step 1: Write failing tests**

```python
# Append to backend/tests/test_models.py

@pytest.mark.asyncio
async def test_create_activity_log(db: AsyncSession):
    from app.models.activity_log import ActivityLog

    log = ActivityLog(
        action_type="message",
        summary="사용자가 뉴스 에이전트에게 메시지 전송",
        metadata={"content_preview": "반도체 뉴스 요약해줘"},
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_models.py::test_create_activity_log -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement ActivityLog model**

```python
# backend/app/models/activity_log.py
from __future__ import annotations

from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    session_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    persona_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("personas.id", ondelete="SET NULL"),
        nullable=True,
    )
    workspace_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="SET NULL"),
        nullable=True,
    )
    action_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )  # message | task_created | task_completed | cron_fired | error
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    metadata: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default="{}"
    )
    created_at: Mapped[str] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        Index("idx_activity_logs_created_at", "created_at"),
        Index("idx_activity_logs_persona_created", "persona_id", "created_at"),
        Index("idx_activity_logs_workspace_created", "workspace_id", "created_at"),
    )
```

- [ ] **Step 4: Implement CronJob and CronJobRun models**

```python
# backend/app/models/cron_job.py
from __future__ import annotations

from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, func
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
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_models.py -v`
Expected: PASS (7 tests)

- [ ] **Step 6: Commit**

```bash
git add backend/app/models/activity_log.py backend/app/models/cron_job.py backend/tests/test_models.py
git commit -m "feat: add ActivityLog, CronJob, CronJobRun models with tests"
```

---

## Task 4: Extend ChatSession and AgentTask Models

**Files:**
- Modify: `backend/app/models/chat.py`
- Modify: `backend/app/models/agent_task.py`
- Modify: `backend/tests/test_models.py`

- [ ] **Step 1: Write failing test for extended ChatSession**

```python
# Append to backend/tests/test_models.py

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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_models.py::test_chat_session_with_persona -v`
Expected: FAIL (ChatSession has no persona_id attribute)

- [ ] **Step 3: Add persona_id and workspace_id to ChatSession**

Add these fields to `backend/app/models/chat.py` in the `ChatSession` class, after the `stock_context` field:

```python
    persona_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("personas.id", ondelete="SET NULL"),
        nullable=True,
    )
    workspace_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="SET NULL"),
        nullable=True,
    )
```

Add relationships after existing ones:

```python
    persona = relationship("Persona", back_populates="chat_sessions")
    workspace = relationship("Workspace", back_populates="chat_sessions")
```

- [ ] **Step 4: Add delegation fields to AgentTask**

Add these fields to `backend/app/models/agent_task.py` in the `AgentTask` class, after the `chat_message_id` field:

```python
    requester_persona_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("personas.id", ondelete="SET NULL"),
        nullable=True,
    )
    target_persona_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("personas.id", ondelete="SET NULL"),
        nullable=True,
    )
    workspace_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="SET NULL"),
        nullable=True,
    )
    delegated_via: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )  # direct | manager | secretary
    parent_task_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_tasks.id", ondelete="SET NULL"),
        nullable=True,
    )
```

Add import for `String` if not already imported. Add to `__table_args__`:

```python
        Index("idx_agent_tasks_target_persona", "target_persona_id"),
        Index("idx_agent_tasks_workspace", "workspace_id"),
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_models.py -v`
Expected: PASS (9 tests)

- [ ] **Step 6: Commit**

```bash
git add backend/app/models/chat.py backend/app/models/agent_task.py backend/tests/test_models.py
git commit -m "feat: extend ChatSession and AgentTask with persona/workspace fields"
```

---

## Task 5: Update Model Registry and Alembic

**Files:**
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/alembic/env.py`
- Modify: `docker/postgres/init.sql`

- [ ] **Step 1: Update models/__init__.py**

Add these imports to `backend/app/models/__init__.py`:

```python
from app.models.activity_log import ActivityLog
from app.models.cron_job import CronJob, CronJobRun
from app.models.persona import Persona
from app.models.workspace import Workspace
```

Add to `__all__`:

```python
    "ActivityLog",
    "CronJob",
    "CronJobRun",
    "Persona",
    "Workspace",
```

- [ ] **Step 2: Update alembic/env.py**

Add these imports to `backend/alembic/env.py` alongside existing model imports:

```python
from app.models.persona import Persona  # noqa: F401
from app.models.workspace import Workspace  # noqa: F401
from app.models.activity_log import ActivityLog  # noqa: F401
from app.models.cron_job import CronJob, CronJobRun  # noqa: F401
```

- [ ] **Step 3: Add DDL to init.sql**

Append to `docker/postgres/init.sql` before any INSERT statements:

```sql
-- PERSONA SYSTEM

CREATE TYPE persona_type AS ENUM ('system_preset', 'user_custom');
CREATE TYPE persona_role AS ENUM ('secretary', 'manager', 'agent');
CREATE TYPE llm_provider_type AS ENUM ('claude', 'vllm');
CREATE TYPE cron_creator_type AS ENUM ('secretary', 'manager', 'agent', 'user');
CREATE TYPE delegation_type AS ENUM ('direct', 'manager', 'secretary');

CREATE TABLE personas (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            VARCHAR(100) NOT NULL UNIQUE,
    display_name    VARCHAR(200) NOT NULL,
    avatar          VARCHAR(500),
    system_prompt   TEXT NOT NULL,
    llm_provider    VARCHAR(20) NOT NULL,
    llm_model       VARCHAR(100) NOT NULL,
    persona_type    VARCHAR(20) NOT NULL DEFAULT 'user_custom',
    role            VARCHAR(20) NOT NULL DEFAULT 'agent',
    workspace_id    UUID REFERENCES workspaces(id) ON DELETE SET NULL,
    config          JSONB NOT NULL DEFAULT '{}',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_personas_workspace_id ON personas (workspace_id);
CREATE INDEX idx_personas_role ON personas (role);
CREATE INDEX idx_personas_persona_type ON personas (persona_type);

CREATE TABLE workspaces (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name                VARCHAR(100) NOT NULL UNIQUE,
    description         TEXT NOT NULL DEFAULT '',
    manager_persona_id  UUID REFERENCES personas(id) ON DELETE SET NULL,
    config              JSONB NOT NULL DEFAULT '{}',
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_workspaces_manager_persona_id ON workspaces (manager_persona_id);

CREATE TABLE activity_logs (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id      UUID REFERENCES chat_sessions(id) ON DELETE SET NULL,
    persona_id      UUID REFERENCES personas(id) ON DELETE SET NULL,
    workspace_id    UUID REFERENCES workspaces(id) ON DELETE SET NULL,
    action_type     VARCHAR(30) NOT NULL,
    summary         TEXT NOT NULL,
    metadata        JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_activity_logs_created_at ON activity_logs (created_at);
CREATE INDEX idx_activity_logs_persona_created ON activity_logs (persona_id, created_at);
CREATE INDEX idx_activity_logs_workspace_created ON activity_logs (workspace_id, created_at);

CREATE TABLE cron_jobs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name                VARCHAR(200) NOT NULL,
    description         TEXT NOT NULL DEFAULT '',
    creator_type        VARCHAR(20) NOT NULL,
    creator_persona_id  UUID REFERENCES personas(id) ON DELETE SET NULL,
    target_persona_id   UUID NOT NULL REFERENCES personas(id) ON DELETE CASCADE,
    workspace_id        UUID REFERENCES workspaces(id) ON DELETE SET NULL,
    cron_expression     VARCHAR(100) NOT NULL,
    task_template       JSONB NOT NULL,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    last_run_at         TIMESTAMPTZ,
    next_run_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_cron_jobs_target_persona ON cron_jobs (target_persona_id);
CREATE INDEX idx_cron_jobs_workspace ON cron_jobs (workspace_id);
CREATE INDEX idx_cron_jobs_is_active ON cron_jobs (is_active);

CREATE TABLE cron_job_runs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cron_job_id         UUID NOT NULL REFERENCES cron_jobs(id) ON DELETE CASCADE,
    status              VARCHAR(20) NOT NULL DEFAULT 'queued',
    result_summary      TEXT,
    output_session_id   UUID REFERENCES chat_sessions(id) ON DELETE SET NULL,
    output_report_id    UUID REFERENCES reports(id) ON DELETE SET NULL,
    duration_ms         INTEGER,
    error_message       TEXT,
    started_at          TIMESTAMPTZ,
    completed_at        TIMESTAMPTZ
);

CREATE INDEX idx_cron_job_runs_job_started ON cron_job_runs (cron_job_id, started_at);
CREATE INDEX idx_cron_job_runs_status ON cron_job_runs (status);

-- Extend chat_sessions
ALTER TABLE chat_sessions ADD COLUMN persona_id UUID REFERENCES personas(id) ON DELETE SET NULL;
ALTER TABLE chat_sessions ADD COLUMN workspace_id UUID REFERENCES workspaces(id) ON DELETE SET NULL;

-- Extend agent_tasks
ALTER TABLE agent_tasks ADD COLUMN requester_persona_id UUID REFERENCES personas(id) ON DELETE SET NULL;
ALTER TABLE agent_tasks ADD COLUMN target_persona_id UUID REFERENCES personas(id) ON DELETE SET NULL;
ALTER TABLE agent_tasks ADD COLUMN workspace_id UUID REFERENCES workspaces(id) ON DELETE SET NULL;
ALTER TABLE agent_tasks ADD COLUMN delegated_via VARCHAR(20);
ALTER TABLE agent_tasks ADD COLUMN parent_task_id UUID REFERENCES agent_tasks(id) ON DELETE SET NULL;
CREATE INDEX idx_agent_tasks_target_persona ON agent_tasks (target_persona_id);
CREATE INDEX idx_agent_tasks_workspace ON agent_tasks (workspace_id);
```

Note: `personas` references `workspaces` and vice versa. In the DDL, create `personas` first without the FK, then `workspaces`, then `ALTER TABLE personas ADD CONSTRAINT ... FOREIGN KEY (workspace_id) REFERENCES workspaces(id)`. Adjust the DDL order accordingly:

Replace the `personas` table creation to remove the FK inline:

```sql
CREATE TABLE personas (
    -- ... same fields but workspace_id without REFERENCES ...
    workspace_id    UUID,
    -- ...
);

-- After workspaces table:
ALTER TABLE personas ADD CONSTRAINT fk_personas_workspace
    FOREIGN KEY (workspace_id) REFERENCES workspaces(id) ON DELETE SET NULL;
```

- [ ] **Step 4: Verify imports work**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -c "from app.models import Persona, Workspace, ActivityLog, CronJob, CronJobRun; print('All models imported OK')" `
Expected: `All models imported OK`

- [ ] **Step 5: Commit**

```bash
git add backend/app/models/__init__.py backend/alembic/env.py docker/postgres/init.sql
git commit -m "feat: register new models in __init__, alembic, and init.sql"
```

---

## Task 6: Persona Schemas

**Files:**
- Create: `backend/app/schemas/persona.py`

- [ ] **Step 1: Create Persona schemas**

```python
# backend/app/schemas/persona.py
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class PersonaCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100, pattern=r"^[a-z0-9\-]+$")
    display_name: str = Field(min_length=1, max_length=200)
    avatar: str | None = None
    system_prompt: str = Field(min_length=1)
    llm_provider: str = Field(pattern=r"^(claude|vllm)$")
    llm_model: str = Field(min_length=1, max_length=100)
    persona_type: str = Field(default="user_custom", pattern=r"^(system_preset|user_custom)$")
    role: str = Field(default="agent", pattern=r"^(secretary|manager|agent)$")
    workspace_id: UUID | None = None
    config: dict = Field(default_factory=dict)


class PersonaUpdate(BaseModel):
    display_name: str | None = Field(None, min_length=1, max_length=200)
    avatar: str | None = None
    system_prompt: str | None = Field(None, min_length=1)
    llm_provider: str | None = Field(None, pattern=r"^(claude|vllm)$")
    llm_model: str | None = Field(None, min_length=1, max_length=100)
    config: dict | None = None
    is_active: bool | None = None


class PersonaModelUpdate(BaseModel):
    llm_provider: str = Field(pattern=r"^(claude|vllm)$")
    llm_model: str = Field(min_length=1, max_length=100)


class PersonaResponse(BaseModel):
    id: UUID
    name: str
    display_name: str
    avatar: str | None
    system_prompt: str
    llm_provider: str
    llm_model: str
    persona_type: str
    role: str
    workspace_id: UUID | None
    config: dict
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PersonaStatusResponse(BaseModel):
    persona_id: UUID
    status: str  # idle | working | waiting | error
    task_summary: str | None = None
```

- [ ] **Step 2: Verify schema validation**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -c "
from app.schemas.persona import PersonaCreate, PersonaResponse
p = PersonaCreate(name='test-agent', display_name='Test', system_prompt='You are a test.', llm_provider='claude', llm_model='claude-sonnet-4-20250514')
print(f'Create OK: {p.name}, role={p.role}')
try:
    PersonaCreate(name='INVALID NAME', display_name='Test', system_prompt='p', llm_provider='claude', llm_model='m')
except Exception as e:
    print(f'Validation OK: {type(e).__name__}')
"`
Expected: `Create OK: test-agent, role=agent` and `Validation OK: ValidationError`

- [ ] **Step 3: Commit**

```bash
git add backend/app/schemas/persona.py
git commit -m "feat: add Persona Pydantic schemas"
```

---

## Task 7: Workspace and CronJob Schemas

**Files:**
- Create: `backend/app/schemas/workspace.py`
- Create: `backend/app/schemas/cron_job.py`
- Modify: `backend/app/schemas/chat.py`

- [ ] **Step 1: Create Workspace schemas**

```python
# backend/app/schemas/workspace.py
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.persona import PersonaResponse


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100, pattern=r"^[a-z0-9\-]+$")
    description: str = Field(default="")
    config: dict = Field(default_factory=dict)


class WorkspaceUpdate(BaseModel):
    description: str | None = None
    config: dict | None = None
    is_active: bool | None = None


class WorkspaceResponse(BaseModel):
    id: UUID
    name: str
    description: str
    manager_persona_id: UUID | None
    config: dict
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WorkspaceDetailResponse(WorkspaceResponse):
    manager: PersonaResponse | None = None
    personas: list[PersonaResponse] = []
```

- [ ] **Step 2: Create CronJob schemas**

```python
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
```

- [ ] **Step 3: Extend ChatSession schemas**

Add `persona_id` and `workspace_id` to `backend/app/schemas/chat.py`:

In `ChatSessionCreate`, add:

```python
    persona_id: UUID | None = None
    workspace_id: UUID | None = None
```

In `ChatSessionResponse`, add:

```python
    persona_id: UUID | None = None
    workspace_id: UUID | None = None
```

- [ ] **Step 4: Verify schemas import**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -c "
from app.schemas.workspace import WorkspaceCreate, WorkspaceResponse, WorkspaceDetailResponse
from app.schemas.cron_job import CronJobCreate, CronJobResponse, CronJobRunResponse
from app.schemas.chat import ChatSessionCreate
ws = WorkspaceCreate(name='test-ws')
print(f'Workspace OK: {ws.name}')
cs = ChatSessionCreate(persona_id=None)
print(f'ChatSession OK: persona_id={cs.persona_id}')
"`
Expected: `Workspace OK: test-ws` and `ChatSession OK: persona_id=None`

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/workspace.py backend/app/schemas/cron_job.py backend/app/schemas/chat.py
git commit -m "feat: add Workspace, CronJob schemas and extend ChatSession schema"
```

---

## Task 8: Persona Service

**Files:**
- Create: `backend/app/services/persona_service.py`
- Create: `backend/tests/test_persona_api.py`

- [ ] **Step 1: Write failing test for persona CRUD**

```python
# backend/tests/test_persona_api.py
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.persona import Persona
from app.schemas.persona import PersonaCreate, PersonaUpdate, PersonaModelUpdate
from app.services.persona_service import PersonaService


@pytest.mark.asyncio
async def test_create_persona_service(db: AsyncSession):
    service = PersonaService(db)
    body = PersonaCreate(
        name="svc-test-agent",
        display_name="서비스 테스트",
        system_prompt="You are a test agent.",
        llm_provider="claude",
        llm_model="claude-sonnet-4-20250514",
    )
    result = await service.create(body)

    assert result.name == "svc-test-agent"
    assert result.role == "agent"
    assert result.persona_type == "user_custom"
    assert result.is_active is True


@pytest.mark.asyncio
async def test_list_personas_service(db: AsyncSession):
    service = PersonaService(db)
    for i in range(3):
        body = PersonaCreate(
            name=f"list-test-{i}",
            display_name=f"List Test {i}",
            system_prompt="prompt",
            llm_provider="vllm",
            llm_model="EXAONE-3.5",
        )
        await service.create(body)

    results = await service.list_all()
    names = {p.name for p in results}
    assert "list-test-0" in names
    assert "list-test-1" in names
    assert "list-test-2" in names


@pytest.mark.asyncio
async def test_update_persona_service(db: AsyncSession):
    service = PersonaService(db)
    body = PersonaCreate(
        name="update-test",
        display_name="Before",
        system_prompt="old prompt",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
    )
    persona = await service.create(body)

    updated = await service.update(persona.id, PersonaUpdate(display_name="After"))
    assert updated.display_name == "After"
    assert updated.system_prompt == "old prompt"


@pytest.mark.asyncio
async def test_hotswap_model_service(db: AsyncSession):
    service = PersonaService(db)
    body = PersonaCreate(
        name="hotswap-test",
        display_name="Hotswap",
        system_prompt="prompt",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
    )
    persona = await service.create(body)

    updated = await service.update_model(
        persona.id, PersonaModelUpdate(llm_provider="claude", llm_model="claude-opus-4-20250801")
    )
    assert updated.llm_provider == "claude"
    assert updated.llm_model == "claude-opus-4-20250801"


@pytest.mark.asyncio
async def test_delete_persona_service(db: AsyncSession):
    service = PersonaService(db)
    body = PersonaCreate(
        name="delete-test",
        display_name="Delete Me",
        system_prompt="prompt",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
    )
    persona = await service.create(body)
    await service.delete(persona.id)

    result = await db.execute(select(Persona).where(Persona.id == persona.id))
    assert result.scalar_one_or_none() is None


@pytest.mark.asyncio
async def test_delete_system_preset_fails(db: AsyncSession):
    service = PersonaService(db)
    body = PersonaCreate(
        name="preset-no-delete",
        display_name="Preset",
        system_prompt="prompt",
        llm_provider="claude",
        llm_model="claude-sonnet-4-20250514",
        persona_type="system_preset",
    )
    persona = await service.create(body)

    from app.core.exceptions import ForbiddenError

    with pytest.raises(ForbiddenError):
        await service.delete(persona.id)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_persona_api.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.services.persona_service'`

- [ ] **Step 3: Implement PersonaService**

```python
# backend/app/services/persona_service.py
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.persona import Persona
from app.schemas.persona import (
    PersonaCreate,
    PersonaModelUpdate,
    PersonaResponse,
    PersonaUpdate,
)


class PersonaService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, body: PersonaCreate) -> PersonaResponse:
        persona = Persona(
            name=body.name,
            display_name=body.display_name,
            avatar=body.avatar,
            system_prompt=body.system_prompt,
            llm_provider=body.llm_provider,
            llm_model=body.llm_model,
            persona_type=body.persona_type,
            role=body.role,
            workspace_id=body.workspace_id,
            config=body.config,
        )
        self.db.add(persona)
        await self.db.flush()
        await self.db.refresh(persona)
        return PersonaResponse.model_validate(persona)

    async def get(self, persona_id: UUID) -> PersonaResponse:
        persona = await self._get_or_raise(persona_id)
        return PersonaResponse.model_validate(persona)

    async def list_all(
        self,
        role: str | None = None,
        workspace_id: UUID | None = None,
        persona_type: str | None = None,
    ) -> list[PersonaResponse]:
        stmt = select(Persona).where(Persona.is_active.is_(True))
        if role:
            stmt = stmt.where(Persona.role == role)
        if workspace_id:
            stmt = stmt.where(Persona.workspace_id == workspace_id)
        if persona_type:
            stmt = stmt.where(Persona.persona_type == persona_type)
        stmt = stmt.order_by(Persona.created_at)

        result = await self.db.execute(stmt)
        personas = result.scalars().all()
        return [PersonaResponse.model_validate(p) for p in personas]

    async def update(self, persona_id: UUID, body: PersonaUpdate) -> PersonaResponse:
        persona = await self._get_or_raise(persona_id)
        update_data = body.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(persona, field, value)
        await self.db.flush()
        await self.db.refresh(persona)
        return PersonaResponse.model_validate(persona)

    async def update_model(
        self, persona_id: UUID, body: PersonaModelUpdate
    ) -> PersonaResponse:
        persona = await self._get_or_raise(persona_id)
        persona.llm_provider = body.llm_provider
        persona.llm_model = body.llm_model
        await self.db.flush()
        await self.db.refresh(persona)
        return PersonaResponse.model_validate(persona)

    async def delete(self, persona_id: UUID) -> None:
        persona = await self._get_or_raise(persona_id)
        if persona.persona_type == "system_preset":
            raise ForbiddenError("Cannot delete system preset personas")
        await self.db.delete(persona)
        await self.db.flush()

    async def _get_or_raise(self, persona_id: UUID) -> Persona:
        result = await self.db.execute(
            select(Persona).where(Persona.id == persona_id)
        )
        persona = result.scalar_one_or_none()
        if persona is None:
            raise NotFoundError(f"Persona {persona_id} not found")
        return persona
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_persona_api.py -v`
Expected: PASS (6 tests)

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/persona_service.py backend/tests/test_persona_api.py
git commit -m "feat: add PersonaService with CRUD and model hotswap"
```

---

## Task 9: Workspace Service

**Files:**
- Create: `backend/app/services/workspace_service.py`
- Create: `backend/tests/test_workspace_api.py`

- [ ] **Step 1: Write failing test for workspace CRUD**

```python
# backend/tests/test_workspace_api.py
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.persona import PersonaCreate
from app.schemas.workspace import WorkspaceCreate, WorkspaceUpdate
from app.services.persona_service import PersonaService
from app.services.workspace_service import WorkspaceService


@pytest.mark.asyncio
async def test_create_workspace_with_manager(db: AsyncSession):
    persona_svc = PersonaService(db)
    manager = await persona_svc.create(PersonaCreate(
        name="ws-svc-manager",
        display_name="매니저",
        system_prompt="You manage research.",
        llm_provider="claude",
        llm_model="claude-sonnet-4-20250514",
        role="manager",
    ))

    ws_svc = WorkspaceService(db)
    ws = await ws_svc.create(
        WorkspaceCreate(name="ws-svc-test", description="테스트"),
        manager_persona_id=manager.id,
    )

    assert ws.name == "ws-svc-test"
    assert ws.manager_persona_id == manager.id


@pytest.mark.asyncio
async def test_add_persona_to_workspace(db: AsyncSession):
    persona_svc = PersonaService(db)
    manager = await persona_svc.create(PersonaCreate(
        name="ws-add-manager",
        display_name="매니저",
        system_prompt="prompt",
        llm_provider="claude",
        llm_model="claude-sonnet-4-20250514",
        role="manager",
    ))

    ws_svc = WorkspaceService(db)
    ws = await ws_svc.create(
        WorkspaceCreate(name="ws-add-test"),
        manager_persona_id=manager.id,
    )

    agent = await persona_svc.create(PersonaCreate(
        name="ws-add-agent",
        display_name="에이전트",
        system_prompt="prompt",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
    ))

    await ws_svc.add_persona(ws.id, agent.id)

    detail = await ws_svc.get_detail(ws.id)
    persona_names = {p.name for p in detail.personas}
    assert "ws-add-manager" in persona_names
    assert "ws-add-agent" in persona_names


@pytest.mark.asyncio
async def test_remove_persona_from_workspace(db: AsyncSession):
    persona_svc = PersonaService(db)
    manager = await persona_svc.create(PersonaCreate(
        name="ws-rm-manager",
        display_name="매니저",
        system_prompt="prompt",
        llm_provider="claude",
        llm_model="claude-sonnet-4-20250514",
        role="manager",
    ))

    ws_svc = WorkspaceService(db)
    ws = await ws_svc.create(
        WorkspaceCreate(name="ws-rm-test"),
        manager_persona_id=manager.id,
    )

    agent = await persona_svc.create(PersonaCreate(
        name="ws-rm-agent",
        display_name="에이전트",
        system_prompt="prompt",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
    ))

    await ws_svc.add_persona(ws.id, agent.id)
    await ws_svc.remove_persona(ws.id, agent.id)

    detail = await ws_svc.get_detail(ws.id)
    persona_names = {p.name for p in detail.personas}
    assert "ws-rm-agent" not in persona_names


@pytest.mark.asyncio
async def test_update_workspace(db: AsyncSession):
    persona_svc = PersonaService(db)
    manager = await persona_svc.create(PersonaCreate(
        name="ws-up-manager",
        display_name="매니저",
        system_prompt="prompt",
        llm_provider="claude",
        llm_model="claude-sonnet-4-20250514",
        role="manager",
    ))

    ws_svc = WorkspaceService(db)
    ws = await ws_svc.create(
        WorkspaceCreate(name="ws-up-test", description="before"),
        manager_persona_id=manager.id,
    )

    updated = await ws_svc.update(ws.id, WorkspaceUpdate(description="after"))
    assert updated.description == "after"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_workspace_api.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement WorkspaceService**

```python
# backend/app/services/workspace_service.py
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.models.persona import Persona
from app.models.workspace import Workspace
from app.schemas.persona import PersonaResponse
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceDetailResponse,
    WorkspaceResponse,
    WorkspaceUpdate,
)


class WorkspaceService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        body: WorkspaceCreate,
        manager_persona_id: UUID | None = None,
    ) -> WorkspaceResponse:
        ws = Workspace(
            name=body.name,
            description=body.description,
            manager_persona_id=manager_persona_id,
            config=body.config,
        )
        self.db.add(ws)
        await self.db.flush()

        # Link manager to this workspace
        if manager_persona_id:
            result = await self.db.execute(
                select(Persona).where(Persona.id == manager_persona_id)
            )
            manager = result.scalar_one_or_none()
            if manager:
                manager.workspace_id = ws.id
                await self.db.flush()

        await self.db.refresh(ws)
        return WorkspaceResponse.model_validate(ws)

    async def get(self, workspace_id: UUID) -> WorkspaceResponse:
        ws = await self._get_or_raise(workspace_id)
        return WorkspaceResponse.model_validate(ws)

    async def get_detail(self, workspace_id: UUID) -> WorkspaceDetailResponse:
        result = await self.db.execute(
            select(Workspace)
            .where(Workspace.id == workspace_id)
            .options(
                selectinload(Workspace.manager),
                selectinload(Workspace.personas),
            )
        )
        ws = result.scalar_one_or_none()
        if ws is None:
            raise NotFoundError(f"Workspace {workspace_id} not found")

        return WorkspaceDetailResponse(
            **WorkspaceResponse.model_validate(ws).model_dump(),
            manager=PersonaResponse.model_validate(ws.manager) if ws.manager else None,
            personas=[PersonaResponse.model_validate(p) for p in ws.personas],
        )

    async def list_all(self) -> list[WorkspaceResponse]:
        result = await self.db.execute(
            select(Workspace)
            .where(Workspace.is_active.is_(True))
            .order_by(Workspace.created_at)
        )
        workspaces = result.scalars().all()
        return [WorkspaceResponse.model_validate(ws) for ws in workspaces]

    async def update(
        self, workspace_id: UUID, body: WorkspaceUpdate
    ) -> WorkspaceResponse:
        ws = await self._get_or_raise(workspace_id)
        update_data = body.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(ws, field, value)
        await self.db.flush()
        await self.db.refresh(ws)
        return WorkspaceResponse.model_validate(ws)

    async def delete(self, workspace_id: UUID) -> None:
        ws = await self._get_or_raise(workspace_id)
        await self.db.delete(ws)
        await self.db.flush()

    async def add_persona(self, workspace_id: UUID, persona_id: UUID) -> None:
        await self._get_or_raise(workspace_id)
        result = await self.db.execute(
            select(Persona).where(Persona.id == persona_id)
        )
        persona = result.scalar_one_or_none()
        if persona is None:
            raise NotFoundError(f"Persona {persona_id} not found")
        persona.workspace_id = workspace_id
        await self.db.flush()

    async def remove_persona(self, workspace_id: UUID, persona_id: UUID) -> None:
        await self._get_or_raise(workspace_id)
        result = await self.db.execute(
            select(Persona).where(
                Persona.id == persona_id, Persona.workspace_id == workspace_id
            )
        )
        persona = result.scalar_one_or_none()
        if persona is None:
            raise NotFoundError(f"Persona {persona_id} not in workspace {workspace_id}")
        persona.workspace_id = None
        await self.db.flush()

    async def _get_or_raise(self, workspace_id: UUID) -> Workspace:
        result = await self.db.execute(
            select(Workspace).where(Workspace.id == workspace_id)
        )
        ws = result.scalar_one_or_none()
        if ws is None:
            raise NotFoundError(f"Workspace {workspace_id} not found")
        return ws
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/test_workspace_api.py -v`
Expected: PASS (4 tests)

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/workspace_service.py backend/tests/test_workspace_api.py
git commit -m "feat: add WorkspaceService with CRUD and persona management"
```

---

## Task 10: ActivityLog Service

**Files:**
- Create: `backend/app/services/activity_service.py`

- [ ] **Step 1: Implement ActivityService**

```python
# backend/app/services/activity_service.py
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity_log import ActivityLog


class ActivityService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def log(
        self,
        action_type: str,
        summary: str,
        session_id: UUID | None = None,
        persona_id: UUID | None = None,
        workspace_id: UUID | None = None,
        metadata: dict | None = None,
    ) -> None:
        entry = ActivityLog(
            session_id=session_id,
            persona_id=persona_id,
            workspace_id=workspace_id,
            action_type=action_type,
            summary=summary,
            metadata=metadata or {},
        )
        self.db.add(entry)
        await self.db.flush()

    async def query(
        self,
        workspace_id: UUID | None = None,
        persona_id: UUID | None = None,
        since: datetime | None = None,
        limit: int = 50,
    ) -> list[ActivityLog]:
        stmt = select(ActivityLog)
        if workspace_id:
            stmt = stmt.where(ActivityLog.workspace_id == workspace_id)
        if persona_id:
            stmt = stmt.where(ActivityLog.persona_id == persona_id)
        if since:
            stmt = stmt.where(ActivityLog.created_at >= since)
        stmt = stmt.order_by(ActivityLog.created_at.desc()).limit(limit)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())
```

- [ ] **Step 2: Verify import**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -c "from app.services.activity_service import ActivityService; print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/app/services/activity_service.py
git commit -m "feat: add ActivityService for logging and querying"
```

---

## Task 11: Persona Router

**Files:**
- Create: `backend/app/routers/personas.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Implement Persona router**

```python
# backend/app/routers/personas.py
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.persona import (
    PersonaCreate,
    PersonaModelUpdate,
    PersonaResponse,
    PersonaUpdate,
)

router = APIRouter(prefix="/personas", tags=["personas"])


@router.get("", response_model=list[PersonaResponse])
async def list_personas(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    role: str | None = Query(None),
    workspace_id: UUID | None = Query(None),
    persona_type: str | None = Query(None),
) -> list[PersonaResponse]:
    from app.services.persona_service import PersonaService

    return await PersonaService(db).list_all(
        role=role, workspace_id=workspace_id, persona_type=persona_type
    )


@router.post("", response_model=PersonaResponse, status_code=201)
async def create_persona(
    body: PersonaCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> PersonaResponse:
    from app.services.persona_service import PersonaService

    return await PersonaService(db).create(body)


@router.get("/{persona_id}", response_model=PersonaResponse)
async def get_persona(
    persona_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> PersonaResponse:
    from app.services.persona_service import PersonaService

    return await PersonaService(db).get(persona_id)


@router.patch("/{persona_id}", response_model=PersonaResponse)
async def update_persona(
    persona_id: UUID,
    body: PersonaUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> PersonaResponse:
    from app.services.persona_service import PersonaService

    return await PersonaService(db).update(persona_id, body)


@router.delete("/{persona_id}", status_code=204)
async def delete_persona(
    persona_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    from app.services.persona_service import PersonaService

    await PersonaService(db).delete(persona_id)


@router.patch("/{persona_id}/model", response_model=PersonaResponse)
async def update_persona_model(
    persona_id: UUID,
    body: PersonaModelUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> PersonaResponse:
    from app.services.persona_service import PersonaService

    return await PersonaService(db).update_model(persona_id, body)
```

- [ ] **Step 2: Register router in main.py**

Add this import and registration in `backend/app/main.py` alongside existing routers:

```python
from app.routers import personas
```

```python
    app.include_router(personas.router, prefix=api_prefix)
```

- [ ] **Step 3: Verify router loads**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -c "from app.main import app; routes = [r.path for r in app.routes]; print([r for r in routes if 'persona' in r])"`
Expected: List containing `/api/v1/personas` paths

- [ ] **Step 4: Commit**

```bash
git add backend/app/routers/personas.py backend/app/main.py
git commit -m "feat: add Persona API router with CRUD endpoints"
```

---

## Task 12: Workspace Router

**Files:**
- Create: `backend/app/routers/workspaces.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Implement Workspace router**

```python
# backend/app/routers/workspaces.py
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceDetailResponse,
    WorkspaceResponse,
    WorkspaceUpdate,
)

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("", response_model=list[WorkspaceResponse])
async def list_workspaces(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[WorkspaceResponse]:
    from app.services.workspace_service import WorkspaceService

    return await WorkspaceService(db).list_all()


@router.post("", response_model=WorkspaceResponse, status_code=201)
async def create_workspace(
    body: WorkspaceCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    manager_persona_id: UUID | None = None,
) -> WorkspaceResponse:
    from app.services.workspace_service import WorkspaceService

    return await WorkspaceService(db).create(body, manager_persona_id=manager_persona_id)


@router.get("/{workspace_id}", response_model=WorkspaceDetailResponse)
async def get_workspace(
    workspace_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> WorkspaceDetailResponse:
    from app.services.workspace_service import WorkspaceService

    return await WorkspaceService(db).get_detail(workspace_id)


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
async def update_workspace(
    workspace_id: UUID,
    body: WorkspaceUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> WorkspaceResponse:
    from app.services.workspace_service import WorkspaceService

    return await WorkspaceService(db).update(workspace_id, body)


@router.delete("/{workspace_id}", status_code=204)
async def delete_workspace(
    workspace_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    from app.services.workspace_service import WorkspaceService

    await WorkspaceService(db).delete(workspace_id)


@router.post("/{workspace_id}/personas", status_code=204)
async def add_persona_to_workspace(
    workspace_id: UUID,
    persona_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    from app.services.workspace_service import WorkspaceService

    await WorkspaceService(db).add_persona(workspace_id, persona_id)


@router.delete("/{workspace_id}/personas/{persona_id}", status_code=204)
async def remove_persona_from_workspace(
    workspace_id: UUID,
    persona_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    from app.services.workspace_service import WorkspaceService

    await WorkspaceService(db).remove_persona(workspace_id, persona_id)
```

- [ ] **Step 2: Register router in main.py**

Add to `backend/app/main.py`:

```python
from app.routers import workspaces
```

```python
    app.include_router(workspaces.router, prefix=api_prefix)
```

- [ ] **Step 3: Verify router loads**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -c "from app.main import app; routes = [r.path for r in app.routes]; print([r for r in routes if 'workspace' in r])"`
Expected: List containing `/api/v1/workspaces` paths

- [ ] **Step 4: Commit**

```bash
git add backend/app/routers/workspaces.py backend/app/main.py
git commit -m "feat: add Workspace API router with CRUD and persona management"
```

---

## Task 13: Final Integration Verification

**Files:** None (verification only)

- [ ] **Step 1: Run all tests**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -m pytest tests/ -v`
Expected: All tests PASS

- [ ] **Step 2: Verify all imports**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && python -c "
from app.models import Persona, Workspace, ActivityLog, CronJob, CronJobRun
from app.schemas.persona import PersonaCreate, PersonaResponse, PersonaUpdate, PersonaModelUpdate
from app.schemas.workspace import WorkspaceCreate, WorkspaceResponse, WorkspaceDetailResponse
from app.schemas.cron_job import CronJobCreate, CronJobResponse, CronJobRunResponse
from app.services.persona_service import PersonaService
from app.services.workspace_service import WorkspaceService
from app.services.activity_service import ActivityService
from app.main import app
print('All Phase 1 imports OK')
print(f'Routes: {len([r for r in app.routes])} total')
"`
Expected: `All Phase 1 imports OK` with route count

- [ ] **Step 3: Verify app starts**

Run: `cd /Users/ac01-kkhong/Desktop/personal/stockpilot/backend && timeout 5 python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 2>&1 | head -5`
Expected: Uvicorn startup messages without import errors

- [ ] **Step 4: Commit any remaining changes**

```bash
git add -A && git status
```

If there are uncommitted changes:

```bash
git commit -m "feat: complete Phase 1 - DB models, schemas, services, and API routes"
```
