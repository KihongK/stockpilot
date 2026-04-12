"""
In-process tool catalog with @register_tool decorator.

Tools registered here are dispatched by the skill_invoker at runtime.
The registry is populated at import time by the app/tools/* modules.
"""
import asyncio
import inspect
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class ToolMeta:
    name: str
    description: str
    parameters: dict[str, Any]  # JSON Schema object
    handler: Callable


_REGISTRY: dict[str, ToolMeta] = {}


def register_tool(
    name: str,
    description: str,
    parameters: dict[str, Any] | None = None,
) -> Callable:
    """Decorator that registers a callable as an invokable tool.

    Usage::

        @register_tool(
            name="get_stock_info",
            description="Get stock details by symbol.",
            parameters={"type": "object", "properties": {"symbol": {"type": "string"}}, "required": ["symbol"]},
        )
        async def get_stock_info(symbol: str) -> dict[str, Any]:
            ...
    """
    def decorator(fn: Callable) -> Callable:
        _REGISTRY[name] = ToolMeta(
            name=name,
            description=description,
            parameters=parameters or {"type": "object", "properties": {}, "required": []},
            handler=fn,
        )
        return fn
    return decorator


def get_tool(name: str) -> ToolMeta:
    """Return registered ToolMeta; raises KeyError if missing."""
    if name not in _REGISTRY:
        raise KeyError(f"Tool '{name}' not registered")
    return _REGISTRY[name]


def list_tools() -> list[ToolMeta]:
    """Return all registered tools in insertion order."""
    return list(_REGISTRY.values())


async def dispatch_tool(name: str, **kwargs: Any) -> Any:
    """Invoke a registered tool by name with the given kwargs.

    Supports both sync and async handlers.
    Raises KeyError if the tool is not registered.
    """
    meta = get_tool(name)
    if inspect.iscoroutinefunction(meta.handler):
        return await meta.handler(**kwargs)
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: meta.handler(**kwargs))
