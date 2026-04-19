from typing import Any

from .base import AgentType, AgentTask, AgentContext, BaseAgent, AgentError


class CommunityAgent(BaseAgent):
    """Analyzes stock forum discussions (optional)."""

    agent_type = AgentType.COMMUNITY

    def get_llm_complexity(self) -> str:
        return "simple"  # opinion classification uses the lightweight lane

    async def execute(self, task: AgentTask, context: AgentContext) -> dict[str, Any]:
        """
        Execute community sentiment analysis.

        Steps:
        1. Fetch recent community posts from DB
        2. Classify opinions (bullish/bearish/neutral) via the lightweight lane
        3. Extract key discussion topics

        Returns:
            dict with keys: sentiment_distribution, key_topics, notable_posts, sources
        """
        # TODO: Implement (optional - lowest priority)
        # 1. Query community posts table for each symbol (if implemented)
        # 2. Batch classify posts via self.llm_router (SIMPLE complexity)
        # 3. Aggregate: bullish/bearish/neutral counts, top topics
        # 4. Return structured community dict
        raise AgentError("CommunityAgent not yet implemented", retryable=False)
