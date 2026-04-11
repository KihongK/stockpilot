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
