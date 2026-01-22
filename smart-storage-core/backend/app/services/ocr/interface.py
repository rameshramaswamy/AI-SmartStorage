from abc import ABC, abstractmethod
from typing import List, Tuple, Any
from PIL import Image

class OCRResult:
    def __init__(self, text: str, confidence: float, pages: List[dict]):
        self.text = text
        self.confidence = confidence
        self.pages = pages  # Detailed layout info per page

class OCREngine(ABC):
    @abstractmethod
    def extract(self, images: List[Image.Image], lang: str = "en") -> OCRResult:
        """
        Extract text from a list of PIL Images.
        Returns OCRResult.
        """
        pass