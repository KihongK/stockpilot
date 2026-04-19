from typing import Any

from .base import AgentType, AgentTask, AgentContext, BaseAgent, AgentError


class ReportAgent(BaseAgent):
    """Generates the final structured report document."""

    agent_type = AgentType.REPORT

    def get_llm_complexity(self) -> str:
        return "complex"  # report generation uses the higher-reasoning lane

    def get_required_context(self) -> list[AgentType]:
        return [AgentType.ANALYST]

    async def execute(self, task: AgentTask, context: AgentContext) -> dict[str, Any]:
        """
        Execute final report generation.

        Steps:
        1. Take analyst insights + raw agent data
        2. Generate structured report JSON (matching ReportContent schema)
        3. Generate markdown version

        Returns:
            dict with keys: content (ReportContent), content_markdown
        """
        # TODO: Implement
        # 1. Gather analyst output from context.results[AgentType.ANALYST]
        # 2. Build report generation prompt with all available data
        # 3. Call self.llm_router (COMPLEX) to generate structured JSON report
        # 4. Validate output against ReportContent schema
        # 5. Generate markdown version from structured content
        # 6. Return { "content": {...}, "content_markdown": "..." }
        raise AgentError("ReportAgent not yet implemented", retryable=False)
