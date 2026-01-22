import redis
import logging
from contextlib import contextmanager
from app.core.config import settings

logger = logging.getLogger(__name__)

class RedisLockManager:
    def __init__(self):
        # Use the existing Redis URL from settings
        # Ensure your settings.REDIS_URL is correctly populated in config.py
        self.redis_url = os.getenv("REDIS_URL", "redis://:SecureRedis123!@localhost:6379/0")
        self.client = redis.from_url(self.redis_url)

    @contextmanager
    def acquire_lock(self, lock_name: str, timeout: int = 60, blocking_timeout: int = 30):
        """
        Distributed Lock Context Manager.
        - lock_name: Unique resource identifier (e.g., project_uuid)
        - timeout: Max time to hold lock before auto-release (prevent deadlocks)
        - blocking_timeout: Max time to wait for lock
        """
        lock = self.client.lock(
            f"lock:{lock_name}", 
            timeout=timeout, 
            blocking_timeout=blocking_timeout
        )
        
        have_lock = False
        try:
            have_lock = lock.acquire(blocking=True)
            if have_lock:
                logger.debug(f"🔒 Acquired lock: {lock_name}")
                yield
            else:
                logger.warning(f"⏳ Could not acquire lock: {lock_name}")
                raise Exception(f"Resource busy: {lock_name}")
        finally:
            if have_lock:
                try:
                    lock.release()
                    logger.debug(f"🔓 Released lock: {lock_name}")
                except redis.exceptions.LockError:
                    # Lock might have expired automatically
                    pass

lock_manager = RedisLockManager()