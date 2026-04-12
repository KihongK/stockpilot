from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.agent_skill_binding import AgentSkillBinding
from app.models.skill import CustomSkillRevision, Skill
from app.schemas.skill import SkillCreate, SkillResponse, SkillUpdate, AgentSkillBindingResponse


class SkillService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_skills(self, user_id: UUID) -> list[SkillResponse]:
        """Return system skills plus custom skills owned by this user."""
        result = await self.db.execute(
            select(Skill).where(
                (Skill.source == "system") | (Skill.owner_user_id == user_id)
            ).order_by(Skill.source.desc(), Skill.name)
        )
        return [SkillResponse.model_validate(s) for s in result.scalars().all()]

    async def get_skill(self, skill_id: UUID) -> SkillResponse:
        skill = await self._get_or_raise(skill_id)
        return SkillResponse.model_validate(skill)

    async def create_skill(self, user_id: UUID, body: SkillCreate) -> SkillResponse:
        """Create a custom skill owned by this user."""
        skill = Skill(
            name=body.name,
            source="custom",
            agent_types=body.agent_types,
            body=body.body,
            frontmatter=body.frontmatter,
            owner_user_id=user_id,
            version=1,
        )
        self.db.add(skill)
        await self.db.flush()
        # Create initial revision
        revision = CustomSkillRevision(
            skill_id=skill.id,
            body=body.body,
            frontmatter=body.frontmatter,
            created_by_user_id=user_id,
        )
        self.db.add(revision)
        await self.db.flush()
        await self.db.refresh(skill)
        return SkillResponse.model_validate(skill)

    async def update_skill(self, skill_id: UUID, user_id: UUID, body: SkillUpdate) -> SkillResponse:
        """Update a custom skill. Only owner can update."""
        skill = await self._get_or_raise(skill_id)
        if skill.owner_user_id != user_id:
            raise ForbiddenError()
        data = body.model_dump(exclude_unset=True)
        for field, value in data.items():
            setattr(skill, field, value)
        skill.version += 1
        # Save revision snapshot
        revision = CustomSkillRevision(
            skill_id=skill.id,
            body=skill.body,
            frontmatter=skill.frontmatter,
            created_by_user_id=user_id,
        )
        self.db.add(revision)
        await self.db.flush()
        await self.db.refresh(skill)
        return SkillResponse.model_validate(skill)

    async def delete_skill(self, skill_id: UUID, user_id: UUID) -> None:
        """Delete a custom skill. Only owner can delete."""
        skill = await self._get_or_raise(skill_id)
        if skill.owner_user_id != user_id:
            raise ForbiddenError()
        await self.db.delete(skill)

    async def get_bindings(self, user_id: UUID, agent_name: str) -> list[AgentSkillBindingResponse]:
        result = await self.db.execute(
            select(AgentSkillBinding).where(
                AgentSkillBinding.user_id == user_id,
                AgentSkillBinding.agent_name == agent_name,
            )
        )
        return [AgentSkillBindingResponse.model_validate(b) for b in result.scalars().all()]

    async def upsert_binding(
        self,
        user_id: UUID,
        agent_name: str,
        skill_name: str,
        enabled: bool,
        model_override: str | None = None,
    ) -> AgentSkillBindingResponse:
        result = await self.db.execute(
            select(AgentSkillBinding).where(
                AgentSkillBinding.user_id == user_id,
                AgentSkillBinding.agent_name == agent_name,
                AgentSkillBinding.skill_name == skill_name,
            )
        )
        binding = result.scalar_one_or_none()
        if binding:
            binding.enabled = enabled
            binding.model_override = model_override
        else:
            binding = AgentSkillBinding(
                user_id=user_id,
                agent_name=agent_name,
                skill_name=skill_name,
                enabled=enabled,
                model_override=model_override,
            )
            self.db.add(binding)
        await self.db.flush()
        await self.db.refresh(binding)
        return AgentSkillBindingResponse.model_validate(binding)

    async def _get_or_raise(self, skill_id: UUID) -> Skill:
        result = await self.db.execute(select(Skill).where(Skill.id == skill_id))
        skill = result.scalar_one_or_none()
        if skill is None:
            raise NotFoundError(f"Skill {skill_id} not found")
        return skill
