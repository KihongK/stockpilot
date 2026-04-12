"""Tests for agents.runtime.tool_registry."""

import pytest

from agents.runtime.tool_registry import (
    _REGISTRY,
    dispatch_tool,
    get_tool,
    list_tools,
    register_tool,
)


@pytest.fixture(autouse=True)
def _clean_registry():
    """Isolate registry state between tests."""
    before = dict(_REGISTRY)
    yield
    _REGISTRY.clear()
    _REGISTRY.update(before)


class TestRegisterTool:
    def test_registers_sync_function(self) -> None:
        @register_tool(name="test_sync", description="A sync tool")
        def my_sync(x: int) -> int:
            return x * 2

        meta = get_tool("test_sync")
        assert meta.name == "test_sync"
        assert meta.description == "A sync tool"
        assert meta.handler is my_sync

    def test_registers_async_function(self) -> None:
        @register_tool(name="test_async", description="An async tool")
        async def my_async(x: int) -> int:
            return x + 1

        meta = get_tool("test_async")
        assert meta.handler is my_async

    def test_default_parameters_schema(self) -> None:
        @register_tool(name="no_params", description="No params")
        def no_params() -> None:
            pass

        meta = get_tool("no_params")
        assert meta.parameters == {"type": "object", "properties": {}, "required": []}

    def test_custom_parameters_schema(self) -> None:
        schema = {
            "type": "object",
            "properties": {"q": {"type": "string"}},
            "required": ["q"],
        }

        @register_tool(name="with_params", description="Has params", parameters=schema)
        async def with_params(q: str) -> str:
            return q

        assert get_tool("with_params").parameters == schema

    def test_overwrites_existing(self) -> None:
        @register_tool(name="dup", description="first")
        def first() -> str:
            return "first"

        @register_tool(name="dup", description="second")
        def second() -> str:
            return "second"

        assert get_tool("dup").description == "second"


class TestGetTool:
    def test_missing_raises_key_error(self) -> None:
        with pytest.raises(KeyError, match="not registered"):
            get_tool("definitely_not_there")


class TestListTools:
    def test_returns_all_registered(self) -> None:
        @register_tool(name="t1", description="tool 1")
        def t1() -> None:
            pass

        @register_tool(name="t2", description="tool 2")
        def t2() -> None:
            pass

        names = {m.name for m in list_tools()}
        assert "t1" in names
        assert "t2" in names


class TestDispatchTool:
    @pytest.mark.asyncio
    async def test_dispatches_async(self) -> None:
        @register_tool(name="adder", description="adds")
        async def adder(a: int, b: int) -> int:
            return a + b

        result = await dispatch_tool("adder", a=3, b=4)
        assert result == 7

    @pytest.mark.asyncio
    async def test_dispatches_sync(self) -> None:
        @register_tool(name="multiplier", description="multiplies")
        def multiplier(x: int, factor: int = 2) -> int:
            return x * factor

        result = await dispatch_tool("multiplier", x=5, factor=3)
        assert result == 15

    @pytest.mark.asyncio
    async def test_unknown_tool_raises(self) -> None:
        with pytest.raises(KeyError, match="not registered"):
            await dispatch_tool("ghost_tool")


class TestBuiltinTools:
    """Smoke-test: all 13 built-in tools are registered after importing app.tools."""

    def test_all_13_tools_registered(self) -> None:
        import app.tools  # noqa: F401 — triggers @register_tool decorators

        expected = {
            "get_stock_info",
            "get_stock_price_history",
            "search_stocks",
            "get_financial_statements",
            "get_stock_news",
            "get_brokerage_reports",
            "list_watchlists",
            "add_stock_to_watchlist",
            "remove_stock_from_watchlist",
            "create_ai_report",
            "get_report",
            "list_reports",
            "get_market_overview",
        }
        registered = {m.name for m in list_tools()}
        assert expected.issubset(registered), f"Missing: {expected - registered}"
