from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.provider import (
    ProviderCredentialCreate,
    ProviderCredentialResponse,
    ProviderTestRequest,
    ProviderTestResponse,
)

router = APIRouter(prefix="/providers", tags=["providers"])


@router.get("/credentials", response_model=list[ProviderCredentialResponse])
async def list_credentials(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ProviderCredentialResponse]:
    from app.services.provider_service import ProviderService
    return await ProviderService(db).list_credentials(current_user.id)


@router.post("/credentials", response_model=ProviderCredentialResponse, status_code=201)
async def store_credential(
    body: ProviderCredentialCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ProviderCredentialResponse:
    from app.services.provider_service import ProviderService
    return await ProviderService(db).store_credential(current_user.id, body.provider, body.token)


@router.delete("/credentials/{provider}", status_code=204)
async def delete_credential(
    provider: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    from app.services.provider_service import ProviderService
    await ProviderService(db).delete_credential(current_user.id, provider)


@router.post("/test", response_model=ProviderTestResponse)
async def test_credential(
    body: ProviderTestRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ProviderTestResponse:
    from app.services.provider_service import ProviderService
    return await ProviderService(db).test_credential(current_user.id, body.provider)
