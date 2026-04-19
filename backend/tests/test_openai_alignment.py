from types import SimpleNamespace
from typing import cast

import pytest

from agents.base import AgentType, InferenceTier, LLMProvider
from agents.llm_router import ComplexityLevel, LLMRouter
from agents.orchestrator import Orchestrator
from app.config import Settings
from app.schemas.agent import AgentTaskResponse
from worker import build_orchestrator


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("openai", LLMProvider.OPENAI),
        ("claude", LLMProvider.OPENAI),
        ("anthropic", LLMProvider.OPENAI),
        ("codex", LLMProvider.OPENAI),
        ("local", LLMProvider.LOCAL),
        ("vllm", LLMProvider.LOCAL),
        ("exaone", LLMProvider.LOCAL),
        ("self_hosted", LLMProvider.LOCAL),
        ("unknown", None),
        (None, None),
    ],
)
def test_llm_provider_normalization_preserves_v1_telemetry_compatibility(raw, expected):
    assert LLMProvider.normalize(raw) == expected


def test_settings_support_openai_first_defaults_and_aliases(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_ORG_ID", "org_123")
    monkeypatch.setenv("OPENAI_PROJECT_ID", "proj_456")

    settings = Settings(_env_file=None)

    assert settings.OPENAI_API_KEY == "test-key"
    assert settings.OPENAI_MODEL == "gpt-5"
    assert settings.OPENAI_SIMPLE_MODEL == "gpt-5-mini"
    assert settings.OPENAI_ORGANIZATION == "org_123"
    assert settings.OPENAI_PROJECT == "proj_456"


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
        id="00000000-0000-0000-0000-000000000001",
        report_id=None,
        chat_message_id=None,
        agent_type="news",
        status="completed",
        llm_provider="claude",
        input_params={},
        output_data=None,
        error_message=None,
        tokens_used=0,
        cost_usd="0",
        duration_ms=None,
        retry_count=0,
        queued_at="2026-04-19T00:00:00Z",
        started_at=None,
        completed_at=None,
    )

    assert response.llm_provider == "openai"


def test_orchestrator_provider_normalization_matches_storage_contract():
    orchestrator = Orchestrator(agents={}, llm_router=cast(LLMRouter, object()))

    assert orchestrator._normalize_provider("claude") == "openai"
    assert orchestrator._normalize_provider("vllm") == "local"
    assert orchestrator._normalize_provider("custom") is None
