from enum import Enum
from typing import AsyncIterator

from .providers import (
    LLMResponse,
    get_default_provider,
    load_provider_configs,
    provider_registry,
)
from app.provider_labels import normalize_runtime_provider_name


class ComplexityLevel(str, Enum):
    SIMPLE = "simple"       # sentiment, classification, summarization
    COMPLEX = "complex"     # multi-step analysis, synthesis, report generation


class LLMRouter:
    """Routes LLM calls via ProviderRegistry based on task complexity."""

    def __init__(self):
        self.registry = provider_registry
        self._configs = load_provider_configs()
        for config in self._configs.values():
            try:
                self.registry.get(config)
            except KeyError:
                pass  # skip provider types not registered

    async def generate(
        self,
        messages: list[dict],
        complexity: str = "complex",
        provider_override: str | None = None,
        **kwargs,
    ) -> LLMResponse:
        """Route to a provider by complexity or explicit name."""
        if provider_override:
            provider_name = normalize_runtime_provider_name(
                provider_override,
                available_provider_names=self._configs.keys(),
            )
            config = self._configs.get(provider_name)
            if config is None:
                raise ValueError(f"Provider not found: {provider_override!r}")
            provider = self.registry.get(config)
        else:
            config = get_default_provider(complexity)
            provider = self.registry.get(config)
        return await provider.generate(messages, **kwargs)

    async def completion(
        self,
        messages: list[dict[str, str]],
        complexity: ComplexityLevel = ComplexityLevel.COMPLEX,
        system_prompt: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> LLMResponse:
        """Backwards-compatible wrapper used by orchestrator.py."""
        cval = complexity.value if isinstance(complexity, ComplexityLevel) else complexity
        config = get_default_provider(cval)
        provider = self.registry.get(config)

        kwargs: dict = {"max_tokens": max_tokens, "temperature": temperature}
        if system_prompt:
            # ClaudeProvider expects "system=", OpenAI-compatible expects "system_prompt="
            if provider.provider_name == "claude":
                kwargs["system"] = system_prompt
            else:
                kwargs["system_prompt"] = system_prompt

        return await provider.generate(messages, **kwargs)

    async def stream(
        self,
        messages: list[dict],
        complexity: str = "complex",
        **kwargs,
    ) -> AsyncIterator[str]:
        """Stream tokens from the provider selected by complexity."""
        config = get_default_provider(complexity)
        provider = self.registry.get(config)
        async for chunk in provider.stream(messages, **kwargs):
            yield chunk

    async def health_check_all(self) -> dict[str, bool]:
        """Check health of all initialized providers."""
        results = {}
        for key, provider in self.registry._instances.items():
            results[key] = await provider.health_check()
        return results

    def estimate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        complexity: str = "complex",
    ) -> float:
        """Estimate cost by delegating to the selected provider."""
        try:
            config = get_default_provider(complexity)
            provider = self.registry.get(config)
            return provider.estimate_cost(input_tokens, output_tokens)
        except Exception:
            return 0.0
