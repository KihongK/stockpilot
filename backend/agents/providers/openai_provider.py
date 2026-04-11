from typing import AsyncIterator

import openai

from .base import BaseLLMProvider, LLMResponse, ProviderCapability, ProviderConfig


class OpenAIProvider(BaseLLMProvider):
    """OpenAI / Codex provider using the openai SDK."""

    _capabilities = {
        ProviderCapability.CHAT,
        ProviderCapability.COMPLETION,
        ProviderCapability.STREAMING,
        ProviderCapability.FUNCTION_CALLING,
        ProviderCapability.EMBEDDING,
    }

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        client_kwargs: dict = {}
        if config.api_key:
            client_kwargs["api_key"] = config.api_key
        if config.base_url:
            client_kwargs["base_url"] = config.base_url
        self._client = openai.AsyncOpenAI(**client_kwargs)

    @property
    def provider_name(self) -> str:
        return "openai"

    def get_capabilities(self) -> set[ProviderCapability]:
        return self._capabilities

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        pricing = self.config.extra.get("pricing", {})
        input_rate = pricing.get("input_per_m", 0.0)
        output_rate = pricing.get("output_per_m", 0.0)
        return (input_tokens * input_rate + output_tokens * output_rate) / 1_000_000

    async def generate(self, messages: list[dict], **kwargs) -> LLMResponse:
        max_tokens = kwargs.pop("max_tokens", self.config.max_tokens)
        temperature = kwargs.pop("temperature", self.config.temperature)

        response = await self._client.chat.completions.create(
            model=self.config.model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs,
        )
        usage = response.usage
        input_tokens = usage.prompt_tokens if usage else 0
        output_tokens = usage.completion_tokens if usage else 0
        return LLMResponse(
            content=response.choices[0].message.content or "",
            provider=self.provider_name,
            model=self.config.model,
            tokens_used=input_tokens + output_tokens,
            cost_usd=self.estimate_cost(input_tokens, output_tokens),
            metadata={
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "finish_reason": response.choices[0].finish_reason,
            },
        )

    async def stream(self, messages: list[dict], **kwargs) -> AsyncIterator[str]:
        max_tokens = kwargs.pop("max_tokens", self.config.max_tokens)
        temperature = kwargs.pop("temperature", self.config.temperature)

        stream = await self._client.chat.completions.create(
            model=self.config.model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            stream=True,
            **kwargs,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield delta
