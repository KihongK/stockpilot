import pytest
from sqlalchemy.ext.asyncio import AsyncSession


def test_hash_and_verify_password():
    from app.core.security import hash_password, verify_password

    hashed = hash_password("mysecretpassword")
    assert hashed != "mysecretpassword"
    assert verify_password("mysecretpassword", hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_hash_produces_different_salts():
    from app.core.security import hash_password

    h1 = hash_password("samepassword")
    h2 = hash_password("samepassword")
    assert h1 != h2  # bcrypt uses random salt each time


@pytest.mark.asyncio
async def test_create_watchlist_returns_response(db: AsyncSession, test_user):
    from app.services.watchlist_service import WatchlistService
    from app.schemas.watchlist import WatchlistCreate

    service = WatchlistService(db)
    body = WatchlistCreate(name="My Test List")
    result = await service.create_watchlist(test_user.id, body)

    assert result.id is not None
    assert result.name == "My Test List"
    assert result.stocks == []
    assert result.created_at is not None
