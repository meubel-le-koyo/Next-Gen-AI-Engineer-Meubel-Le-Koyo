import time
import re
from typing import Optional, Dict, Any

class FAQCacheService:
    """
    Local in-memory cache for repeated FAQ queries.
    Saves LLM tokens and delivers sub-50ms latency.
    """
    def __init__(self, max_size: int = 500, ttl_seconds: int = 3600 * 24):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, Dict[str, Any]] = {}

    @staticmethod
    def normalize_key(query: str) -> str:
        # Lowercase, strip punctuation and extra spaces
        q = query.lower().strip()
        q = re.sub(r'[^\w\s]', '', q)
        return re.sub(r'\s+', ' ', q)

    def get(self, query: str) -> Optional[Dict[str, Any]]:
        key = self.normalize_key(query)
        entry = self._cache.get(key)
        if not entry:
            return None

        # Check TTL
        if time.time() - entry["timestamp"] > self.ttl_seconds:
            del self._cache[key]
            return None

        return entry["data"]

    def set(self, query: str, data: Dict[str, Any]) -> None:
        key = self.normalize_key(query)
        # Simple FIFO eviction if capacity exceeded
        # ponytail: in-memory dict eviction; upgrade to Redis if multiple workers
        if len(self._cache) >= self.max_size:
            oldest_key = next(iter(self._cache))
            del self._cache[oldest_key]

        self._cache[key] = {
            "timestamp": time.time(),
            "data": data
        }

    def clear(self) -> None:
        self._cache.clear()

# Singleton instance
faq_cache = FAQCacheService()
