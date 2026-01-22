import json
from app.services.llm.client import llm_client
import logging

logger = logging.getLogger(__name__)

NER_PROMPT = """
Analyze the following document text and extract key entities.
Return JSON ONLY. Format:
[
  {"text": "Entity Name", "label": "PERSON | ORGANIZATION | LOCATION | DATE | CONCEPT"}
]

Text:
{text}
"""

class EntityExtractor:
    async def extract(self, text: str) -> list:
        # We only analyze the first 2000 chars to get the "Gist" of the document
        short_text = text[:2000]
        
        messages = [{"role": "user", "content": NER_PROMPT.format(text=short_text)}]
        
        try:
            # Force JSON mode logic (if supported by model) or just parse
            response = await llm_client.generate(messages, temperature=0.0)
            
            # Basic cleanup to ensure JSON
            clean_json = response.replace("```json", "").replace("```", "").strip()
            entities = json.loads(clean_json)
            return entities
        except Exception as e:
            logger.warning(f"Entity Extraction failed: {e}")
            return []

entity_extractor = EntityExtractor()