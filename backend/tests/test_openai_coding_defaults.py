import os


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
