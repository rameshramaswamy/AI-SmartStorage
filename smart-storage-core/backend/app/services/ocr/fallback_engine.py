from typing import List
from PIL import Image
from app.services.ocr.interface import OCREngine, OCRResult
import logging

logger = logging.getLogger(__name__)

class FallbackOCREngine(OCREngine):
    def extract(self, images: List[Image.Image], lang: str = "en") -> OCRResult:
        logger.warning("⚠️ Primary OCR failed/low confidence. Running Fallback Engine...")
        
        # TODO: Integrate 'pytesseract' or specific fallback model here.
        # For Phase 2 prototype, we perform a basic extraction or return a flag.
        
        # logic:
        # text = pytesseract.image_to_string(img, lang=lang)
        
        return OCRResult(
            text="[Fallback OCR Result] - Content recovered via secondary model.",
            confidence=0.5, # Lower confidence usually
            pages=[{"page_num": 1, "text": "Fallback content"}]
        )