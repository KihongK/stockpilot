import asyncio
import json
import time
from typing import TYPE_CHECKING, Any
from uuid import UUID

from .base import AgentContext, AgentError, AgentTask, AgentType, BaseAgent, LLMProvider, TaskStatus
from .llm_router import ComplexityLevel, LLMRouter

if TYPE_CHECKING:
    from .runtime.skill_invoker import SkillInvoker


# Execution plan: defines which agents run in parallel vs sequential
REPORT_EXECUTION_PLAN: list[list[AgentType]] = [
    # Phase 1: Data gathering (parallel)
    [AgentType.FINANCIAL, AgentType.NEWS, AgentType.RESEARCH],
    # Phase 2: Synthesis (sequential, needs phase 1 results)
    [AgentType.ANALYST],
    # Phase 3: Report generation (sequential, needs phase 2)
    [AgentType.REPORT],
]

REPORT_WITH_COMMUNITY_PLAN: list[list[AgentType]] = [
    [AgentType.FINANCIAL, AgentType.NEWS, AgentType.RESEARCH, AgentType.COMMUNITY],
    [AgentType.ANALYST],
    [AgentType.REPORT],
]

CHAT_EXECUTION_PLAN: list[list[AgentType]] = [
    # For chat, only invoke relevant agents based on query classification
    # This is dynamically determined; this is a fallback
    [AgentType.FINANCIAL, AgentType.NEWS],
    [AgentType.ANALYST],
]


