class NoopKVStore:
    """KV store that does nothing; used when Redis is not configured so the
    event cache simply falls back to direct database access."""

    def get(self, key: str) -> str | None:
        return None

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        pass

    def delete(self, key: str) -> None:
        pass

    def incr(self, key: str) -> int:
        return 0

    def close(self) -> None:
        pass

    def healthy(self) -> bool:
        return False


class NoopDistributedLock:
    def acquire(self, key: str, token: str, ttl_ms: int) -> bool | None:
        return None

    def release(self, key: str, token: str) -> None:
        pass
