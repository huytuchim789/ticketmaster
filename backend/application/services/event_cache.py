from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import TypeVar
from uuid import uuid4

from pydantic import BaseModel, ValidationError

from domain.interfaces.services.cache import DistributedLock, KVStore

logger = logging.getLogger(__name__)

M = TypeVar("M", bound=BaseModel)


class EventCache:
    """Cache-aside with request coalescing (single-flight) for event reads.

    - ``get_event_or_rebuild`` / ``get_list_or_rebuild``: only one caller
      rebuilds a missing key; concurrent callers wait for its result instead of
      stampeding the database (distributed lock).
    - Depends only on the ``KVStore``/``DistributedLock`` ports, never on a
      concrete Redis client, so it lives outside infrastructure.
    - TTLs are per-key type semantics, so they live here as constructor
      defaults rather than in environment configuration.
    """

    def __init__(
        self,
        kv: KVStore,
        lock: DistributedLock,
        detail_ttl_seconds: int = 300,
        list_ttl_seconds: int = 60,
        lock_ttl_ms: int = 5000,
        wait_timeout_ms: int = 3000,
    ) -> None:
        self._kv = kv
        self._lock = lock
        self.detail_ttl_seconds = detail_ttl_seconds
        self.list_ttl_seconds = list_ttl_seconds
        self.lock_ttl_ms = lock_ttl_ms
        self.wait_timeout_ms = wait_timeout_ms
        self._stats = {"detail_hits": 0, "detail_misses": 0, "list_hits": 0, "list_misses": 0}

    @staticmethod
    def _detail_key(event_id: str) -> str:
        return f"events:detail:{event_id}"

    def _list_version(self) -> int:
        raw = self._kv.get("events:list:version")
        if raw is None:
            return 0
        try:
            return int(raw)
        except ValueError:
            return 0

    def _list_key(self, page: int, limit: int) -> str:
        return f"events:list:v{self._list_version()}:{page}:{limit}"

    def _parse_cached(self, key: str, model_type: type[M], raw: str) -> M | None:
        """Deserialize a cache entry, treating corrupt/obsolete values as a miss
        (the entry is dropped so it can be rebuilt) instead of raising 500."""
        try:
            return model_type.model_validate_json(raw)
        except (ValidationError, ValueError):
            logger.warning("Discarding corrupt cache entry %s", key)
            self._kv.delete(key)
            return None

    def _record(self, label: str, kind: str) -> None:
        self._stats[f"{label}_{kind}"] += 1

    def _get_or_rebuild(
        self,
        key: str,
        model_type: type[M],
        ttl_seconds: int,
        rebuild: Callable[[], M],
        label: str,
    ) -> M:
        cached = self._kv.get(key)
        parsed = self._parse_cached(key, model_type, cached) if cached is not None else None
        if parsed is not None:
            self._record(label, "hits")
            return parsed

        lock_key = f"events:lock:{key}"
        token = uuid4().hex
        acquired = self._lock.acquire(lock_key, token, self.lock_ttl_ms)

        if acquired is None:
            # Store unavailable (e.g. Redis down) -> bypass cache entirely.
            self._record(label, "misses")
            return rebuild()
        if acquired:
            try:
                cached = self._kv.get(key)
                parsed = self._parse_cached(key, model_type, cached) if cached is not None else None
                if parsed is not None:
                    self._record(label, "hits")
                    return parsed
                value = rebuild()
                self._kv.set(key, value.model_dump_json(), ttl_seconds)
                self._record(label, "misses")
                return value
            finally:
                self._lock.release(lock_key, token)

        # Someone else is rebuilding; wait for their result instead of rebuilding.
        deadline = time.monotonic() + self.wait_timeout_ms / 1000.0
        while time.monotonic() < deadline:
            time.sleep(0.05)
            cached = self._kv.get(key)
            parsed = self._parse_cached(key, model_type, cached) if cached is not None else None
            if parsed is not None:
                self._record(label, "hits")
                return parsed
        self._record(label, "misses")
        return rebuild()

    def get_event_or_rebuild(
        self,
        event_id: str,
        model_type: type[M],
        rebuild: Callable[[], M],
    ) -> M:
        return self._get_or_rebuild(
            self._detail_key(event_id),
            model_type,
            self.detail_ttl_seconds,
            rebuild,
            "detail",
        )

    def get_list_or_rebuild(
        self,
        page: int,
        limit: int,
        model_type: type[M],
        rebuild: Callable[[], M],
    ) -> M:
        return self._get_or_rebuild(
            self._list_key(page, limit),
            model_type,
            self.list_ttl_seconds,
            rebuild,
            "list",
        )

    def invalidate_event(self, event_id: str) -> None:
        self._kv.delete(self._detail_key(event_id))

    def bump_list(self) -> None:
        self._kv.incr("events:list:version")

    def close(self) -> None:
        self._kv.close()

    def stats(self) -> dict[str, int]:
        return dict(self._stats)

    def healthy(self) -> bool:
        return self._kv.healthy()
