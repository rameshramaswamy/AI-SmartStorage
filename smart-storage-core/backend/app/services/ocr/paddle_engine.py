from typing import List
import numpy as np
from paddleocr import PaddleOCR
from PIL import Image
from app.services.ocr.interface import OCREngine, OCRResult
import logging

logger = logging.getLogger(__name__)

class PaddleOCREngine(OCREngine):
    def __init__(self, use_gpu: bool = False):
        # Initialize PaddleOCR once. 
        # In production, cache this instance or run in a persistent worker process.
        logger.info(f"Initializing PaddleOCR (GPU={use_gpu})...")
        self.ocr = PaddleOCR(
            use_angle_cls=True, 
            lang='vi', # Default to Vietnamese support (covers English too)
            use_gpu=use_gpu,
            show_log=False
        )

    def extract(self, images: List[Image.Image], lang: str = "vi") -> OCRResult:
        full_text = []
        total_conf = 0.0
        line_count = 0
        page_details = []

        for i, img in enumerate(images):
            # Convert PIL to Numpy array (RGB)
            img_np = np.array(img)
            
            # Run Inference
            # result structure: [[[[x1,y1],[x2,y2]...], (text, confidence)], ...]
            result = self.ocr.ocr(img_np, cls=True)
            
            page_text = ""
            if result and result[0]:
                for line in result[0]:
                    text_content = line[1][0]
                    confidence = line[1][1]
                    
                    page_text += text_content + "\n"
                    total_conf += confidence
                    line_count += 1
            
            full_text.append(page_text)
            page_details.append({
                "page_num": i + 1,
                "text": page_text
            })

        # Calculate Average Confidence
        avg_conf = (total_conf / line_count) if line_count > 0 else 0.0
        
        return OCRResult(
            text="\n".join(full_text),
            confidence=avg_conf,
            pages=page_details
        )