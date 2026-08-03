import logging
from collections.abc import Callable
from typing import Any

import pybreaker
import redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)

_RELEASE_LOCK_LUA = """
if redis.call('get', KEYS[1]) == ARGV[1] then
  return redis.call('del', KEYS[1])
else
  return 0
end
"""


class _CircuitListener(pybreaker.CircuitBreakerListener):
    """Log on circuit state transitions only (no per-request log spam)."""

    def state_change(self, cb: object, old_state: object, new_state: object) -> None:
        logger.warning(
            "Redis circuit breaker: %s -> %s",
            type(old_state).__name__,
            type(new_state).__name__,
        )


def _call(breaker: pybreaker.CircuitBreaker, fn: Callable[[], Any]) -> Any:
    """Run a Redis op through the circuit breaker; degrade on failure/open."""
    try:
        return breaker.call(fn)
    except pybreaker.CircuitBreakerError:
        return None
    except (RedisError, OSError):
        return None


class RedisKVStore:
    """Redis key/value adapter. Best-effort: on connection errors every
    operation degrades gracefully (get -> None) so the API keeps working when
    Redis is unavailable. Shares the pybreaker circuit with the lock adapter."""

    def __init__(self, client: redis.Redis, breaker: pybreaker.CircuitBreaker) -> None:
        self._client = client
        self._breaker = breaker

    def get(self, key: str) -> str | None:
        result = _call(self._breaker, lambda: self._client.get(key))
        return result if isinstance(result, str) else None

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        _call(self._breaker, lambda: self._client.set(key, value, ex=ttl_seconds))

    def delete(self, key: str) -> None:
        _call(self._breaker, lambda: self._client.delete(key))

    def incr(self, key: str) -> int:
        result = _call(self._breaker, lambda: self._client.incr(key))
        return int(result or 0)

    def close(self) -> None:
        self._client.close()

    def healthy(self) -> bool:
        return _call(self._breaker, lambda: self._client.ping()) is not None


class RedisDistributedLock:
    """Redis distributed lock via ``SET NX PX`` + Lua release (only the holder
    can release, so a slow/old worker can never delete another's lock)."""

    def __init__(self, client: redis.Redis, breaker: pybreaker.CircuitBreaker) -> None:
        self._client = client
        self._breaker = breaker

    def acquire(self, key: str, token: str, ttl_ms: int) -> bool | None:
        # True = acquired, False = held by someone else, None = unavailable.
        try:
            result = self._breaker.call(lambda: self._client.set(key, token, nx=True, px=ttl_ms))
        except (pybreaker.CircuitBreakerError, RedisError, OSError):
            return None
        # redis-py ``SET NX`` returns True when the key was set and None when
        # it already exists (someone else holds the lock). None here means
        # "not acquired", NOT "store unavailable", or we'd stampede.
        return result is not None

    def release(self, key: str, token: str) -> None:
        _call(self._breaker, lambda: self._client.eval(_RELEASE_LOCK_LUA, 1, key, token))


def build_redis_adapters(
    url: str,
    *,
    client: redis.Redis | None = None,
    fail_max: int = 2,
    reset_timeout: float = 5.0,
) -> tuple[RedisKVStore, RedisDistributedLock]:
    """Create a KV store and lock sharing one client and one circuit breaker."""
    if client is None:
        client = redis.Redis.from_url(
            url,
            decode_responses=True,
            socket_timeout=1,
            socket_connect_timeout=1,
        )
    breaker = pybreaker.CircuitBreaker(
        fail_max=fail_max,
        reset_timeout=reset_timeout,
        listeners=[_CircuitListener()],
    )
    return RedisKVStore(client, breaker), RedisDistributedLock(client, breaker)
