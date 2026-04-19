from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from typing import cast
from uuid import UUID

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

    settings = Settings()

    assert settings.OPENAI_API_KEY == "test-key"
    assert settings.OPENAI_ORGANIZATION == "org_test"
    assert settings.OPENAI_PROJECT == "proj_test"
    assert settings.OPENAI_MODEL == "gpt-5"
    assert settings.OPENAI_SIMPLE_MODEL == "gpt-5-mini"


@pytest.mark.asyncio
async def test_llm_router_uses_openai_runtime_for_simple_and_complex_calls(monkeypatch):
    class FakeResponses:
        def __init__(self):
            self.calls = []

        async def create(self, **kwargs):
            self.calls.append(kwargs)
            return SimpleNamespace(
                output_text="ok",
                usage=SimpleNamespace(total_tokens=321),
            )

    class FakeAsyncOpenAI:
        instances = []

        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.responses = FakeResponses()
            self.closed = False
            self.__class__.instances.append(self)

        async def close(self):
            self.closed = True

    monkeypatch.setattr("agents.llm_router.AsyncOpenAI", FakeAsyncOpenAI)

    router = LLMRouter(
        openai_api_key="test-key",
        openai_model="gpt-5",
        openai_simple_model="gpt-5-mini",
        openai_base_url="https://example.invalid/v1",
        openai_organization="org_123",
        openai_project="proj_456",
        openai_timeout_seconds=55.0,
    )

    simple_response = await router.completion(
        messages=[{"role": "user", "content": "classify this"}],
        complexity=ComplexityLevel.SIMPLE,
        max_tokens=100,
        temperature=0.1,
    )
    complex_response = await router.completion(
        messages=[{"role": "user", "content": "analyze this"}],
        complexity=ComplexityLevel.COMPLEX,
        system_prompt="You are StockPilot.",
        max_tokens=200,
        temperature=0.2,
    )
    await router.close()

    client = FakeAsyncOpenAI.instances[0]
    assert client.kwargs == {
        "api_key": "test-key",
        "timeout": 55.0,
        "base_url": "https://example.invalid/v1",
        "organization": "org_123",
        "project": "proj_456",
    }
    assert client.responses.calls[0]["model"] == "gpt-5-mini"
    assert client.responses.calls[1]["model"] == "gpt-5"
    assert client.responses.calls[1]["instructions"] == "You are StockPilot."
    assert simple_response.provider == "openai"
    assert complex_response.tokens_used == 321
    assert client.closed is True


def test_router_requires_openai_api_key_for_v1_runtime():
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        LLMRouter(openai_api_key="")


def test_worker_build_orchestrator_wires_all_agents_to_shared_gateway():
    dummy_router = cast(LLMRouter, object())

    orchestrator = build_orchestrator(dummy_router)

    assert set(orchestrator.agents) == {
        AgentType.FINANCIAL,
        AgentType.NEWS,
        AgentType.RESEARCH,
        AgentType.COMMUNITY,
        AgentType.ANALYST,
        AgentType.REPORT,
    }
    assert orchestrator.agents[AgentType.NEWS].llm_router is dummy_router
    assert orchestrator.agents[AgentType.NEWS].get_inference_tier() == InferenceTier.SIMPLE
    assert orchestrator.agents[AgentType.FINANCIAL].get_inference_tier() == InferenceTier.COMPLEX


def test_schema_normalizes_legacy_provider_labels_into_current_telemetry_shape():
    response = AgentTaskResponse(
        id=UUID("00000000-0000-0000-0000-000000000001"),
        report_id=None,
        chat_message_id=None,
        agent_type="news",
        status="completed",
        llm_provider="claude",
        input_params={},
        output_data=None,
        error_message=None,
        tokens_used=0,
        cost_usd=Decimal("0"),
        duration_ms=None,
        retry_count=0,
        queued_at=datetime(2026, 4, 19, tzinfo=timezone.utc),
        started_at=None,
        completed_at=None,
    )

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
