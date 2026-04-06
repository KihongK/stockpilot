from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.schemas.auth import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    body: RegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    from app.services.auth_service import AuthService
    return await AuthService(db).register(body)


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    from app.services.auth_service import AuthService
    return await AuthService(db).login(body)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    body: RefreshRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    from app.services.auth_service import AuthService
    return await AuthService(db).refresh_token(body.refresh_token)


@router.post("/logout", status_code=204)
async def logout() -> None:
    # Stateless JWT: client discards tokens. Optionally add token to blocklist.
    return None


@router.get("/me", response_model=UserResponse)
async def me(
    current_user: Annotated[object, Depends(get_current_user)],
) -> UserResponse:
    return UserResponse.model_validate(current_user)
