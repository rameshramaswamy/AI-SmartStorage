import io
from typing import List, Tuple
from pdf2image import convert_from_bytes
from app.services.ocr.paddle_engine import PaddleOCREngine
from app.services.ocr.fallback_engine import FallbackOCREngine
import logging
import multiprocessing

logger = logging.getLogger(__name__)

class OCRService:
    def __init__(self):
        # Load Engines
        # We check for GPU availability via simple flag for now
        self.primary = PaddleOCREngine(use_gpu=False) 
        self.fallback = FallbackOCREngine()
        
        # Configurable Threshold
        self.CONFIDENCE_THRESHOLD = 0.85

    def process_document(self, file_bytes: bytes, mime_type: str) -> dict:
        """
        Main entry point. Returns dictionary of extracted data.
        """
        # 1. Pre-process: Convert to Images
        images = []
        if mime_type == "application/pdf":
            try:
                thread_count = max(1, multiprocessing.cpu_count() - 1)
                
                images = convert_from_bytes(
                    file_bytes, 
                    thread_count=thread_count,
                    fmt='jpeg' 
                )
            except Exception as e:
                logger.error(f"PDF Conversion failed: {e}")
                raise
        else:
            # Assume image/jpeg or png
            from PIL import Image
            images = [Image.open(io.BytesIO(file_bytes))]

        # 2. Run Primary Engine
        logger.info(f"Running Primary OCR on {len(images)} pages...")
        result = self.primary.extract(images)
        logger.info(f"Primary Confidence: {result.confidence:.4f}")

        # 3. Check Confidence & Run Fallback if needed
        final_source = "primary"
        if result.confidence < self.CONFIDENCE_THRESHOLD and result.confidence > 0:
            logger.info("Confidence below threshold. Triggering Fallback...")
            fallback_result = self.fallback.extract(images)
            
            # Logic: If fallback provides more text or is forced, use it.
            # Here we append it or replace it. Strategy depends on business rule.
            # We will note it in metadata.
            result.text += "\n\n--- Fallback Extraction ---\n" + fallback_result.text
            final_source = "hybrid"

        return {
            "text_content": result.text,
            "ocr_confidence": result.confidence,
            "page_count": len(images),
            "source_engine": final_source,
            "pages": result.pages
        }

# Singleton instance
ocr_service = OCRService()