from celery.signals import worker_process_init
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

@worker_process_init.connect
def init_worker_process(**kwargs):
    """
    This runs when a Worker Child Process starts.
    We load the heavy models here.
    """
    logger.info("⚡ Worker Process Initializing: Pre-loading AI Models...")
    
    try:
        # 1. Pre-load Embedding Model (CPU/GPU)
        from app.services.vector.embeddings import EmbeddingService
        EmbeddingService.get_instance() # Forces load
        logger.info("✅ Embedding Model Loaded into RAM")
        
        # 2. Pre-load OCR Engine (GPU)
        # Only load if this worker is assigned to the 'ocr_queue'
        # (This logic depends on how you launch celery, checking argv helps)
        import sys
        if "ocr_queue" in sys.argv or "worker-ocr" in settings.PROJECT_NAME: 
            from app.services.ocr.service import ocr_service
            # Accessing the property triggers the load
            _ = ocr_service.primary 
            logger.info("✅ PaddleOCR Model Loaded into GPU VRAM")
            
    except Exception as e:
        logger.error(f"❌ Failed to pre-load models: {e}")