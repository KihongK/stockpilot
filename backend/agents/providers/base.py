from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import AsyncIterator


class ProviderCapability(Enum):
    CHAT = "chat"
    COMPLETION = "completion"
    EMBEDDING = "embedding"
    FUNCTION_CALLING = "function_calling"
    STREAMING = "streaming"
    TEAM_ORCHESTRATION = "team_orchestration"


@dataclass
class ProviderConfig:
    provider_type: str  # "claude", "openai", "vllm", "sglang", etc.
    model: str
    api_key: str | None = None
    base_url: str | None = None
    max_tokens: int = 4096
    temperature: float = 0.3
    extra: dict = field(default_factory=dict)


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str
    tokens_used: int
    cost_usd: float
    metadata: dict = field(default_factory=dict)


class BaseLLMProvider(ABC):
    def __init__(self, config: ProviderConfig):
        self.config = config

    @abstractmethod
    async def generate(self, messages: list[dict], **kwargs) -> LLMResponse: ...

    @abstractmethod
    async def stream(self, messages: list[dict], **kwargs) -> AsyncIterator[str]: ...

    @abstractmethod
    def get_capabilities(self) -> set[ProviderCapability]: ...

    @abstractmethod
    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float: ...

    @property
    @abstractmethod
    def provider_name(self) -> str: ...

    async def health_check(self) -> bool:
        try:
            await self.generate([{"role": "user", "content": "ping"}], max_tokens=1)
            return True
        except Exception:
            return False
