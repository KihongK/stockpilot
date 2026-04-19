import os

from .base import ProviderConfig


_LOCAL_PROVIDERS = {"vllm", "sglang", "rvllm", "ollama", "tgi"}


def load_provider_configs() -> dict[str, ProviderConfig]:
    """Load provider configs from environment variables.

    Pattern: LLM_{PROVIDER}_{FIELD}
    Examples:
        LLM_OPENAI_API_KEY=sk-...
        LLM_OPENAI_MODEL=gpt-5
        LLM_CLAUDE_API_KEY=sk-ant-...
        LLM_CLAUDE_MODEL=claude-sonnet-4-20250514
        LLM_VLLM_BASE_URL=http://localhost:8000/v1
        LLM_VLLM_MODEL=LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct
        LLM_SGLANG_BASE_URL=http://localhost:8001/v1
        LLM_SGLANG_MODEL=meta-llama/Llama-3-8B-Instruct
    """
    raw: dict[str, dict[str, str]] = {}
    for key, value in os.environ.items():
        if not key.startswith("LLM_"):
            continue
        # LLM_VLLM_BASE_URL -> ["LLM", "VLLM", "BASE_URL"]
        remainder = key[4:]  # strip "LLM_"
        # Split on first underscore to get provider name
        parts = remainder.split("_", 1)
        if len(parts) != 2:
            continue
        provider, field = parts
        provider_lower = provider.lower()
        raw.setdefault(provider_lower, {})[field.lower()] = value

    configs: dict[str, ProviderConfig] = {}
    for provider_name, fields in raw.items():
        model = fields.get("model", "")
        if not model:
            continue

        if provider_name == "claude":
            configs[provider_name] = ProviderConfig(
                provider_type="claude",
                model=model,
                api_key=fields.get("api_key"),
            )
        elif provider_name == "openai":
            configs[provider_name] = ProviderConfig(
                provider_type="openai",
                model=model,
                api_key=fields.get("api_key"),
                base_url=fields.get("base_url"),
            )
        elif provider_name in _LOCAL_PROVIDERS:
            configs[provider_name] = ProviderConfig(
                provider_type=provider_name,
                model=model,
                api_key=fields.get("api_key"),
                base_url=fields.get("base_url"),
                extra={"server_type": provider_name},
            )

    return configs


def get_default_provider(complexity: str = "complex") -> ProviderConfig:
    """Return default provider config based on complexity.

    V1 default policy is OpenAI/Codex-first:
    complex -> OpenAI (if configured), else Claude, else first available local model
    simple  -> OpenAI (if configured), else first available local model, else Claude
    """
    configs = load_provider_configs()
    local_order = ["vllm", "sglang", "rvllm", "ollama", "tgi"]

    if complexity == "complex":
        if "openai" in configs:
            return configs["openai"]
        if "claude" in configs:
            return configs["claude"]
        for name in local_order:
            if name in configs:
                return configs[name]
    else:
        if "openai" in configs:
            return configs["openai"]
        for name in local_order:
            if name in configs:
                return configs[name]
        if "claude" in configs:
            return configs["claude"]

    raise RuntimeError(
        f"No provider configured for complexity={complexity!r}. "
        "Set LLM_* environment variables (e.g. LLM_OPENAI_API_KEY, LLM_CLAUDE_API_KEY, LLM_VLLM_BASE_URL)."
    )
