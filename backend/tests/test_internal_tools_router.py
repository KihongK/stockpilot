"""
Tests for app.routers.internal_tools.

Uses httpx AsyncClient with dependency overrides to avoid a live DB/auth.
"""
from typing import AsyncGenerator
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from agents.runtime.tool_registry import _REGISTRY, register_tool
from app.main import create_app


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _clean_registry():
    before = dict(_REGISTRY)
    yield
    _REGISTRY.clear()
    _REGISTRY.update(before)


def _make_fake_user():
    from unittest.mock import MagicMock
    user = MagicMock()
    user.id = uuid4()
    user.email = "test@example.com"
    return user


@pytest.fixture
def app() -> FastAPI:
    return create_app()


@pytest.fixture
async def authed_client(app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    """AsyncClient with get_current_user and get_db overridden."""
    from app.dependencies import get_current_user, get_db

    fake_user = _make_fake_user()

    async def _fake_user():
        return fake_user

    async def _fake_db() -> AsyncGenerator[AsyncSession, None]:
        yield AsyncMock(spec=AsyncSession)

    app.dependency_overrides[get_current_user] = _fake_user
    app.dependency_overrides[get_db] = _fake_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Auth guard
# ---------------------------------------------------------------------------

class TestAuthGuard:
    @pytest.mark.asyncio
    async def test_list_tools_requires_auth(self, app: FastAPI) -> None:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/api/v1/internal/tools")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_dispatch_requires_auth(self, app: FastAPI) -> None:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/api/v1/internal/tools/some_tool", json={"kwargs": {}})
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/internal/tools
# ---------------------------------------------------------------------------

class TestListTools:
    @pytest.mark.asyncio
    async def test_returns_registered_tools(self, authed_client: AsyncClient) -> None:
        @register_tool(name="my_test_tool", description="A test tool")
        async def my_test_tool() -> None: ...

        resp = await authed_client.get("/api/v1/internal/tools")
        assert resp.status_code == 200
        data = resp.json()
        names = [t["name"] for t in data]
        assert "my_test_tool" in names

    @pytest.mark.asyncio
    async def test_tool_schema_fields_present(self, authed_client: AsyncClient) -> None:
        @register_tool(
            name="schema_tool",
            description="Has schema",
            parameters={"type": "object", "properties": {}, "required": []},
        )
        async def schema_tool() -> None: ...

        resp = await authed_client.get("/api/v1/internal/tools")
        assert resp.status_code == 200
        tool = next(t for t in resp.json() if t["name"] == "schema_tool")
        assert "description" in tool
        assert "parameters" in tool


# ---------------------------------------------------------------------------
# POST /api/v1/internal/tools/{tool_name}
# ---------------------------------------------------------------------------

class TestDispatchTool:
    @pytest.mark.asyncio
    async def test_dispatches_registered_tool(self, authed_client: AsyncClient) -> None:
        @register_tool(name="add_numbers", description="adds two numbers")
        async def add_numbers(a: int, b: int, user_id: str) -> int:
            return a + b

        with patch("agents.runtime.skill_invoker.CredentialService"):
            with patch("agents.runtime.skill_registry.SkillService"):
                resp = await authed_client.post(
                    "/api/v1/internal/tools/add_numbers",
                    json={"kwargs": {"a": 3, "b": 4}},
                )

        assert resp.status_code == 200
        assert resp.json()["result"] == 7

    @pytest.mark.asyncio
    async def test_unknown_tool_returns_404(self, authed_client: AsyncClient) -> None:
        with patch("agents.runtime.skill_invoker.CredentialService"):
            with patch("agents.runtime.skill_registry.SkillService"):
                resp = await authed_client.post(
                    "/api/v1/internal/tools/ghost_tool_xyz",
                    json={"kwargs": {}},
                )
        assert resp.status_code == 404
