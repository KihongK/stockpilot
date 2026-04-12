"""
SkillRegistry — bridges filesystem skill files with the skills DB table.

Syncs system skills from backend/skills/ into the database at startup.
Resolves agent-scoped skill lists via AgentSkillBinding.
"""
from pathlib import Path
from typing import ClassVar
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.skill import Skill
from app.schemas.skill import SkillResponse
from app.services.skill_service import SkillService

from .skill_loader import SkillDef, load_skills_from_dir


class SkillRegistry:
    # Default directory: backend/agents/skills/
    SYSTEM_SKILLS_DIR: ClassVar[Path] = Path(__file__).parent.parent / "skills"
    SYSTEM_AGENTS_DIR: ClassVar[Path] = Path(__file__).parent.parent / "sub_agents"

    def __init__(self, db: AsyncSession) -> None:
        self._service = SkillService(db)

    @property
    def _db(self) -> AsyncSession:
        return self._service.db

    async def sync_system_skills(self, directory: Path | None = None) -> int:
        """Upsert all *.md skill files from directory into the DB as source='system'.

        Returns the number of skills processed. Idempotent — safe to call on
        every startup.
        """
        target = directory or self.SYSTEM_SKILLS_DIR
        skill_defs = load_skills_from_dir(target)
        for sd in skill_defs:
            await self._upsert_system_skill(sd)
        return len(skill_defs)

    async def _upsert_system_skill(self, sd: SkillDef) -> None:
        result = await self._db.execute(select(Skill).where(Skill.name == sd.name))
        existing = result.scalar_one_or_none()
        if existing:
            changed = (
                existing.body != sd.body
                or existing.frontmatter != sd.frontmatter
                or existing.agent_types != sd.agent_types
            )
            if changed:
                existing.body = sd.body
                existing.frontmatter = sd.frontmatter
                existing.agent_types = sd.agent_types
                await self._db.flush()
        else:
            skill = Skill(
                name=sd.name,
                source="system",
                agent_types=sd.agent_types,
                body=sd.body,
                frontmatter=sd.frontmatter,
            )
            self._db.add(skill)
            await self._db.flush()

    async def get_skills_for_agent(
        self, user_id: UUID, agent_name: str
    ) -> list[SkillResponse]:
        """Return enabled skills for a user+agent via AgentSkillBinding.

        Falls back to all system skills when no explicit bindings exist.
        """
        bindings = await self._service.get_bindings(user_id, agent_name)
        all_skills = await self._service.list_skills(user_id)

        if not bindings:
            # No explicit bindings — expose system skills only
            return [s for s in all_skills if s.source == "system"]

        enabled_names = {b.skill_name for b in bindings if b.enabled}
        return [s for s in all_skills if s.name in enabled_names]
