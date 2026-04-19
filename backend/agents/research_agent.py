from typing import Any

from .base import AgentType, AgentTask, AgentContext, BaseAgent, AgentError


class ResearchAgent(BaseAgent):
    """Retrieves and summarizes brokerage reports using RAG."""

    agent_type = AgentType.RESEARCH

    def get_llm_complexity(self) -> str:
        return "complex"  # RAG synthesis uses the higher-reasoning lane

    async def execute(self, task: AgentTask, context: AgentContext) -> dict[str, Any]:
        """
        Execute RAG-based brokerage report research.

        Steps:
        1. Query Qdrant for relevant brokerage report chunks (BGE-M3 embeddings)
        2. Retrieve matching brokerage_reports metadata from PostgreSQL
        3. Use the aligned LLM runtime to synthesize findings from retrieved chunks

        Returns:
            dict with keys: consensus, target_prices, key_opinions, sources
        """
        # TODO: Implement
        # 1. Build query embedding from stock_symbols using embedding_service
        # 2. Search Qdrant "brokerage_reports" collection (top_k=10)
        # 3. Fetch corresponding metadata from brokerage_reports table
        # 4. Build RAG prompt with retrieved chunks and call self.llm_router (COMPLEX)
        # 5. Parse consensus, average target price, opinion distribution
        # 6. Return structured research dict
        raise AgentError("ResearchAgent not yet implemented", retryable=False)
