import logging
import json
import time

rag_logger = logging.getLogger("rag_trace")
rag_logger.setLevel(logging.INFO)
# Ensure this writes to a separate file or stdout with a tag

def log_rag_trace(project_id: str, user_id: str, query: str, docs: list, response: str, latency: float):
    """
    Structured logging for AI Audit trails.
    """
    entry = {
        "event": "rag_generation",
        "project_id": project_id,
        "user_id": user_id,
        "query": query,
        "retrieved_docs": [d.metadata.get('filename') for d in docs],
        "doc_scores": [d.metadata.get('score', 0) for d in docs] if docs else [], # Only if reranker adds scores
        "response_length": len(response),
        "latency_ms": round(latency * 1000, 2)
    }
    rag_logger.info(json.dumps(entry))