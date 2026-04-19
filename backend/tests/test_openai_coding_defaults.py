import os

import pytest


def test_get_default_provider_prefers_openai_for_complex_and_simple(monkeypatch):
    from agents.providers.config import get_default_provider

    monkeypatch.setenv("LLM_OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("LLM_OPENAI_MODEL", "gpt-5")
    monkeypatch.setenv("LLM_CLAUDE_API_KEY", "sk-ant-test")
    monkeypatch.setenv("LLM_CLAUDE_MODEL", "claude-sonnet-4-20250514")
    monkeypatch.setenv("LLM_VLLM_BASE_URL", "http://localhost:8080/v1")
    monkeypatch.setenv("LLM_VLLM_MODEL", "exaone-test")

    complex_provider = get_default_provider("complex")
    simple_provider = get_default_provider("simple")

    assert complex_provider.provider_type == "openai"
    assert simple_provider.provider_type == "openai"


def test_get_default_provider_falls_back_to_claude_then_local(monkeypatch):
    from agents.providers.config import get_default_provider

    for key in list(os.environ):
        if key.startswith("LLM_"):
            monkeypatch.delenv(key, raising=False)

    monkeypatch.setenv("LLM_CLAUDE_API_KEY", "sk-ant-test")
    monkeypatch.setenv("LLM_CLAUDE_MODEL", "claude-sonnet-4-20250514")
    assert get_default_provider("complex").provider_type == "claude"
    assert get_default_provider("simple").provider_type == "claude"

    monkeypatch.delenv("LLM_CLAUDE_API_KEY", raising=False)
    monkeypatch.delenv("LLM_CLAUDE_MODEL", raising=False)
    monkeypatch.setenv("LLM_VLLM_BASE_URL", "http://localhost:8080/v1")
    monkeypatch.setenv("LLM_VLLM_MODEL", "exaone-test")
    assert get_default_provider("complex").provider_type == "vllm"
    assert get_default_provider("simple").provider_type == "vllm"


@pytest.mark.asyncio
async def test_llm_router_normalizes_openai_and_local_provider_overrides(monkeypatch):
    from agents.llm_router import LLMRouter
    from agents.providers import LLMResponse
    from agents.providers import provider_registry

    monkeypatch.setenv("LLM_OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("LLM_OPENAI_MODEL", "gpt-5")
    monkeypatch.setenv("LLM_VLLM_BASE_URL", "http://localhost:8080/v1")
    monkeypatch.setenv("LLM_VLLM_MODEL", "exaone-test")

    class DummyProvider:
        def __init__(self, provider_name: str):
            self.provider_name = provider_name

        async def generate(self, messages: list[dict], **kwargs) -> LLMResponse:
            return LLMResponse(
                content=str(messages),
                provider=self.provider_name,
                model="test-model",
                tokens_used=0,
                cost_usd=0.0,
            )

    monkeypatch.setattr(
        provider_registry,
        "get",
        lambda config: DummyProvider(config.provider_type),
    )

    router = LLMRouter()

    openai_result = await router.generate(
        [{"role": "user", "content": "ping"}],
        provider_override="codex",
    )
    local_result = await router.generate(
        [{"role": "user", "content": "ping"}],
        provider_override="local",
    )

    assert openai_result.provider == "openai"
    assert local_result.provider == "vllm"
