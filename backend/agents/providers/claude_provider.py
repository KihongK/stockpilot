from typing import AsyncIterator

import anthropic

from .base import BaseLLMProvider, LLMResponse, ProviderCapability, ProviderConfig

# Default pricing per million tokens (Claude Sonnet)
_DEFAULT_INPUT_COST_PER_M = 3.0
_DEFAULT_OUTPUT_COST_PER_M = 15.0


class ClaudeProvider(BaseLLMProvider):
    """Anthropic Claude provider using the anthropic SDK."""

    _capabilities = {
        ProviderCapability.CHAT,
        ProviderCapability.STREAMING,
        ProviderCapability.FUNCTION_CALLING,
        ProviderCapability.TEAM_ORCHESTRATION,
    }

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self._client = anthropic.AsyncAnthropic(
            api_key=config.api_key,
            **({"base_url": config.base_url} if config.base_url else {}),
        )

    @property
    def provider_name(self) -> str:
        return "claude"

    def get_capabilities(self) -> set[ProviderCapability]:
        return self._capabilities

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        pricing = self.config.extra.get("pricing", {})
        input_rate = pricing.get("input_per_m", _DEFAULT_INPUT_COST_PER_M)
        output_rate = pricing.get("output_per_m", _DEFAULT_OUTPUT_COST_PER_M)
        return (input_tokens * input_rate + output_tokens * output_rate) / 1_000_000

    async def generate(self, messages: list[dict], **kwargs) -> LLMResponse:
        max_tokens = kwargs.pop("max_tokens", self.config.max_tokens)
        temperature = kwargs.pop("temperature", self.config.temperature)
        system_prompt = kwargs.pop("system", None)

        call_kwargs: dict = {
            "model": self.config.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages,
            **kwargs,
        }
        if system_prompt:
            call_kwargs["system"] = system_prompt

        response = await self._client.messages.create(**call_kwargs)
        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        return LLMResponse(
            content=response.content[0].text,
            provider=self.provider_name,
            model=self.config.model,
            tokens_used=input_tokens + output_tokens,
            cost_usd=self.estimate_cost(input_tokens, output_tokens),
            metadata={
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "stop_reason": response.stop_reason,
            },
        )

    async def stream(self, messages: list[dict], **kwargs) -> AsyncIterator[str]:
        max_tokens = kwargs.pop("max_tokens", self.config.max_tokens)
        temperature = kwargs.pop("temperature", self.config.temperature)
        system_prompt = kwargs.pop("system", None)

        call_kwargs: dict = {
            "model": self.config.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages,
            **kwargs,
        }
        if system_prompt:
            call_kwargs["system"] = system_prompt

        async with self._client.messages.stream(**call_kwargs) as stream:
            async for text in stream.text_stream:
                yield text
