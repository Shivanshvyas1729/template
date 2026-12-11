import hashlib
import json
import threading
import time
from typing import Any

from app.middleware.rate_limiter import get_redis_client


class CacheService:
    # Generic TTL cache: uses Upstash Redis when configured, else thread-safe in-memory dict
    def __init__(self) -> None:
        self._memory: dict[str, tuple[float, str]] = {}
        self._lock = threading.RLock()

    @staticmethod
    def make_key(namespace: str, payload: dict[str, Any] | str) -> str:
        # Build a deterministic SHA-256 cache key so identical inputs always match
        raw = json.dumps(payload, sort_keys=True) if isinstance(payload, dict) else payload
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        return f"{namespace}:{digest}"

    def get(self, key: str) -> Any | None:
        client = get_redis_client()
        if client is not None:
            try:
                raw = client.get(key)
                return json.loads(raw) if raw is not None else None
            except Exception:
                pass

        with self._lock:
            entry = self._memory.get(key)
            if entry is None:
                return None
            expires_at, raw = entry
            if expires_at < time.time():
                del self._memory[key]
                return None
            return json.loads(raw)

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        raw = json.dumps(value)
        client = get_redis_client()
        if client is not None:
            try:
                client.set(key, raw, ex=ttl_seconds)
                return
            except Exception:
                pass

        with self._lock:
            self._memory[key] = (time.time() + ttl_seconds, raw)

    def delete(self, key: str) -> None:
        # Invalidate cached data after a create/update/delete operation
        client = get_redis_client()
        if client is not None:
            try:
                client.delete(key)
            except Exception:
                pass
        with self._lock:
            self._memory.pop(key, None)


# Shared singleton cache instance
cache = CacheService()
