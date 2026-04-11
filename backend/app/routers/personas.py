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
