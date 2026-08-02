import threading
from typing import Any

import pytest
from pydantic import BaseModel

from application.services.event_cache import EventCache
from domain.interfaces.services.cache import DistributedLock, KVStore


class Payload(BaseModel):
    id: str
    value: int


class FakeKVStore:
    """In-memory KV store mirroring the ``KVStore`` port contract."""

    def __init__(self) -> None:
        self.data: dict[str, str] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> str | None:
        with self._lock:
            return self.data.get(key)

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        with self._lock:
            self.data[key] = value

    def delete(self, key: str) -> None:
        with self._lock:
            self.data.pop(key, None)

    def incr(self, key: str) -> int:
        with self._lock:
            value = int(self.data.get(key, "0")) + 1
            self.data[key] = str(value)
            return value

    def close(self) -> None:
        pass

    def healthy(self) -> bool:
        return True


class FakeLock:
    """Mutually exclusive in-process lock mirroring ``DistributedLock``."""

    def __init__(self) -> None:
        self._locks: dict[str, threading.Lock] = {}
        self._held_by: dict[str, str] = {}

    def acquire(self, key: str, token: str, ttl_ms: int) -> bool | None:
        lock = self._locks.setdefault(key, threading.Lock())
        if lock.acquire(blocking=False):
            self._held_by[key] = token
            return True
        return False

    def release(self, key: str, token: str) -> None:
        if self._held_by.get(key) == token:
            del self._held_by[key]
            self._locks[key].release()


class UnavailableLock:
    """Lock that reports the store is unreachable (e.g. Redis down)."""

    def acquire(self, key: str, token: str, ttl_ms: int) -> bool | None:
        return None

    def release(self, key: str, token: str) -> None:
        pass


def make_cache(kv: KVStore, lock: DistributedLock, **kwargs: Any) -> EventCache:
    return EventCache(kv, lock, **kwargs)


def test_second_read_hits_cache() -> None:
    kv, lock = FakeKVStore(), FakeLock()
    cache = make_cache(kv, lock)
    rebuilt: list[int] = []

    def rebuild() -> Payload:
        rebuilt.append(1)
        return Payload(id="1", value=len(rebuilt))

    first = cache.get_event_or_rebuild("e1", Payload, rebuild)
    second = cache.get_event_or_rebuild("e1", Payload, rebuild)

    assert first == second == Payload(id="1", value=1)
    assert len(rebuilt) == 1
    assert cache.stats()["detail_misses"] == 1
    assert cache.stats()["detail_hits"] == 1


def test_detail_coalesces_concurrent_rebuilds() -> None:
    kv, lock = FakeKVStore(), FakeLock()
    cache = make_cache(kv, lock)
    rebuild_count = 0
    rebuild_count_lock = threading.Lock()
    results: list[Payload] = []
    results_lock = threading.Lock()

    def rebuild() -> Payload:
        with rebuild_count_lock:
            nonlocal rebuild_count
            rebuild_count += 1
        threading.Event().wait(0.02)
        return Payload(id="1", value=1)

    def worker() -> None:
        value = cache.get_event_or_rebuild("e1", Payload, rebuild)
        with results_lock:
            results.append(value)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert rebuild_count == 1
    assert len(results) == 8
    assert all(r == Payload(id="1", value=1) for r in results)


def test_invalidate_event_drops_detail_key() -> None:
    kv, lock = FakeKVStore(), FakeLock()
    cache = make_cache(kv, lock)
    rebuilt: list[int] = []

    def rebuild() -> Payload:
        rebuilt.append(1)
        return Payload(id="1", value=len(rebuilt))

    cache.get_event_or_rebuild("e1", Payload, rebuild)
    cache.invalidate_event("e1")
    assert "events:detail:e1" not in kv.data  # dropped immediately

    cache.get_event_or_rebuild("e1", Payload, rebuild)

    assert len(rebuilt) == 2
    assert kv.data["events:detail:e1"] == '{"id":"1","value":2}'  # rebuilt fresh


def test_bump_list_changes_list_key() -> None:
    kv, lock = FakeKVStore(), FakeLock()
    cache = make_cache(kv, lock)
    rebuilt: list[int] = []

    def rebuild() -> Payload:
        rebuilt.append(1)
        return Payload(id="l", value=len(rebuilt))

    cache.get_list_or_rebuild(1, 12, Payload, rebuild)
    assert "events:list:v0:1:12" in kv.data

    cache.bump_list()
    assert kv.data["events:list:version"] == "1"
    cache.get_list_or_rebuild(1, 12, Payload, rebuild)
    # New requests read the v1 key; the v0 entry is orphaned (unreachable).
    assert kv.data["events:list:v1:1:12"] == '{"id":"l","value":2}'
    assert len(rebuilt) == 2


def test_corrupt_entry_is_self_healed() -> None:
    kv, lock = FakeKVStore(), FakeLock()
    kv.data["events:detail:e1"] = "{not valid json"
    cache = make_cache(kv, lock)
    rebuilt: list[int] = []

    def rebuild() -> Payload:
        rebuilt.append(1)
        return Payload(id="1", value=1)

    result = cache.get_event_or_rebuild("e1", Payload, rebuild)

    assert result == Payload(id="1", value=1)
    assert len(rebuilt) == 1
    # Corrupt entry dropped and replaced with a valid one.
    assert kv.data["events:detail:e1"] == '{"id":"1","value":1}'


def test_bypasses_cache_when_store_unavailable() -> None:
    kv, lock = FakeKVStore(), UnavailableLock()
    cache = make_cache(kv, lock)
    rebuilt: list[int] = []

    def rebuild() -> Payload:
        rebuilt.append(1)
        return Payload(id="1", value=1)

    result = cache.get_event_or_rebuild("e1", Payload, rebuild)

    assert result == Payload(id="1", value=1)
    assert len(rebuilt) == 1
    assert kv.data == {}  # nothing written when store is down
    assert cache.stats()["detail_misses"] == 1


def test_rebuild_error_propagates_and_is_not_cached() -> None:
    kv, lock = FakeKVStore(), FakeLock()
    cache = make_cache(kv, lock)

    def rebuild() -> Payload:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        cache.get_event_or_rebuild("e1", Payload, rebuild)

    assert kv.data == {}


def test_list_ttl_seconds_default() -> None:
    kv, lock = FakeKVStore(), FakeLock()
    cache = make_cache(kv, lock)
    assert cache.detail_ttl_seconds == 300
    assert cache.list_ttl_seconds == 60
    assert cache.lock_ttl_ms == 5000
    assert cache.wait_timeout_ms == 3000
