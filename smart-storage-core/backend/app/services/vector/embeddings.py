from langchain_community.embeddings import HuggingFaceEmbeddings
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class EmbeddingService:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            logger.info(f"📥 Loading Embedding Model: {settings.EMBEDDING_MODEL_NAME}...")
            # Normalize embeddings ensures cosine similarity works correctly
            cls._instance = HuggingFaceEmbeddings(
                model_name=settings.EMBEDDING_MODEL_NAME,
                model_kwargs={'device': 'cpu'}, # Change to 'cuda' if GPU available
                encode_kwargs={'normalize_embeddings': True}
            )
            logger.info("✅ Embedding Model Loaded.")
        return cls._instance

# Usage: embedding_model = EmbeddingService.get_instance()