import tiktoken
from typing import List, Dict
from app.core.config import settings

class TokenManager:
    def __init__(self):
        # Use cl100k_base for Llama 3 / OpenAI models
        self.encoder = tiktoken.get_encoding("cl100k_base")
        # Reserve 1000 tokens for the Answer generation
        self.max_input_tokens = settings.MAX_CONTEXT_TOKENS - 1000 

    def count_tokens(self, text: str) -> int:
        return len(self.encoder.encode(text))

    def truncate_history(self, history: List[Dict[str, str]], system_tokens: int, context_tokens: int) -> List[Dict[str, str]]:
        """
        Dynamically removes oldest chat messages if the prompt is too large.
        """
        available = self.max_input_tokens - system_tokens - context_tokens
        
        if available < 0:
            # Panic mode: Context is too huge.
            # We must return empty history and likely rely on the caller to Trim context
            return []

        current_tokens = sum([self.count_tokens(m["content"]) for m in history])
        
        while current_tokens > available and history:
            removed = history.pop(0) # Remove oldest
            current_tokens -= self.count_tokens(removed["content"])
            
        return history

token_manager = TokenManager()