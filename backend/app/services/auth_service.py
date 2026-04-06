from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.exceptions import BadRequestError, ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse

settings = get_settings()


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def register(self, body: RegisterRequest) -> UserResponse:
        """Register a new user. Raises ConflictError if email already exists."""
        result = await self.db.execute(select(User).where(User.email == body.email))
        if result.scalar_one_or_none():
            raise ConflictError("Email already registered")

        user = User(
            email=body.email,
            password_hash=hash_password(body.password),
            name=body.name,
            role="free",
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return UserResponse.model_validate(user)

    async def login(self, body: LoginRequest) -> TokenResponse:
        """Authenticate user and return JWT tokens."""
        result = await self.db.execute(select(User).where(User.email == body.email))
        user = result.scalar_one_or_none()
        if user is None or not verify_password(body.password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")

        return TokenResponse(
            access_token=create_access_token(str(user.id)),
            refresh_token=create_refresh_token(str(user.id)),
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def refresh_token(self, refresh_token: str) -> TokenResponse:
        """Issue new access token from a valid refresh token."""
        try:
            payload = decode_token(refresh_token)
        except ValueError as e:
            raise UnauthorizedError(str(e)) from e

        if payload.get("type") != "refresh":
            raise UnauthorizedError("Invalid token type")

        user_id = payload.get("sub")
        if not user_id:
            raise UnauthorizedError("Token missing subject")

        result = await self.db.execute(select(User).where(User.id == user_id))
        if result.scalar_one_or_none() is None:
            raise UnauthorizedError("User not found")

        return TokenResponse(
            access_token=create_access_token(user_id),
            refresh_token=create_refresh_token(user_id),
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def get_current_user(self, user_id: str) -> UserResponse:
        """Fetch user by ID."""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user is None:
            raise UnauthorizedError("User not found")
        return UserResponse.model_validate(user)
