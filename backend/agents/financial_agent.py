from typing import Any

from .base import AgentType, AgentTask, AgentContext, BaseAgent, AgentError


class FinancialAgent(BaseAgent):
    """Fetches and analyzes financial statements from DART API."""

    agent_type = AgentType.FINANCIAL

    def get_llm_complexity(self) -> str:
        return "complex"  # financial analysis uses the higher-reasoning lane

    async def execute(self, task: AgentTask, context: AgentContext) -> dict[str, Any]:
        """
        Execute financial data gathering and analysis.

        Steps:
        1. Fetch latest financial statements from DB (cached from DART)
        2. Calculate key ratios and trends (YoY, QoQ)
        3. Use LLM to generate financial analysis narrative

        Returns:
            dict with keys: analysis, key_metrics, trends, sources
        """
        # TODO: Implement
        # 1. Query financial_statements table for each symbol in context.stock_symbols
        # 2. Compute YoY revenue growth, operating margin trends, ROE/ROA
        # 3. Build prompt with financial data and call self.llm_router.completion()
        # 4. Return structured analysis dict
        raise AgentError("FinancialAgent not yet implemented", retryable=False)
