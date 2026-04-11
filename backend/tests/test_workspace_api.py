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
