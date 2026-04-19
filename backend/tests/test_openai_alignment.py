from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

from agents.base import InferenceTier, LLMProvider
from agents.llm_router import LLMRouter
from app.config import Settings
from app.schemas.agent import AgentTaskResponse
from worker import build_orchestrator


def _task_payload(*, llm_provider: str | None) -> dict:
    now = "2026-04-19T00:00:00Z"
    return {
        "id": str(uuid4()),
        "report_id": None,
        "chat_message_id": None,
        "agent_type": "financial",
        "status": "queued",
        "llm_provider": llm_provider,
        "input_params": {},
        "output_data": None,
        "error_message": None,
        "tokens_used": 0,
        "cost_usd": Decimal("0"),
        "duration_ms": None,
        "retry_count": 0,
        "queued_at": now,
        "started_at": None,
        "completed_at": None,
    }


def test_settings_accept_openai_alias_env_names(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_ORG_ID", "org_test")
    monkeypatch.setenv("OPENAI_PROJECT_ID", "proj_test")

    settings = Settings(_env_file=None)

    assert settings.OPENAI_API_KEY == "test-key"
    assert settings.OPENAI_ORGANIZATION == "org_test"
    assert settings.OPENAI_PROJECT == "proj_test"
    assert settings.OPENAI_MODEL == "gpt-5"
    assert settings.OPENAI_SIMPLE_MODEL == "gpt-5-mini"


def test_agent_task_response_normalizes_openai_provider() -> None:
    response = AgentTaskResponse.model_validate(_task_payload(llm_provider="openai"))

    assert response.llm_provider == "openai"


def test_agent_task_response_normalizes_local_provider() -> None:
    response = AgentTaskResponse.model_validate(_task_payload(llm_provider="local"))

    assert response.llm_provider == "local"


def test_provider_telemetry_uses_normalized_values_only() -> None:
    assert LLMProvider.normalize("openai") is LLMProvider.OPENAI
    assert LLMProvider.normalize("local") is LLMProvider.LOCAL
    assert LLMProvider.normalize("unknown") is None


def test_worker_builds_openai_first_orchestrator_without_network_calls() -> None:
    router = LLMRouter(openai_api_key="test-key")
    orchestrator = build_orchestrator(router)

    try:
        assert set(orchestrator.agents) == {
            agent.agent_type for agent in orchestrator.agents.values()
        }
        assert all(
            agent.get_inference_tier() in {InferenceTier.SIMPLE, InferenceTier.COMPLEX}
            for agent in orchestrator.agents.values()
        )
        assert all(agent.llm_router is router for agent in orchestrator.agents.values())
    finally:
        import asyncio

        asyncio.run(router.close())
