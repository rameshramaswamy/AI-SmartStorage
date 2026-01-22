import sys
import os
# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from PIL import Image, ImageDraw, ImageFont
import io
from app.services.ocr.service import ocr_service

def create_dummy_image():
    """Creates an image with text for testing"""
    img = Image.new('RGB', (400, 100), color = (255, 255, 255))
    d = ImageDraw.Draw(img)
    # Default font
    d.text((10,10), "Hello Smart Storage AI", fill=(0,0,0))
    d.text((10,40), "CONFIDENTIAL DOCUMENT", fill=(0,0,0))
    
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    return img_byte_arr.getvalue()

def test_ocr():
    print("--- 👁️ Testing OCR Engine (PaddleOCR) ---")
    
    # 1. Create Data
    print("1. Generating test image...")
    image_bytes = create_dummy_image()
    
    # 2. Run Service
    print("2. Running OCR Service (This triggers model download on first run)...")
    try:
        result = ocr_service.process_document(image_bytes, "image/png")
        
        print("\n✅ Extraction Successful!")
        print(f"   Confidence: {result['ocr_confidence']}")
        print(f"   Text Found:\n   ---\n{result['text_content']}\n   ---")
        
        if "Smart Storage" in result['text_content']:
             print("🎉 Validated: Correct text detected.")
        else:
             print("⚠️ Warning: Text mismatch.")
             
    except Exception as e:
        print(f"❌ OCR Failed: {e}")
        print("Tip: Ensure 'libgl1' and 'poppler-utils' are installed on your system.")

if __name__ == "__main__":
    test_ocr()