class Orchestrator:
    """
    Custom agent orchestration engine.
    Manages task planning, agent dispatch, and result aggregation.
    """

    MAX_RETRIES = 2
    TASK_TIMEOUT_SEC = 120

    def __init__(
        self,
        agents: dict[AgentType, BaseAgent],
        llm_router: LLMRouter,
        skill_invoker: "SkillInvoker | None" = None,
    ):
        self.agents = agents
        self.llm_router = llm_router
        self.skill_invoker = skill_invoker
        self._task_store: dict[UUID, AgentTask] = {}

    async def run_report(
        self,
        stock_symbols: list[str],
        report_id: UUID,
        user_id: UUID,
        include_community: bool = False,
        on_progress: Any = None,  # callback(agent_types, status, progress_pct)
    ) -> AgentContext:
        """Execute full report generation pipeline."""
        plan = REPORT_WITH_COMMUNITY_PLAN if include_community else REPORT_EXECUTION_PLAN
        context = AgentContext(
            stock_symbols=stock_symbols,
            report_id=report_id,
            user_id=user_id,
        )
        if self.skill_invoker is not None:
            context.metadata["skill_invoker"] = self.skill_invoker
        total_phases = len(plan)

        for phase_idx, agent_types in enumerate(plan):
            tasks = [
                AgentTask(agent_type=at, input_params={"stock_symbols": stock_symbols})
                for at in agent_types
                if at in self.agents
            ]
            # Execute phase (parallel within phase)
            await self._execute_phase(tasks, context)

            # Store results in context
            for task in tasks:
                if task.status == TaskStatus.COMPLETED and task.output_data:
                    context.results[task.agent_type] = task.output_data

            # Progress callback
            if on_progress:
                progress = (phase_idx + 1) / total_phases
                current_agents = [t.agent_type.value for t in tasks]
                await on_progress(current_agents, "completed", progress)

            # Check for critical failures
            failed = [t for t in tasks if t.status == TaskStatus.FAILED]
            if failed:
                # For data-gathering phase, allow partial results
                if phase_idx == 0:
                    context.metadata["partial_failure"] = [
                        {"agent": t.agent_type.value, "error": t.error_message}
                        for t in failed
                    ]
                else:
                    # Synthesis/report phase failure is critical
                    raise OrchestratorError(
                        f"Critical agent failure: {[t.agent_type.value for t in failed]}"
                    )

        return context

    async def run_chat_query(
        self,
        query: str,
        stock_symbols: list[str] | None,
        session_id: UUID,
        user_id: UUID,
    ) -> dict[str, Any]:
        """Execute agents needed to answer a chat query."""
        # Step 1: Classify query to determine which agents to invoke
        needed_agents = await self._classify_chat_query(query, stock_symbols)

        context = AgentContext(
            stock_symbols=stock_symbols or [],
            chat_session_id=session_id,
            user_id=user_id,
        )
        if self.skill_invoker is not None:
            context.metadata["skill_invoker"] = self.skill_invoker

        # Step 2: Run needed agents in parallel
        tasks = [
            AgentTask(
                agent_type=at,
                input_params={"query": query, "stock_symbols": stock_symbols or []},
            )
            for at in needed_agents
            if at in self.agents
        ]

        if tasks:
            await self._execute_phase(tasks, context)
            for task in tasks:
                if task.status == TaskStatus.COMPLETED and task.output_data:
                    context.results[task.agent_type] = task.output_data

        # Step 3: Generate final answer using LLM with agent results as context
        answer = await self._generate_chat_answer(query, context)
        return answer

    async def _execute_phase(
        self, tasks: list[AgentTask], context: AgentContext
    ) -> list[AgentTask]:
        """Execute a list of tasks in parallel with timeout and retry."""
        async def _run_single(task: AgentTask) -> AgentTask:
            agent = self.agents.get(task.agent_type)
            if not agent:
                task.status = TaskStatus.FAILED
                task.error_message = f"No agent registered for {task.agent_type}"
                return task

            # Determine LLM provider
            complexity = agent.get_llm_complexity()
            task.llm_provider = (
                LLMProvider.CLAUDE if complexity == "complex" else LLMProvider.VLLM
            )

            for attempt in range(self.MAX_RETRIES + 1):
                task.retry_count = attempt
                task.status = TaskStatus.RUNNING
                start_time = time.monotonic()

                try:
                    result = await asyncio.wait_for(
                        agent.execute(task, context),
                        timeout=self.TASK_TIMEOUT_SEC,
                    )
                    task.output_data = result
                    task.status = TaskStatus.COMPLETED
                    task.duration_ms = int((time.monotonic() - start_time) * 1000)
                    return task

                except asyncio.TimeoutError:
                    task.error_message = f"Timeout after {self.TASK_TIMEOUT_SEC}s"
                    task.status = TaskStatus.FAILED
                except AgentError as e:
                    task.error_message = str(e)
                    if not e.retryable or attempt >= self.MAX_RETRIES:
                        task.status = TaskStatus.FAILED
                        return task
                    # Exponential backoff before retry
                    await asyncio.sleep(2 ** attempt)
                except Exception as e:
                    task.error_message = f"Unexpected error: {str(e)}"
                    task.status = TaskStatus.FAILED
                    return task

                task.duration_ms = int((time.monotonic() - start_time) * 1000)

            return task

        # Run all tasks in parallel
        completed = await asyncio.gather(
            *[_run_single(t) for t in tasks],
            return_exceptions=False,
        )
        return list(completed)

    async def _classify_chat_query(
        self, query: str, stock_symbols: list[str] | None
    ) -> list[AgentType]:
        """Use vLLM to classify which agents are needed for a chat query."""
        classification_prompt = f"""Classify this stock market question. Which data sources are needed?
Query: {query}
Stock context: {stock_symbols or 'none'}

Return a JSON list from: ["financial", "news", "research", "community"]
Only include what's actually needed. Examples:
- "What is Samsung's PER?" -> ["financial"]
- "Any recent news about Hyundai?" -> ["news"]
- "Give me a full analysis of LG" -> ["financial", "news", "research"]
- "What do analysts say about SK Hynix?" -> ["research"]
"""
        response = await self.llm_router.completion(
            messages=[{"role": "user", "content": classification_prompt}],
            complexity=ComplexityLevel.SIMPLE,  # classification = simple task -> vLLM
            max_tokens=100,
        )
        try:
            agent_names = json.loads(response.content)
            return [AgentType(name) for name in agent_names if name in [e.value for e in AgentType]]
        except (json.JSONDecodeError, ValueError):
            # Fallback: use financial + news
            return [AgentType.FINANCIAL, AgentType.NEWS]

    async def _generate_chat_answer(
        self, query: str, context: AgentContext
    ) -> dict[str, Any]:
        """Generate final chat answer using agent results as context."""
        system_prompt = """You are StockPilot, a Korean stock market AI analyst.
Answer in Korean unless the user writes in English.
Base your answers on the provided data. Cite sources when possible.
If data is insufficient, say so clearly rather than guessing."""

        # Build context from agent results
        context_parts = []
        for agent_type, data in context.results.items():
            context_parts.append(
                f"=== {agent_type.value} agent results ===\n"
                f"{json.dumps(data, ensure_ascii=False, indent=2)}"
            )

        messages = [
            {
                "role": "user",
                "content": (
                    f"Based on the following data:\n\n{''.join(context_parts)}\n\n"
                    f"User question: {query}"
                ),
            }
        ]
        response = await self.llm_router.completion(
            messages=messages,
            complexity=ComplexityLevel.COMPLEX,  # synthesis = Claude
            system_prompt=system_prompt,
            max_tokens=2048,
        )
        return {
            "answer": response.content,
            "agents_invoked": [at.value for at in context.results.keys()],
            "sources": self._extract_sources(context),
            "tokens_used": response.tokens_used,
            "provider": response.provider,
        }

    def _extract_sources(self, context: AgentContext) -> list[str]:
        sources = []
        for agent_type, data in context.results.items():
            if "sources" in data:
                sources.extend(data["sources"])
        return sources


class OrchestratorError(Exception):
    pass
