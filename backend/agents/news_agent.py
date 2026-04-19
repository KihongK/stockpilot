from typing import Any

from .base import AgentType, AgentTask, AgentContext, BaseAgent, AgentError


class NewsAgent(BaseAgent):
    """Collects and analyzes news sentiment."""

    agent_type = AgentType.NEWS

    def get_llm_complexity(self) -> str:
        return "simple"  # sentiment analysis uses the lightweight lane

    async def execute(self, task: AgentTask, context: AgentContext) -> dict[str, Any]:
        """
        Execute news collection and sentiment analysis.

        Steps:
        1. Query recent news from DB (cached from Naver)
        2. Run lightweight sentiment analysis on each article
        3. Aggregate sentiment scores

        Returns:
            dict with keys: articles, sentiment_summary, key_topics, sources
        """
        # TODO: Implement
        # 1. Query news_articles table for each symbol in context.stock_symbols (last 7 days)
        # 2. For unprocessed articles, run sentiment via self.llm_router (SIMPLE complexity)
        # 3. Aggregate: average score, label distribution, top keywords
        # 4. Return structured sentiment dict
        raise AgentError("NewsAgent not yet implemented", retryable=False)
