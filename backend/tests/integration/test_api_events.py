from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from infrastructure.database.models import Event, Performer, Venue


def _future(hours: int = 2) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


def _payload(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "venueId": "00000000-0000-0000-0000-000000000000",
        "name": "Concert",
        "description": "desc",
        "startDate": _future(2).isoformat(),
        "endDate": _future(5).isoformat(),
        "performerIds": [],
    }
    base.update(overrides)
    return base


def test_list_events_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/events")
    assert resp.status_code == 200
    body = resp.json()
    assert body["items"] == []
    assert body["total"] == 0
    assert body["page"] == 1
    assert body["limit"] == 12
    assert body["hasMore"] is False


def test_list_events_pagination(client: TestClient, db_session) -> None:
    venue = Venue(name="Stadium", address="1 ABC", city="HCM", capacity=1000)
    db_session.add(venue)
    db_session.flush()

    events = [
        Event(
            venue_id=venue.id,
            name=f"Event {i}",
            description=f"d{i}",
            start_date=_future(i + 1),
            end_date=_future(i + 2),
            status="active",
        )
        for i in range(5)
    ]
    db_session.add_all(events)
    db_session.flush()

    page1 = client.get("/api/v1/events", params={"limit": 2, "page": 1}).json()
    assert page1["total"] == 5
    assert page1["page"] == 1
    assert page1["limit"] == 2
    assert page1["hasMore"] is True
    assert len(page1["items"]) == 2
    assert [e["name"] for e in page1["items"]] == ["Event 0", "Event 1"]

    page3 = client.get("/api/v1/events", params={"limit": 2, "page": 3}).json()
    assert page3["page"] == 3
    assert page3["hasMore"] is False
    assert len(page3["items"]) == 1
    assert page3["items"][0]["name"] == "Event 4"

    page6 = client.get("/api/v1/events", params={"limit": 2, "page": 6}).json()
    assert page6["items"] == []
    assert page6["hasMore"] is False


def test_create_and_get_event(client: TestClient, db_session) -> None:
    venue = Venue(name="Stadium", address="1 ABC", city="HCM", capacity=1000)
    performer = Performer(name="Singer", genre="V-Pop")
    db_session.add_all([venue, performer])
    db_session.flush()

    payload = _payload(
        venueId=str(venue.id),
        performerIds=[str(performer.id)],
    )
    resp = client.post("/api/v1/events", json=payload)
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "Concert"
    assert body["status"] == "active"
    assert body["venue"]["name"] == "Stadium"
    assert [p["name"] for p in body["performers"]] == ["Singer"]

    got = client.get(f"/api/v1/events/{body['id']}")
    assert got.status_code == 200
    assert got.json()["id"] == body["id"]


def test_list_events_filters(client: TestClient, db_session) -> None:
    venue = Venue(name="Stadium", address="1 ABC", city="HCM", capacity=1000)
    hiphop = Performer(name="Rapper", genre="Hip-Hop")
    pop = Performer(name="Singer", genre="V-Pop")
    db_session.add_all([venue, hiphop, pop])
    db_session.flush()

    db_session.add_all(
        [
            Event(
                venue_id=venue.id,
                name="Hip Night",
                description="a",
                start_date=_future(2),
                end_date=_future(5),
                status="active",
                performers=[hiphop],
            ),
            Event(
                venue_id=venue.id,
                name="Pop Night",
                description="b",
                start_date=_future(3),
                end_date=_future(6),
                status="active",
                performers=[pop],
            ),
            Event(
                venue_id=venue.id,
                name="Sold Out",
                description="c",
                start_date=_future(1),
                end_date=_future(4),
                status="sold_out",
                performers=[hiphop],
            ),
        ]
    )
    db_session.flush()

    all_active = client.get("/api/v1/events").json()
    assert all_active["total"] == 2

    by_genre = client.get("/api/v1/events", params={"genre": "hip-hop"}).json()
    assert by_genre["total"] == 1
    assert by_genre["items"][0]["name"] == "Hip Night"

    by_search = client.get("/api/v1/events", params={"search": "pop"}).json()
    assert by_search["total"] == 1
    assert by_search["items"][0]["name"] == "Pop Night"


def test_update_event_replaces_performers(client: TestClient, db_session) -> None:
    venue = Venue(name="Stadium", address="1 ABC", city="HCM", capacity=1000)
    a = Performer(name="A", genre="Rock")
    b = Performer(name="B", genre="Rock")
    db_session.add_all([venue, a, b])
    db_session.flush()
    event = Event(
        venue_id=venue.id,
        name="Old",
        description="old",
        start_date=_future(2),
        end_date=_future(5),
        status="active",
        performers=[a],
    )
    db_session.add(event)
    db_session.flush()

    resp = client.put(
        f"/api/v1/events/{event.id}",
        json=_payload(venueId=str(venue.id), name="New", performerIds=[str(b.id)]),
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "New"
    assert [p["name"] for p in resp.json()["performers"]] == ["B"]


def test_delete_event(client: TestClient, db_session) -> None:
    venue = Venue(name="Stadium", address="1 ABC", city="HCM", capacity=1000)
    db_session.add(venue)
    db_session.flush()
    event = Event(
        venue_id=venue.id,
        name="Gone",
        description="d",
        start_date=_future(2),
        end_date=_future(5),
        status="active",
    )
    db_session.add(event)
    db_session.flush()

    resp = client.delete(f"/api/v1/events/{event.id}")
    assert resp.status_code == 204

    got = client.get(f"/api/v1/events/{event.id}")
    assert got.status_code == 404


def test_event_not_found(client: TestClient) -> None:
    missing = "00000000-0000-0000-0000-000000000000"
    assert client.get(f"/api/v1/events/{missing}").status_code == 404
    assert client.put(f"/api/v1/events/{missing}", json=_payload()).status_code == 404
    assert client.delete(f"/api/v1/events/{missing}").status_code == 404


def test_venues_crud(client: TestClient, db_session) -> None:
    created = client.post(
        "/api/v1/venues",
        json={"name": "Stadium", "address": "1 ABC", "city": "HCM", "capacity": 1000},
    )
    assert created.status_code == 201
    body = created.json()
    vid = body["id"]

    got = client.get(f"/api/v1/venues/{vid}")
    assert got.status_code == 200
    assert got.json()["name"] == "Stadium"

    updated = client.put(
        f"/api/v1/venues/{vid}",
        json={"name": "Arena", "address": "2 XYZ", "city": "HN", "capacity": 500},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Arena"

    listed = client.get("/api/v1/venues").json()
    assert listed["total"] == 1

    deleted = client.delete(f"/api/v1/venues/{vid}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/venues/{vid}").status_code == 404


def test_performers_crud(client: TestClient, db_session) -> None:
    created = client.post(
        "/api/v1/performers",
        json={"name": "Singer", "genre": "V-Pop"},
    )
    assert created.status_code == 201
    pid = created.json()["id"]

    got = client.get(f"/api/v1/performers/{pid}")
    assert got.status_code == 200
    assert got.json()["name"] == "Singer"

    updated = client.put(
        f"/api/v1/performers/{pid}",
        json={"name": "Rapper", "genre": "Hip-Hop", "description": "x"},
    )
    assert updated.status_code == 200
    assert updated.json()["genre"] == "Hip-Hop"

    listed = client.get("/api/v1/performers", params={"genre": "hip-hop"}).json()
    assert listed["total"] == 1

    deleted = client.delete(f"/api/v1/performers/{pid}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/performers/{pid}").status_code == 404
