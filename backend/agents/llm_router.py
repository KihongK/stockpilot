from dataclasses import dataclass
from enum import Enum
import inspect
from typing import Any

from openai import AsyncOpenAI, BadRequestError


class ComplexityLevel(str, Enum):
    SIMPLE = "simple"       # sentiment, classification, summarization
    COMPLEX = "complex"     # multi-step analysis, synthesis, report generation


@dataclass(frozen=True)
class OpenAIRuntimeConfig:
    api_key: str
    complex_model: str = "gpt-5"
    simple_model: str = "gpt-5-mini"
    base_url: str | None = None
    organization: str | None = None
    project: str | None = None
    timeout_seconds: float = 120.0


class _OpenAIRuntime:
    """OpenAI-backed async runtime behind the router boundary."""

    def __init__(self, config: OpenAIRuntimeConfig):
        if not config.api_key:
            raise ValueError("OPENAI_API_KEY is required for the OpenAI runtime")

        client_kwargs: dict[str, Any] = {
            "api_key": config.api_key,
            "timeout": config.timeout_seconds,
        }
        if config.base_url:
            client_kwargs["base_url"] = config.base_url
        if config.organization:
            client_kwargs["organization"] = config.organization
        if config.project:
            client_kwargs["project"] = config.project

        self._config = config
        self._client = AsyncOpenAI(**client_kwargs)

    async def completion(
        self,
        messages: list[dict[str, Any]],
        complexity: ComplexityLevel,
        system_prompt: str | None,
        max_tokens: int,
        temperature: float,
    ) -> "LLMResponse":
        model = (
            self._config.complex_model
            if complexity == ComplexityLevel.COMPLEX
            else self._config.simple_model
        )
        request = {
            "model": model,
            "input": self._build_input(messages),
            "max_output_tokens": max_tokens,
        }
        if system_prompt:
            request["instructions"] = system_prompt
        if temperature is not None:
            request["temperature"] = temperature

        try:
            response = await self._client.responses.create(**request)
        except BadRequestError as exc:
            error_text = str(exc).lower()
            if "temperature" not in error_text:
                raise
            request.pop("temperature", None)
            response = await self._client.responses.create(**request)

        usage = getattr(response, "usage", None)
        tokens_used = getattr(usage, "total_tokens", 0) or 0

        return LLMResponse(
            content=self._extract_output_text(response),
            provider="openai",
            tokens_used=tokens_used,
            cost_usd=0.0,
        )

    def _build_input(self, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "role": self._normalize_role(message.get("role")),
                "content": self._normalize_content(message.get("content", "")),
            }
            for message in messages
        ]

    def _normalize_role(self, role: Any) -> str:
        normalized = str(role or "user").lower()
        if normalized in {"user", "assistant", "system", "developer"}:
            return normalized
        return "user"

    def _normalize_content(self, content: Any) -> list[dict[str, Any]]:
        if isinstance(content, str):
            return [{"type": "input_text", "text": content}]

        if isinstance(content, list) and all(isinstance(item, dict) for item in content):
            return content

        return [{"type": "input_text", "text": str(content)}]

    def _extract_output_text(self, response: Any) -> str:
        output_text = getattr(response, "output_text", None)
        if output_text:
            return output_text

        collected_parts: list[str] = []
        for item in getattr(response, "output", []) or []:
            for content in getattr(item, "content", []) or []:
                text = getattr(content, "text", None)
                if text:
                    collected_parts.append(text)

        return "".join(collected_parts)

    async def close(self) -> None:
        close = getattr(self._client, "close", None)
        if close is None:
            return
        result = close()
        if inspect.isawaitable(result):
            await result


class LLMRouter:
    """Routes LLM calls across configured runtime models based on task complexity."""

    def __init__(
        self,
        openai_api_key: str,
        openai_model: str = "gpt-5",
        openai_simple_model: str = "gpt-5-mini",
        openai_base_url: str | None = None,
        openai_organization: str | None = None,
        openai_project: str | None = None,
        openai_timeout_seconds: float = 120.0,
    ):
        self.runtime = _OpenAIRuntime(
            OpenAIRuntimeConfig(
                api_key=openai_api_key,
                complex_model=openai_model,
                simple_model=openai_simple_model,
                base_url=openai_base_url,
                organization=openai_organization,
                project=openai_project,
                timeout_seconds=openai_timeout_seconds,
            )
        )

    async def completion(
        self,
        messages: list[dict[str, Any]],
        complexity: ComplexityLevel = ComplexityLevel.COMPLEX,
        system_prompt: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> "LLMResponse":
        return await self.runtime.completion(
            messages=messages,
            complexity=complexity,
            system_prompt=system_prompt,
            max_tokens=max_tokens,
            temperature=temperature,
        )

    async def close(self) -> None:
        await self.runtime.close()


@dataclass
class LLMResponse:
    content: str
    provider: str
    tokens_used: int
    cost_usd: float
