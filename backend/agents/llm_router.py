from dataclasses import dataclass
from enum import Enum
from typing import Any
import anthropic
import httpx


class ComplexityLevel(str, Enum):
    SIMPLE = "simple"       # sentiment, classification, summarization
    COMPLEX = "complex"     # multi-step analysis, synthesis, report generation


class LLMRouter:
    """Routes LLM calls to Claude API or local vLLM based on task complexity."""

    def __init__(
        self,
        claude_api_key: str,
        vllm_base_url: str = "http://localhost:8080/v1",
        vllm_model: str = "LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct",
    ):
        self.claude_client = anthropic.AsyncAnthropic(api_key=claude_api_key)
        self.vllm_base_url = vllm_base_url
        self.vllm_model = vllm_model
        self._http_client = httpx.AsyncClient(timeout=120.0)

    async def completion(
        self,
        messages: list[dict[str, str]],
        complexity: ComplexityLevel = ComplexityLevel.COMPLEX,
        system_prompt: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> "LLMResponse":
        if complexity == ComplexityLevel.COMPLEX:
            return await self._call_claude(messages, system_prompt, max_tokens, temperature)
        else:
            return await self._call_vllm(messages, system_prompt, max_tokens, temperature)

    async def _call_claude(
        self, messages, system_prompt, max_tokens, temperature
    ) -> "LLMResponse":
        kwargs: dict[str, Any] = {
            "model": "claude-sonnet-4-20250514",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages,
        }
        if system_prompt:
            kwargs["system"] = system_prompt
        response = await self.claude_client.messages.create(**kwargs)
        return LLMResponse(
            content=response.content[0].text,
            provider="claude",
            tokens_used=response.usage.input_tokens + response.usage.output_tokens,
            cost_usd=self._estimate_claude_cost(response.usage),
        )

    async def _call_vllm(
        self, messages, system_prompt, max_tokens, temperature
    ) -> "LLMResponse":
        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(messages)
        resp = await self._http_client.post(
            f"{self.vllm_base_url}/chat/completions",
            json={
                "model": self.vllm_model,
                "messages": formatted_messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return LLMResponse(
            content=data["choices"][0]["message"]["content"],
            provider="vllm",
            tokens_used=data.get("usage", {}).get("total_tokens", 0),
            cost_usd=0.0,  # local model, no cost
        )

    def _estimate_claude_cost(self, usage) -> float:
        # Claude Sonnet pricing (approximate)
        input_cost = usage.input_tokens * 3.0 / 1_000_000
        output_cost = usage.output_tokens * 15.0 / 1_000_000
        return input_cost + output_cost

    async def close(self) -> None:
        await self._http_client.aclose()


@dataclass
class LLMResponse:
    content: str
    provider: str
    tokens_used: int
    cost_usd: float
