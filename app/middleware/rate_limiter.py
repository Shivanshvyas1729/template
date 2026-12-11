import hashlib
import time
import uuid

from upstash_redis import Redis

from app.config import settings

# Cached singleton Redis client so connections are reused across requests
_redis_client: Redis | None = None


def get_redis_client() -> Redis | None:
    # Lazily initialize Redis; return None if unconfigured so local dev works without Redis
    global _redis_client
    if not settings.redis_url or not settings.redis_token:
        return None
    if _redis_client is None:
        _redis_client = Redis(url=settings.redis_url, token=settings.redis_token)
    return _redis_client


# Atomic Lua script: evict expired entries, check limit, and record only if allowed
SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window_start = tonumber(ARGV[2])
local max_requests = tonumber(ARGV[3])
local window_seconds = tonumber(ARGV[4])
local member = ARGV[5]

redis.call('ZREMRANGEBYSCORE', key, 0, window_start)
local current_count = redis.call('ZCARD', key)

if current_count < max_requests then
    redis.call('ZADD', key, now, member)
    redis.call('EXPIRE', key, window_seconds)
    return {1, current_count + 1}
else
    return {0, current_count}
end
"""

SLIDING_WINDOW_SHA = hashlib.sha1(SLIDING_WINDOW_LUA.encode("utf-8")).hexdigest()


class RateLimiter:
    # Sliding-window rate limiter backed by Redis (fails open if Redis is unconfigured)
    def __init__(self, max_requests: int, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds

    def is_allowed(self, key: str) -> tuple[bool, int, int]:
        client = get_redis_client()
        if client is None:
            return True, self.max_requests, 0

        now = time.time()
        window_start = now - self.window_seconds
        member = f"{now}:{uuid.uuid4().hex}"
        args = [
            str(now),
            str(window_start),
            str(self.max_requests),
            str(self.window_seconds),
            member,
        ]

        try:
            result = client.evalsha(SLIDING_WINDOW_SHA, keys=[key], args=args)
        except Exception as exc:
            if "NOSCRIPT" in str(exc):
                result = client.eval(SLIDING_WINDOW_LUA, keys=[key], args=args)
            else:
                raise

        allowed = bool(result[0])
        request_count = int(result[1])
        remaining = max(0, self.max_requests - request_count)
        return allowed, remaining, request_count


def is_allowed_ip(
    ip: str, route: str, limit: int, window_seconds: int
) -> tuple[bool, int, int]:
    # Strict per-IP rate limit for public routes (e.g., /auth/login, /auth/register)
    limiter = RateLimiter(max_requests=limit, window_seconds=window_seconds)
    return limiter.is_allowed(f"rate_limit:ip:{ip}:{route}")


def is_allowed_user(
    user_id: str, limit: int = 20, window_seconds: int = 60
) -> tuple[bool, int, int]:
    # Standard per-user rate limit for authenticated endpoints
    limiter = RateLimiter(max_requests=limit, window_seconds=window_seconds)
    return limiter.is_allowed(f"rate_limit:user:{user_id}")
