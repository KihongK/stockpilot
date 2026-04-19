"""
Tests for agents.runtime.skill_invoker and agents.runtime.skill_registry.

DB calls are mocked so no real PostgreSQL connection is required.
"""
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from agents.runtime.tool_registry import _REGISTRY, register_tool


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _clean_registry():
    """Isolate tool registry between tests."""
    before = dict(_REGISTRY)
    yield
    _REGISTRY.clear()
    _REGISTRY.update(before)


def _make_mock_db() -> MagicMock:
    db = MagicMock()
    db.execute = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    db.add = MagicMock()
    return db


# ---------------------------------------------------------------------------
# SkillInvoker.invoke
# ---------------------------------------------------------------------------

class TestSkillInvokerInvoke:
    @pytest.mark.asyncio
    async def test_invoke_dispatches_registered_tool(self) -> None:
        from agents.runtime.skill_invoker import SkillInvoker

        @register_tool(name="echo_tool", description="echoes input")
        async def echo_tool(message: str, user_id: str) -> str:
            return f"echo:{message}:{user_id}"

        user_id = uuid4()
        invoker = SkillInvoker(db=_make_mock_db(), user_id=user_id)
        result = await invoker.invoke("echo_tool", message="hello")
        assert result == f"echo:hello:{user_id}"

    @pytest.mark.asyncio
    async def test_invoke_injects_user_id(self) -> None:
        from agents.runtime.skill_invoker import SkillInvoker

        captured: dict[str, Any] = {}

        @register_tool(name="capture_tool", description="captures kwargs")
        async def capture_tool(**kwargs: Any) -> None:
            captured.update(kwargs)

        user_id = uuid4()
        invoker = SkillInvoker(db=_make_mock_db(), user_id=user_id)
        await invoker.invoke("capture_tool")
        assert captured["user_id"] == str(user_id)

    @pytest.mark.asyncio
    async def test_invoke_caller_user_id_not_overridden(self) -> None:
        from agents.runtime.skill_invoker import SkillInvoker

        captured: dict[str, Any] = {}

        @register_tool(name="explicit_uid_tool", description="explicit uid")
        async def explicit_uid_tool(user_id: str) -> None:
            captured["user_id"] = user_id

        user_id = uuid4()
        invoker = SkillInvoker(db=_make_mock_db(), user_id=user_id)
        # caller provides explicit user_id — must not be overwritten
        await invoker.invoke("explicit_uid_tool", user_id="custom-uid")
        assert captured["user_id"] == "custom-uid"

    @pytest.mark.asyncio
    async def test_invoke_unknown_tool_raises(self) -> None:
        from agents.runtime.skill_invoker import SkillInvoker

        invoker = SkillInvoker(db=_make_mock_db(), user_id=uuid4())
        with pytest.raises(KeyError):
            await invoker.invoke("nonexistent_tool")


# ---------------------------------------------------------------------------
# SkillInvoker.get_tool_schemas
# ---------------------------------------------------------------------------

