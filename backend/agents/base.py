from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, TYPE_CHECKING
from uuid import UUID, uuid4
import asyncio

if TYPE_CHECKING:
    from .llm_router import LLMRouter


class AgentType(str, Enum):
    FINANCIAL = "financial"
    NEWS = "news"
    RESEARCH = "research"
    COMMUNITY = "community"
    ANALYST = "analyst"
    REPORT = "report"


class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class LLMProvider(str, Enum):
    CLAUDE = "claude"
    VLLM = "vllm"


@dataclass
class AgentTask:
    """Represents a unit of work for an agent."""
    id: UUID = field(default_factory=uuid4)
    agent_type: AgentType = AgentType.FINANCIAL
    status: TaskStatus = TaskStatus.QUEUED
    input_params: dict[str, Any] = field(default_factory=dict)
    output_data: dict[str, Any] | None = None
    error_message: str | None = None
    llm_provider: LLMProvider | None = None
    tokens_used: int = 0
    cost_usd: float = 0.0
    duration_ms: int = 0
    retry_count: int = 0
    depends_on: list[UUID] = field(default_factory=list)  # task IDs this depends on


@dataclass
class AgentContext:
    """Shared context passed between agents during an orchestration run."""
    stock_symbols: list[str]
    report_id: UUID | None = None
    chat_session_id: UUID | None = None
    user_id: UUID | None = None
    # Accumulated results from completed agents
    results: dict[AgentType, dict[str, Any]] = field(default_factory=dict)
    # Shared metadata
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseAgent(ABC):
    """Abstract base class for all agents."""

    agent_type: AgentType

    def __init__(self, llm_router: "LLMRouter", config: dict[str, Any] | None = None):
        self.llm_router = llm_router
        self.config = config or {}

    @abstractmethod
    async def execute(self, task: AgentTask, context: AgentContext) -> dict[str, Any]:
        """
        Execute the agent's work. Returns output data dict.
        Raise AgentError on failure.
        """
        ...

    def get_llm_complexity(self) -> str:
        """Return 'complex' or 'simple' to inform LLM routing."""
        return "complex"

    def get_required_context(self) -> list[AgentType]:
        """Return list of agent types whose results this agent needs."""
        return []


class AgentError(Exception):
    """Raised when an agent fails its task."""
    def __init__(self, message: str, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable
