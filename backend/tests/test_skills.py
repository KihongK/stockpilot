import pytest
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_create_skill(db: AsyncSession, test_user):
    from app.services.skill_service import SkillService
    from app.schemas.skill import SkillCreate

    service = SkillService(db)
    body = SkillCreate(
        name="test-skill",
        agent_types=["financial"],
        body="## Instructions\nDo something.",
        frontmatter={"description": "A test skill", "required_tools": []},
    )
    result = await service.create_skill(test_user.id, body)

    assert result.id is not None
    assert result.name == "test-skill"
    assert result.source == "custom"
    assert result.agent_types == ["financial"]
    assert result.owner_user_id == test_user.id
    assert result.version == 1


@pytest.mark.asyncio
async def test_list_skills_returns_owned(db: AsyncSession, test_user):
    from app.services.skill_service import SkillService
    from app.schemas.skill import SkillCreate

    service = SkillService(db)
    await service.create_skill(test_user.id, SkillCreate(name="skill-list-test", agent_types=[]))
    results = await service.list_skills(test_user.id)

    names = [r.name for r in results]
    assert "skill-list-test" in names


@pytest.mark.asyncio
async def test_update_skill(db: AsyncSession, test_user):
    from app.services.skill_service import SkillService
    from app.schemas.skill import SkillCreate, SkillUpdate

    service = SkillService(db)
    skill = await service.create_skill(
        test_user.id, SkillCreate(name="skill-update-test", agent_types=[])
    )
    updated = await service.update_skill(skill.id, test_user.id, SkillUpdate(body="Updated body"))

    assert updated.body == "Updated body"
    assert updated.version == 2


@pytest.mark.asyncio
async def test_update_skill_forbidden(db: AsyncSession, test_user):
    from uuid import uuid4
    from app.core.exceptions import ForbiddenError
    from app.services.skill_service import SkillService
    from app.schemas.skill import SkillCreate, SkillUpdate

    service = SkillService(db)
    skill = await service.create_skill(
        test_user.id, SkillCreate(name="skill-forbidden-test", agent_types=[])
    )
    other_user_id = uuid4()
    with pytest.raises(ForbiddenError):
        await service.update_skill(skill.id, other_user_id, SkillUpdate(body="hacked"))


@pytest.mark.asyncio
async def test_delete_skill(db: AsyncSession, test_user):
    from app.core.exceptions import NotFoundError
    from app.services.skill_service import SkillService
    from app.schemas.skill import SkillCreate

    service = SkillService(db)
    skill = await service.create_skill(
        test_user.id, SkillCreate(name="skill-delete-test", agent_types=[])
    )
    await service.delete_skill(skill.id, test_user.id)

    with pytest.raises(NotFoundError):
        await service.get_skill(skill.id)


@pytest.mark.asyncio
async def test_upsert_binding(db: AsyncSession, test_user):
    from app.services.skill_service import SkillService

    service = SkillService(db)
    binding = await service.upsert_binding(test_user.id, "financial", "analyze-per-trend", True)

    assert binding.agent_name == "financial"
    assert binding.skill_name == "analyze-per-trend"
    assert binding.enabled is True

    # Update existing binding
    updated = await service.upsert_binding(test_user.id, "financial", "analyze-per-trend", False)
    assert updated.enabled is False
    assert updated.id == binding.id


@pytest.mark.asyncio
async def test_get_bindings(db: AsyncSession, test_user):
    from app.services.skill_service import SkillService

    service = SkillService(db)
    await service.upsert_binding(test_user.id, "news", "classify-sentiment", True)
    await service.upsert_binding(test_user.id, "news", "summarize-news-batch", False)

    bindings = await service.get_bindings(test_user.id, "news")
    skill_names = [b.skill_name for b in bindings]
    assert "classify-sentiment" in skill_names
    assert "summarize-news-batch" in skill_names
