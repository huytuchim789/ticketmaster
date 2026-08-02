from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from application.services.event_cache import EventCache
from infrastructure.database.models import Performer, Venue
from interfaces.api.deps import get_db, get_event_cache
from main import app
from tests.unit.test_event_cache import FakeKVStore, FakeLock


def _future(hours: int = 2) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


def _payload(
    venue_id: str, performer_ids: list[str] | None = None, **overrides: object
) -> dict[str, object]:
    base: dict[str, object] = {
        "venueId": venue_id,
        "name": "Concert",
        "description": "desc",
        "startDate": _future(2).isoformat(),
        "endDate": _future(5).isoformat(),
        "performerIds": performer_ids or [],
    }
    base.update(overrides)
    return base


@pytest.fixture()
def cache_client(db_session: Session) -> Generator[tuple[TestClient, FakeKVStore], None, None]:
    kv = FakeKVStore()
    cache = EventCache(kv, FakeLock())

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    def override_get_event_cache() -> EventCache:
        return cache

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_event_cache] = override_get_event_cache
    try:
        with TestClient(app) as client:
            yield client, kv
    finally:
        app.dependency_overrides.clear()


def _create_venue_performer(db_session: Session) -> tuple[Venue, Performer]:
    venue = Venue(name="Stadium", address="1 ABC", city="HCM", capacity=1000)
    performer = Performer(name="Singer", genre="V-Pop")
    db_session.add_all([venue, performer])
    db_session.flush()
    return venue, performer


def _create_event_via_api(client: TestClient, venue_id: str, performer_ids: list[str]) -> str:
    resp = client.post(
        "/api/v1/events",
        json=_payload(venue_id, performer_ids),
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def test_get_event_detail_is_cached(cache_client, db_session) -> None:
    client, kv = cache_client
    venue, performer = _create_venue_performer(db_session)
    event_id = _create_event_via_api(client, str(venue.id), [str(performer.id)])
    key = f"events:detail:{event_id}"

    first = client.get(f"/api/v1/events/{event_id}")
    second = client.get(f"/api/v1/events/{event_id}")

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert key in kv.data
    assert second.headers["cache-control"] == "public, max-age=300"


def test_update_invalidates_detail_and_bumps_list(cache_client, db_session) -> None:
    client, kv = cache_client
    venue, performer = _create_venue_performer(db_session)
    event_id = _create_event_via_api(client, str(venue.id), [str(performer.id)])
    key = f"events:detail:{event_id}"

    client.get(f"/api/v1/events/{event_id}")
    assert key in kv.data
    version_before = kv.data["events:list:version"]

    resp = client.put(
        f"/api/v1/events/{event_id}",
        json=_payload(str(venue.id), [str(performer.id)], name="Updated Concert"),
    )
    assert resp.status_code == 200
    assert key not in kv.data
    assert kv.data["events:list:version"] > version_before


def test_delete_invalidates_detail(cache_client, db_session) -> None:
    client, kv = cache_client
    venue, performer = _create_venue_performer(db_session)
    event_id = _create_event_via_api(client, str(venue.id), [str(performer.id)])
    key = f"events:detail:{event_id}"

    client.get(f"/api/v1/events/{event_id}")
    assert key in kv.data

    resp = client.delete(f"/api/v1/events/{event_id}")
    assert resp.status_code == 204
    assert key not in kv.data


def test_list_cached_only_without_filters(cache_client, db_session) -> None:
    client, kv = cache_client
    venue, performer = _create_venue_performer(db_session)
    _create_event_via_api(client, str(venue.id), [str(performer.id)])

    no_filter = client.get("/api/v1/events")
    assert no_filter.status_code == 200
    assert no_filter.headers["cache-control"] == "public, max-age=60"
    list_keys = [k for k in kv.data if k.startswith("events:list:v")]
    assert list_keys

    client.get("/api/v1/events", params={"search": "pop"})
    assert [k for k in kv.data if k.startswith("events:list:v")] == list_keys
