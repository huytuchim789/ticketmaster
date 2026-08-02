from typing import Protocol


class KVStore(Protocol):
    """Port for a key/value store. Implemented by Redis in infrastructure."""

    def get(self, key: str) -> str | None: ...

    def set(self, key: str, value: str, ttl_seconds: int) -> None: ...

    def delete(self, key: str) -> None: ...

    def incr(self, key: str) -> int: ...

    def close(self) -> None: ...

    def healthy(self) -> bool: ...


class DistributedLock(Protocol):
    """Port for a distributed lock. Implemented by Redis ``SET NX PX`` + Lua.

    ``acquire`` returns ``True`` when the caller owns the lock, ``False`` when
    it is held by someone else and ``None`` when the store is unavailable.
    """

    def acquire(self, key: str, token: str, ttl_ms: int) -> bool | None: ...

    def release(self, key: str, token: str) -> None: ...