class TestSkillInvokerGetToolSchemas:
    @pytest.mark.asyncio
    async def test_returns_all_tools_when_no_whitelist(self) -> None:
        from agents.runtime.skill_invoker import SkillInvoker
        from app.schemas.skill import SkillResponse

        @register_tool(name="tool_a", description="tool a")
        async def tool_a() -> None: ...

        @register_tool(name="tool_b", description="tool b")
        async def tool_b() -> None: ...

        user_id = uuid4()
        invoker = SkillInvoker(db=_make_mock_db(), user_id=user_id)

        # Mock: no bindings, one system skill without tools whitelist
        mock_skill = MagicMock(spec=SkillResponse)
        mock_skill.source = "system"
        mock_skill.name = "generic_skill"
        mock_skill.frontmatter = {}  # no "tools" key

        with (
            patch.object(
                invoker._skill_registry._service,
                "get_bindings",
                new=AsyncMock(return_value=[]),
            ),
            patch.object(
                invoker._skill_registry._service,
                "list_skills",
                new=AsyncMock(return_value=[mock_skill]),
            ),
        ):
            schemas = await invoker.get_tool_schemas("analyst")

        names = {s["name"] for s in schemas}
        assert "tool_a" in names
        assert "tool_b" in names

    @pytest.mark.asyncio
    async def test_filters_to_whitelisted_tools(self) -> None:
        from agents.runtime.skill_invoker import SkillInvoker

        @register_tool(name="allowed_tool", description="allowed")
        async def allowed_tool() -> None: ...

        @register_tool(name="blocked_tool", description="blocked")
        async def blocked_tool() -> None: ...

        user_id = uuid4()
        invoker = SkillInvoker(db=_make_mock_db(), user_id=user_id)

        mock_skill = MagicMock()
        mock_skill.source = "system"
        mock_skill.name = "restricted_skill"
        mock_skill.frontmatter = {"tools": ["allowed_tool"]}

        with (
            patch.object(
                invoker._skill_registry._service,
                "get_bindings",
                new=AsyncMock(return_value=[]),
            ),
            patch.object(
                invoker._skill_registry._service,
                "list_skills",
                new=AsyncMock(return_value=[mock_skill]),
            ),
        ):
            schemas = await invoker.get_tool_schemas("analyst")

        names = {s["name"] for s in schemas}
        assert "allowed_tool" in names
        assert "blocked_tool" not in names

    @pytest.mark.asyncio
    async def test_schema_shape(self) -> None:
        from agents.runtime.skill_invoker import SkillInvoker

        @register_tool(
            name="typed_tool",
            description="A typed tool",
            parameters={"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"]},
        )
        async def typed_tool(x: int) -> int:
            return x

        user_id = uuid4()
        invoker = SkillInvoker(db=_make_mock_db(), user_id=user_id)

        mock_skill = MagicMock()
        mock_skill.source = "system"
        mock_skill.frontmatter = {}

        with (
            patch.object(invoker._skill_registry._service, "get_bindings", new=AsyncMock(return_value=[])),
            patch.object(invoker._skill_registry._service, "list_skills", new=AsyncMock(return_value=[mock_skill])),
        ):
            schemas = await invoker.get_tool_schemas("financial")

        typed = next(s for s in schemas if s["name"] == "typed_tool")
        assert "description" in typed
        assert "input_schema" in typed
        assert typed["input_schema"]["properties"]["x"]["type"] == "integer"


# ---------------------------------------------------------------------------
# SkillInvoker.get_credential
# ---------------------------------------------------------------------------

class TestSkillInvokerGetCredential:
    @pytest.mark.asyncio
    async def test_delegates_to_credential_service(self) -> None:
        from agents.runtime.skill_invoker import SkillInvoker

        user_id = uuid4()
        invoker = SkillInvoker(db=_make_mock_db(), user_id=user_id)

        with patch.object(
            invoker._cred_service,
            "get_token",
            new=AsyncMock(return_value="secret-token"),
        ):
            result = await invoker.get_credential("claude")

        assert result == "secret-token"

    @pytest.mark.asyncio
    async def test_returns_none_when_not_stored(self) -> None:
        from agents.runtime.skill_invoker import SkillInvoker

        invoker = SkillInvoker(db=_make_mock_db(), user_id=uuid4())
        with patch.object(invoker._cred_service, "get_token", new=AsyncMock(return_value=None)):
            result = await invoker.get_credential("openai")
        assert result is None

    @pytest.mark.asyncio
    async def test_openai_alias_is_forwarded_to_credential_service(self) -> None:
        from agents.runtime.skill_invoker import SkillInvoker

        user_id = uuid4()
        invoker = SkillInvoker(db=_make_mock_db(), user_id=user_id)

        with patch.object(
            invoker._cred_service,
            "get_token",
            new=AsyncMock(return_value="secret-token"),
        ) as mock_get_token:
            result = await invoker.get_credential("codex")

        assert result == "secret-token"
        mock_get_token.assert_awaited_once_with(user_id, "codex")
