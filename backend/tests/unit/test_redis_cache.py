from typing import Any, cast

import pybreaker
from redis.exceptions import RedisError

from infrastructure.cache.redis import RedisDistributedLock, RedisKVStore


class _OkClient:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def get(self, key: str) -> str:
        self.calls.append("get")
        return "hello"

    def ping(self) -> bool:
        self.calls.append("ping")
        return True

    def set(self, key: str, value: str, **_: object) -> bool | None:
        self.calls.append("set")
        return True

    def delete(self, key: str) -> None:
        self.calls.append("delete")

    def incr(self, key: str) -> int:
        self.calls.append("incr")
        return 1

    def eval(self, script: str, numkeys: int, *args: object) -> int:
        self.calls.append(f"eval:{args[0]}")
        return 1


class _FailingClient(_OkClient):
    def get(self, key: str) -> str:
        self.calls.append("get")
        raise RedisError("connection refused")


def _breaker() -> pybreaker.CircuitBreaker:
    # Large reset_timeout so the circuit stays OPEN for the whole test.
    return pybreaker.CircuitBreaker(fail_max=2, reset_timeout=100)


def test_kv_get_returns_value() -> None:
    client = _OkClient()
    store = RedisKVStore(cast(Any, client), _breaker())

    assert store.get("k") == "hello"
    assert store.healthy() is True


def test_kv_degrades_when_breaker_opens() -> None:
    client = _FailingClient()
    breaker = _breaker()
    store = RedisKVStore(cast(Any, client), breaker)

    assert store.get("k") is None  # fail 1 -> RedisError swallowed
    assert store.get("k") is None  # fail 2 -> circuit OPEN
    assert store.get("k") is None  # OPEN -> CircuitBreakerError swallowed
    assert isinstance(breaker.state, pybreaker.CircuitOpenState)
    assert store.healthy() is False


def test_lock_acquire_and_release_use_redis_commands() -> None:
    client = _OkClient()
    lock = RedisDistributedLock(cast(Any, client), _breaker())

    assert lock.acquire("lock:k", "tok", 5000) is True
    lock.release("lock:k", "tok")

    assert "set" in client.calls
    assert "eval:lock:k" in client.calls


def test_lock_contention_returns_false_not_unavailable() -> None:
    class _ContendedClient(_OkClient):
        # SET NX returns None when the key already exists (lock held).
        def set(self, key: str, value: str, **_: object) -> bool | None:
            self.calls.append("set")
            return None

    lock = RedisDistributedLock(cast(Any, _ContendedClient()), _breaker())

    assert lock.acquire("lock:k", "tok", 5000) is False


def test_lock_acquire_failure_degrades() -> None:
    class _LockFailClient(_OkClient):
        def set(self, key: str, value: str, **_: object) -> bool:
            raise OSError("network down")

    breaker = _breaker()
    lock = RedisDistributedLock(cast(Any, _LockFailClient()), breaker)

    assert lock.acquire("lock:k", "tok", 5000) is None  # fail 1 -> degraded
    assert lock.acquire("lock:k", "tok", 5000) is None  # fail 2 -> OPEN
    assert isinstance(breaker.state, pybreaker.CircuitOpenState)
