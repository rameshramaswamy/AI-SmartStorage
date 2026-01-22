from typing import List
from langchain.schema import Document
from flashrank import Ranker, RerankRequest
from app.core.config import settings
import logging
from concurrent.futures import ThreadPoolExecutor
import asyncio

logger = logging.getLogger(__name__)

class RerankingService:
    _instance = None

    def __init__(self):
        # Thread pool for CPU bound tasks
        self.executor = ThreadPoolExecutor(max_workers=2) 

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            # Loads a lightweight Cross-Encoder model (~40MB)
            logger.info("⚖️ Loading Reranking Model (Nano-BERT)...")
            cls._instance = Ranker(model_name="ms-marco-TinyBERT-L-2-v2", cache_dir="/tmp/flashrank")
        return cls._instance
    
    async def rerank_async(self, query: str, docs: List[Document], top_k: int = 5) -> List[Document]:
        """
        Async wrapper that runs the blocking rerank() in a separate thread.
        """
        loop = asyncio.get_running_loop()
        
        # Pass the synchronous method to the executor
        # We use a lambda or partial to pass arguments
        return await loop.run_in_executor(
            self.executor, 
            lambda: self.rerank(query, docs, top_k)
        )

    def rerank(self, query: str, docs: List[Document], top_k: int = 5) -> List[Document]:
        if not docs:
            return []
            
        ranker = self.get_instance()
        
        # Format for FlashRank
        passages = [
            {"id": str(i), "text": d.page_content, "meta": d.metadata} 
            for i, d in enumerate(docs)
        ]
        
        request = RerankRequest(query=query, passages=passages)
        results = ranker.rerank(request)
        
        # Sort by Score & Slice
        # Flashrank returns sorted list, but let's be safe
        results.sort(key=lambda x: x["score"], reverse=True)
        top_results = results[:top_k]
        
        # Reconstruct LangChain Documents
        final_docs = []
        for res in top_results:
            # Filter low relevance garbage (Score threshold)
            if res["score"] < 0.2: 
                continue
                
            final_docs.append(Document(
                page_content=res["text"],
                metadata=res["meta"]
            ))
            
        logger.info(f"Reranked {len(docs)} -> {len(final_docs)} documents.")
        return final_docs

reranker_service = RerankingService()