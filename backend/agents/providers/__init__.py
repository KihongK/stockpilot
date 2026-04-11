from .base import BaseLLMProvider, LLMResponse, ProviderCapability, ProviderConfig
from .registry import ProviderRegistry, provider_registry
from .claude_provider import ClaudeProvider
from .openai_provider import OpenAIProvider
from .openai_compatible_provider import OpenAICompatibleProvider
from .config import load_provider_configs, get_default_provider

provider_registry.register("claude", ClaudeProvider)
provider_registry.register("openai", OpenAIProvider)
provider_registry.register("vllm", OpenAICompatibleProvider)
provider_registry.register("sglang", OpenAICompatibleProvider)
provider_registry.register("rvllm", OpenAICompatibleProvider)
provider_registry.register("ollama", OpenAICompatibleProvider)
provider_registry.register("tgi", OpenAICompatibleProvider)

__all__ = [
    "BaseLLMProvider",
    "LLMResponse",
    "ProviderCapability",
    "ProviderConfig",
    "ProviderRegistry",
    "provider_registry",
    "ClaudeProvider",
    "OpenAIProvider",
    "OpenAICompatibleProvider",
    "load_provider_configs",
    "get_default_provider",
]
