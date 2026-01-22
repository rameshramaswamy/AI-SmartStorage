from typing import List
from app.services.llm.client import llm_client
import logging
import re

logger = logging.getLogger(__name__)

EXPANSION_PROMPT = """
You are a helpful assistant that generates multiple search queries based on a single input query.
Generate 3 variations of the following user question to retrieve relevant documents from a vector database.
Focus on synonyms, domain-specific terms, and acronyms.
Do not answer the question. Just list the queries.

User Question: {question}

Output (3 queries, one per line):
"""

class QueryExpander:
    async def expand(self, query: str) -> List[str]:
        """
        Generates 3 variations of the query.
        Returns list including original query.
        """
        # Short circuit for very short queries to avoid waste
        if len(query.split()) < 2:
            return [query]

        messages = [{"role": "user", "content": EXPANSION_PROMPT.format(question=query)}]
        
        try:
            # Low temp for deterministic variations
            response = await llm_client.generate(messages, temperature=0.2)
            
            # Parse lines
            variations = [line.strip("- ").strip() for line in response.split("\n") if line.strip()]
            
            # Add original query and deduplicate
            final_queries = list(set([query] + variations))
            
            logger.info(f"Expanded '{query}' to: {final_queries}")
            return final_queries[:4] # Cap at 4 total
            
        except Exception as e:
            logger.warning(f"Query expansion failed: {e}")
            return [query]

query_expander = QueryExpander()