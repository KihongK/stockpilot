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
        llm_provider="openai",
        llm_model="gpt-5",
    )
    result = await service.create(body)

    assert result.name == "svc-test-agent"
    assert result.llm_provider == "openai"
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
            llm_provider="local",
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
        llm_provider="local",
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
        llm_provider="local",
        llm_model="EXAONE-3.5",
    )
    persona = await service.create(body)

    updated = await service.update_model(
        persona.id, PersonaModelUpdate(llm_provider="claude", llm_model="claude-opus-4-20250801")
    )
    assert updated.llm_provider == "claude"
    assert updated.llm_model == "claude-opus-4-20250801"


@pytest.mark.asyncio
async def test_persona_provider_aliases_normalize_to_openai_and_local(db: AsyncSession):
    service = PersonaService(db)
    openai_persona = await service.create(
        PersonaCreate(
            name="alias-openai",
            display_name="Alias OpenAI",
            system_prompt="prompt",
            llm_provider="codex",
            llm_model="gpt-5",
        )
    )
    local_persona = await service.create(
        PersonaCreate(
            name="alias-local",
            display_name="Alias Local",
            system_prompt="prompt",
            llm_provider="vllm",
            llm_model="EXAONE-3.5",
        )
    )

    assert openai_persona.llm_provider == "openai"
    assert local_persona.llm_provider == "local"


@pytest.mark.asyncio
async def test_delete_persona_service(db: AsyncSession):
    service = PersonaService(db)
    body = PersonaCreate(
        name="delete-test",
        display_name="Delete Me",
        system_prompt="prompt",
        llm_provider="local",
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
