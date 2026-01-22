import asyncio
import logging
from typing import AsyncGenerator, List, Dict, Any

from tenacity import retry, stop_after_attempt, wait_fixed
from langchain.schema import Document

from app.services.vector.store import vector_store_manager
from app.services.llm.client import llm_client
from app.services.rag.memory import memory_service
from app.services.rag.prompts import build_system_prompt
from app.services.rag.reranker import reranker_service
from app.services.llm.token_manager import token_manager
from app.services.rag.citation import citation_parser
from app.services.rag.query_expander import query_expander
from app.services.rag.reorder import context_reorder

logger = logging.getLogger(__name__)

class RAGEngine:
    
    def _fused_results(self, vector_docs: List[Document], bm25: Any, query: str, top_k: int = 5) -> List[Document]:
        """
        Reciprocal Rank Fusion (RRF) algorithm to merge Vector and Keyword results.
        """
        if not bm25:
            return vector_docs[:top_k]

        # 1. Get BM25 Results
        tokenized_query = query.split()
        # Retrieve slightly more to allow for intersection
        bm25_docs = bm25.get_top_n(tokenized_query, list(vector_docs), n=top_k*2)
        
        # 2. Score & Fuse
        doc_scores = {}
        
        # Helper to process a list
        def process_list(docs_list):
            for rank, doc in enumerate(docs_list):
                # Use page content as a simplified ID/Hash for deduplication & scoring
                # In a real DB, use doc.metadata['id'] or UUID
                doc_id = hash(doc.page_content) 
                if doc_id not in doc_scores: 
                    doc_scores[doc_id] = {"score": 0, "doc": doc}
                # RRF Formula: 1 / (k + rank), k=60 is standard
                doc_scores[doc_id]["score"] += 1 / (60 + rank)

        process_list(vector_docs)
        process_list(bm25_docs)

        # 3. Sort by RRF Score
        sorted_items = sorted(doc_scores.values(), key=lambda x: x["score"], reverse=True)
        
        # 4. Return Top K Documents
        return [item["doc"] for item in sorted_items[:top_k]]

    @retry(stop=stop_after_attempt(2), wait=wait_fixed(1))
    async def _retrieve_and_rank(self, project_id: str, query: str) -> List[Document]:
        """
        Multi-stage Retrieval Pipeline:
        1. Query Expansion (LLM)
        2. Parallel Search (Vector + Hybrid)
        3. Reciprocal Rank Fusion (Merging)
        4. Cross-Encoder Reranking (Precision)
        5. Context Reordering (Attention Optimization)
        """
        # 1. Expand Query (Multi-Query)
        queries = await query_expander.expand(query)
        logger.info(f"Searching with queries: {queries}")

        # Load Indexes
        vector_store, bm25 = vector_store_manager.load_hybrid_index(project_id)
        
        # 2. Parallel Vector Search for all query variations
        async def run_search(q):
            # Run blocking FAISS call in thread if needed, or await directly if fast enough
            # k=20 ensures high recall before reranking
            return vector_store.similarity_search(q, k=20)

        results_list = await asyncio.gather(*[run_search(q) for q in queries])
        
        # Flatten and Deduplicate Results
        seen_hashes = set()
        unique_vector_docs = []
        for res_batch in results_list:
            for doc in res_batch:
                doc_hash = hash(doc.page_content)
                if doc_hash not in seen_hashes:
                    seen_hashes.add(doc_hash)
                    unique_vector_docs.append(doc)
        
        logger.info(f"Retrieved {len(unique_vector_docs)} unique candidates from Vector Store.")

        # 3. Hybrid Fusion with BM25 (on original query)
        # We fuse the vector candidates with keyword matches from the *original* query
        # to ensure exact ID/Term matches aren't lost by query expansion noise.
        candidates = self._fused_results(unique_vector_docs, bm25, query, top_k=15)

        # 4. Rerank (High Precision Cross-Encoder)
        # Filters top-15 down to top-5 most semantically relevant
        ranked_docs = await reranker_service.rerank_async(query, candidates, top_k=5)
        
        # 5. Reorder (Lost-in-the-middle Fix)
        final_docs = context_reorder.reorder_documents(ranked_docs)
        
        return final_docs

    async def chat_stream(self, project_id: str, user_id: str, query: str) -> AsyncGenerator[str, None]:
        """
        End-to-End RAG Generator
        """
        # 1. Retrieval
        try:
            docs = await self._retrieve_and_rank(project_id, query)
        except Exception as e:
            logger.error(f"Retrieval pipeline failed: {e}")
            docs = []

        # 2. Memory Context
        summary, history_msgs = await memory_service.get_context(project_id, user_id)

        # 3. Prompt Construction
        # Format sources for the LLM
        formatted_context = citation_parser.format_docs_for_prompt(docs)
        
        # Build System Prompt with XML Tags (Safety)
        system_content = build_system_prompt(docs, summary)
        
        # 4. Token Safety Check
        sys_tokens = token_manager.count_tokens(system_content)
        ctx_tokens = token_manager.count_tokens(str(history_msgs))
        
        # Truncate history if exceeding context window
        safe_history = token_manager.truncate_history(history_msgs, sys_tokens, ctx_tokens)
        
        # 5. Message Assembly
        messages = [{"role": "system", "content": system_content}]
        messages.extend(safe_history)
        messages.append({"role": "user", "content": query})

        # 6. Stream Response
        full_response = ""
        
        # [Header]: Send sources first for UI parsing
        unique_sources = list(set([d.metadata.get('filename', 'Unknown') for d in docs]))
        yield f"__SOURCES__:{unique_sources}\n" 

        try:
            async for token in llm_client.generate_stream(messages):
                full_response += token
                yield token
        except Exception as e:
            logger.error(f"LLM Generation interrupted: {e}")
            yield "\n[Error: AI Service Interrupted]"
            return

        # 7. Post-Processing (Background Memory Update)
        if full_response:
            # We await here for data consistency, but in high-load this can be 
            # offloaded entirely to a background queue
            await memory_service.add_message(project_id, user_id, "user", query)
            await memory_service.add_message(project_id, user_id, "assistant", full_response)
            
            # Fire & Forget Summarization
            asyncio.create_task(memory_service.prune_and_summarize(project_id, user_id))

rag_engine = RAGEngine()