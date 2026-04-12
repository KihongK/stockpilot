"""
SkillInvoker — per-request orchestration of skill context and tool dispatch.

Responsibilities:
- Resolve active skills for a user+agent via SkillRegistry
- Build tool-schema lists for LLM API calls (Claude/OpenAI `tools` parameter)
- Inject user credentials from CredentialService into tool kwargs
- Dispatch named tool calls via the in-process tool registry
"""
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.credential_service import CredentialService

from .skill_registry import SkillRegistry
from .tool_registry import dispatch_tool, list_tools


class SkillInvoker:
    def __init__(self, db: AsyncSession, user_id: UUID) -> None:
        self._db = db
        self._user_id = user_id
        self._skill_registry = SkillRegistry(db)
        self._cred_service = CredentialService(db)

    async def get_tool_schemas(self, agent_name: str) -> list[dict[str, Any]]:
        """Return JSON-schema tool definitions for tools active on this agent.

        Used to populate the ``tools`` parameter when calling Claude / OpenAI APIs.

        Logic:
        - If any active skill's frontmatter contains a ``tools`` list, only those
          tool names are included (whitelist).
        - If no skill specifies a whitelist, all registered tools are returned.
        """
        active_skills = await self._skill_registry.get_skills_for_agent(
            self._user_id, agent_name
        )

        whitelisted: set[str] = set()
        has_whitelist = False
        for skill in active_skills:
            tool_names = skill.frontmatter.get("tools")
            if tool_names:
                has_whitelist = True
                whitelisted.update(tool_names)

        schemas: list[dict[str, Any]] = []
        for meta in list_tools():
            if has_whitelist and meta.name not in whitelisted:
                continue
            schemas.append({
                "name": meta.name,
                "description": meta.description,
                "input_schema": meta.parameters,
            })
        return schemas

    async def invoke(self, tool_name: str, **kwargs: Any) -> Any:
        """Dispatch a registered tool, automatically injecting ``user_id``.

        Raises KeyError if the tool is not registered.
        """
        kwargs.setdefault("user_id", str(self._user_id))
        return await dispatch_tool(tool_name, **kwargs)

    async def get_credential(self, provider: str) -> str | None:
        """Return decrypted credential token for a provider, or None if not stored."""
        return await self._cred_service.get_token(self._user_id, provider)
