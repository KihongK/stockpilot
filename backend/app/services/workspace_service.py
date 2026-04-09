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
