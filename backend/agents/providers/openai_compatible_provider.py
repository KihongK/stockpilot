import json
from typing import AsyncIterator

import httpx

from .base import BaseLLMProvider, LLMResponse, ProviderCapability, ProviderConfig


class OpenAICompatibleProvider(BaseLLMProvider):
    """Provider for OpenAI-compatible local model servers.

    Supports: vLLM, SGLang, rVLLM, text-generation-inference, Ollama, etc.
    Assumes all servers expose /v1/chat/completions endpoint.

    Config:
        config.base_url: e.g. "http://localhost:8000/v1"
        config.extra["server_type"]: "vllm" | "sglang" | "rvllm" | "ollama" | "tgi"
        config.api_key: "EMPTY" or None for local servers
    """

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.server_type = config.extra.get("server_type", "local")
        self.base_url = (config.base_url or "http://localhost:8000/v1").rstrip("/")
        api_key = config.api_key or "EMPTY"
        self._http_client = httpx.AsyncClient(
            timeout=120.0,
            headers={"Authorization": f"Bearer {api_key}"},
        )

    async def generate(self, messages: list[dict], **kwargs) -> LLMResponse:
        system_prompt = kwargs.pop("system_prompt", None)
        max_tokens = kwargs.pop("max_tokens", self.config.max_tokens)
        temperature = kwargs.pop("temperature", self.config.temperature)

        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(messages)

        resp = await self._http_client.post(
            f"{self.base_url}/chat/completions",
            json={
                "model": self.config.model,
                "messages": formatted_messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
                **kwargs,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        tokens_used = data.get("usage", {}).get("total_tokens", 0)
        return LLMResponse(
            content=data["choices"][0]["message"]["content"],
            provider=self.provider_name,
            model=self.config.model,
            tokens_used=tokens_used,
            cost_usd=0.0,
        )

    async def stream(self, messages: list[dict], **kwargs) -> AsyncIterator[str]:
        system_prompt = kwargs.pop("system_prompt", None)
        max_tokens = kwargs.pop("max_tokens", self.config.max_tokens)
        temperature = kwargs.pop("temperature", self.config.temperature)

        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(messages)

        async with self._http_client.stream(
            "POST",
            f"{self.base_url}/chat/completions",
            json={
                "model": self.config.model,
                "messages": formatted_messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "stream": True,
                **kwargs,
            },
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data_str = line[6:]
                if data_str == "[DONE]":
                    break
                try:
                    data = json.loads(data_str)
                    delta = data["choices"][0].get("delta", {})
                    content = delta.get("content", "")
                    if content:
                        yield content
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue

    def get_capabilities(self) -> set[ProviderCapability]:
        caps = {ProviderCapability.CHAT, ProviderCapability.COMPLETION, ProviderCapability.STREAMING}
        if self.server_type in ("vllm", "sglang"):
            caps.add(ProviderCapability.FUNCTION_CALLING)
        return caps

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        return 0.0

    @property
    def provider_name(self) -> str:
        return f"local-{self.server_type}"

    async def health_check(self) -> bool:
        try:
            resp = await self._http_client.get(f"{self.base_url}/models")
            return resp.status_code == 200
        except Exception:
            return False

    async def close(self) -> None:
        await self._http_client.aclose()
