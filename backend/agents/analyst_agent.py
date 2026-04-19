from typing import Any

from .base import AgentType, AgentTask, AgentContext, BaseAgent, AgentError


class AnalystAgent(BaseAgent):
    """Synthesizes results from all other agents into insights."""

    agent_type = AgentType.ANALYST

    def get_llm_complexity(self) -> str:
        return "complex"  # synthesis uses the higher-reasoning lane

    def get_required_context(self) -> list[AgentType]:
        return [AgentType.FINANCIAL, AgentType.NEWS, AgentType.RESEARCH]

    async def execute(self, task: AgentTask, context: AgentContext) -> dict[str, Any]:
        """
        Execute cross-agent synthesis into investment insights.

        Steps:
        1. Gather all results from context.results
        2. Identify corroborating / conflicting signals
        3. Generate risk assessment
        4. Derive investment insights

        Returns:
            dict with keys: insights, risk_assessment, signal_alignment, recommendation
        """
        # TODO: Implement
        # 1. Extract financial, news, research (and optionally community) from context.results
        # 2. Build synthesis prompt with all agent outputs
        # 3. Call self.llm_router (COMPLEX) to generate unified analysis
        # 4. Parse: signal alignment (bull/neutral/bear), risk factors, investment thesis
        # 5. Return structured insights dict
        raise AgentError("AnalystAgent not yet implemented", retryable=False)
