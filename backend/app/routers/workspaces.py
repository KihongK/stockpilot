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
