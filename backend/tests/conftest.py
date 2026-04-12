from collections.abc import AsyncGenerator
from uuid import uuid4

import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.base import Base
from app.models.agent_skill_binding import AgentSkillBinding  # noqa: F401
from app.models.provider_credential import ProviderCredential  # noqa: F401
from app.models.skill import Skill, CustomSkillRevision  # noqa: F401


async def _reset_schema(conn) -> None:
    """Drop and recreate public schema — handles circular FK dependencies."""
    await conn.execute(text("DROP SCHEMA public CASCADE"))
    await conn.execute(text("CREATE SCHEMA public"))
    await conn.execute(text("GRANT ALL ON SCHEMA public TO PUBLIC"))


@pytest_asyncio.fixture(scope="session")
async def engine():
    from app.config import get_settings

    eng = create_async_engine(get_settings().DATABASE_URL, echo=False, poolclass=NullPool)
    async with eng.begin() as conn:
        await _reset_schema(conn)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    async with eng.begin() as conn:
        await _reset_schema(conn)
    await eng.dispose()


@pytest_asyncio.fixture
async def db(engine) -> AsyncGenerator[AsyncSession, None]:
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def test_workspace(db: AsyncSession):
    from app.models.workspace import Workspace

    workspace = Workspace(
        id=uuid4(),
        name=f"Test Workspace {uuid4().hex[:8]}",
        description="",
    )
    db.add(workspace)
    await db.flush()
    return workspace


@pytest_asyncio.fixture
async def test_user(db: AsyncSession):
    from app.models.user import User

    user = User(
        id=uuid4(),
        email="test@stockpilot.dev",
        password_hash="hashed",
        name="Test User",
    )
    db.add(user)
    await db.flush()
    return user
