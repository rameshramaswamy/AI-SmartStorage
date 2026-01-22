# vLLM / OpenAI Compatible Client
from openai import AsyncOpenAI
from typing import AsyncGenerator, List, Dict, Any
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class LLMClient:
    def __init__(self):
        # Initialize Async Client
        # We point this to our internal K8s Service (vLLM)
        self.client = AsyncOpenAI(
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_API_BASE
        )
        self.model = settings.LLM_MODEL_NAME

    async def generate_stream(
        self, 
        messages: List[Dict[str, str]], 
        temperature: float = 0.1
    ) -> AsyncGenerator[str, None]:
        """
        Stream response token by token.
        """
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                stream=True,
                max_tokens=1024
            )
            
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"LLM Inference Failed: {e}")
            yield f" [Error: AI Service Unavailable - {str(e)}]"

    async def generate(
        self, 
        messages: List[Dict[str, str]], 
        temperature: float = 0.1
    ) -> str:
        """
        Non-streaming generation.
        """
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                stream=False
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM Inference Failed: {e}")
            raise e

llm_client = LLMClient()