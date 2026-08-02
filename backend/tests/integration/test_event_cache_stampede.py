import threading
from collections.abc import Callable, Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from application.services.event_cache import EventCache
from infrastructure.database.models import Event, Venue
from interfaces.api.deps import get_db, get_event_cache
from main import app
from tests.unit.test_event_cache import FakeKVStore, FakeLock


class CountingKVStore(FakeKVStore):
    """FakeKVStore that also counts how many times each key was written."""

    def __init__(self) -> None:
        super().__init__()
        self.sets: dict[str, int] = {}

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        super().set(key, value, ttl_seconds)
        self.sets[key] = self.sets.get(key, 0) + 1


def _future(hours: int = 2) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


@pytest.fixture()
def stampede_client(
    db_session: Session,
) -> Generator[tuple[TestClient, EventCache, CountingKVStore], None, None]:
    kv = CountingKVStore()
    cache = EventCache(kv, FakeLock())

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    def override_get_event_cache() -> EventCache:
        return cache

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_event_cache] = override_get_event_cache
    try:
        with TestClient(app) as client:
            yield client, cache, kv
    finally:
        app.dependency_overrides.clear()


def _run_concurrent(n: int, fn: Callable[[], None]) -> None:
    barrier = threading.Barrier(n)

    def wrapped() -> None:
        barrier.wait()
        fn()

    threads = [threading.Thread(target=wrapped) for _ in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


def _seed_event(db_session: Session) -> str:
    venue = Venue(name="Stadium", address="1 ABC", city="HCM", capacity=1000)
    db_session.add(venue)
    db_session.flush()
    event = Event(
        venue_id=venue.id,
        name="Concert",
        description="desc",
        start_date=_future(2),
        end_date=_future(5),
        status="active",
    )
    db_session.add(event)
    db_session.flush()
    return str(event.id)


def test_stampede_detail_single_rebuild(
    stampede_client: tuple[TestClient, EventCache, CountingKVStore],
    db_session: Session,
) -> None:
    client, cache, kv = stampede_client
    eid = _seed_event(db_session)
    key = f"events:detail:{eid}"
    results: list[tuple[int, dict[str, object]]] = []
    results_lock = threading.Lock()

    def worker() -> None:
        resp = client.get(f"/api/v1/events/{eid}")
        with results_lock:
            results.append((resp.status_code, resp.json()))

    _run_concurrent(20, worker)

    assert kv.sets[key] == 1  # exactly one rebuild wrote the cache
    assert all(status == 200 for status, _ in results)
    bodies = [body for _, body in results]
    assert all(b == bodies[0] for b in bodies)

    stats = cache.stats()
    assert stats["detail_misses"] == 1
    assert stats["detail_hits"] == 19


def test_stampede_list_single_rebuild(
    stampede_client: tuple[TestClient, EventCache, CountingKVStore],
    db_session: Session,
) -> None:
    client, cache, kv = stampede_client
    _seed_event(db_session)
    key = "events:list:v0:1:12"
    results: list[int] = []
    results_lock = threading.Lock()

    def worker() -> None:
        resp = client.get("/api/v1/events")
        with results_lock:
            results.append(resp.status_code)

    _run_concurrent(20, worker)

    assert kv.sets[key] == 1  # exactly one rebuild wrote the cache
    assert all(status == 200 for status in results)

    stats = cache.stats()
    assert stats["list_misses"] == 1
    assert stats["list_hits"] == 19
