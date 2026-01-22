# Redis-based Conversation History
import json
from typing import List, Dict
import redis.asyncio as redis
from app.core.config import settings

class ConversationMemory:
    def __init__(self):
        # Reuse the Redis URL from config
        self.redis_url = settings.REDIS_URL
        self.client = redis.from_url(self.redis_url, decode_responses=True)
        self.ttl = 86400 * 7  # Keep history for 7 days
        self.max_raw_messages = 10 

    def _key(self, project_id: str, user_id: str):
        return f"chat_history:{project_id}:{user_id}"

    async def add_message(self, project_id: str, user_id: str, role: str, content: str):
        """
        Add a message to the history.
        Role: 'user' or 'assistant'
        """
        key = self._key(project_id, user_id)
        message = json.dumps({"role": role, "content": content})
        
        # Push to right of list
        await self.client.rpush(key, message)
        # Refresh TTL
        await self.client.expire(key, self.ttl)
        
        # Trim history to last 20 messages to save context window
        await self.client.ltrim(key, -20, -1)

    async def get_history(self, project_id: str, user_id: str) -> List[Dict[str, str]]:
        """
        Retrieve chat history.
        """
        key = self._key(project_id, user_id)
        raw_messages = await self.client.lrange(key, 0, -1)
        return [json.loads(msg) for msg in raw_messages]

memory_service = ConversationMemory()