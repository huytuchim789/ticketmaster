from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest

from application.services.event_service import (
    CreateEvent,
    DeleteEvent,
    EventConflictError,
    EventNotFoundError,
    GetEvent,
    ListEvents,
    UpdateEvent,
)
from domain.entities import Event, Performer, Venue
from domain.interfaces.repositories.event_repository import EventRepository
from domain.interfaces.repositories.performer_repository import PerformerRepository
from domain.interfaces.repositories.ticket_repository import TicketRepository
from domain.interfaces.repositories.venue_repository import VenueRepository


def make_event_repo() -> Any:
    return MagicMock(spec=EventRepository)


def make_performer_repo() -> Any:
    return MagicMock(spec=PerformerRepository)


def make_venue_repo() -> Any:
    return MagicMock(spec=VenueRepository)


def make_ticket_repo() -> Any:
    return MagicMock(spec=TicketRepository)


def make_venue() -> Venue:
    return Venue(
        id=uuid4(),
        name="Venue",
        address="addr",
        city="City",
        capacity=100,
        seat_map={
            "sections": [{"name": "VIP", "price": 1000, "rows": [{"letter": "A", "seats": 2}]}]
        },
    )


def make_event(status: str = "active") -> Event:
    now = datetime.now(UTC)
    return Event(
        id=uuid4(),
        venue_id=uuid4(),
        name="Concert",
        description="desc",
        start_date=now,
        end_date=now + timedelta(hours=3),
        status=status,
    )


def make_performer() -> Performer:
    return Performer(id=uuid4(), name="Singer", genre="V-Pop")


def make_window() -> tuple[Any, Any]:
    now = datetime.now(UTC)
    return now, now + timedelta(hours=3)


def test_list_events_calls_repo() -> None:
    repo = make_event_repo()
    repo.find_all.return_value = ([make_event()], 1)

    items, total = ListEvents().execute(repo, "search", "v-pop", None, None, page=2, limit=12)

    assert total == 1
    repo.find_all.assert_called_once_with(
        search="search",
        genre="v-pop",
        from_date=None,
        to_date=None,
        page=2,
        limit=12,
    )


def test_get_event_success() -> None:
    repo = make_event_repo()
    event = make_event()
    repo.find_by_id.return_value = event

    found = GetEvent().execute(repo, event.id)

    assert found.id == event.id


def test_get_event_not_found_raises() -> None:
    repo = make_event_repo()
    repo.find_by_id.return_value = None

    with pytest.raises(EventNotFoundError):
        GetEvent().execute(repo, uuid4())


def test_create_event_success() -> None:
    event_repo = make_event_repo()
    performer_repo = make_performer_repo()
    venue_repo = make_venue_repo()
    ticket_repo = make_ticket_repo()
    performer = make_performer()
    performer_repo.find_by_id.return_value = performer
    venue = make_venue()
    venue_repo.find_by_id.return_value = venue
    created = make_event()
    event_repo.save.return_value = created
    event_repo.add_and_flush.side_effect = lambda event: setattr(event, "id", uuid4())

    start, end = make_window()
    result = CreateEvent().execute(
        event_repo,
        performer_repo,
        venue_repo,
        ticket_repo,
        venue.id,
        "Concert",
        "desc",
        start,
        end,
        "active",
        [performer.id],
    )

    assert result.id == created.id
    performer_repo.find_by_id.assert_called_once_with(str(performer.id))
    venue_repo.find_by_id.assert_called_once_with(str(venue.id))
    assert ticket_repo.create_for_event.call_count == 1
    event_id_arg, seat_map_arg = ticket_repo.create_for_event.call_args.args
    assert isinstance(event_id_arg, UUID)
    assert seat_map_arg == venue.seat_map


def test_create_event_missing_venue_raises() -> None:
    event_repo = make_event_repo()
    performer_repo = make_performer_repo()
    venue_repo = make_venue_repo()
    ticket_repo = make_ticket_repo()
    performer = make_performer()
    performer_repo.find_by_id.return_value = performer
    venue_repo.find_by_id.return_value = None

    start, end = make_window()
    with pytest.raises(EventConflictError):
        CreateEvent().execute(
            event_repo,
            performer_repo,
            venue_repo,
            ticket_repo,
            uuid4(),
            "Concert",
            "desc",
            start,
            end,
            "active",
            [performer.id],
        )

    event_repo.save.assert_not_called()
    ticket_repo.create_for_event.assert_not_called()


def test_create_event_missing_performer_raises() -> None:
    event_repo = make_event_repo()
    performer_repo = make_performer_repo()
    venue_repo = make_venue_repo()
    ticket_repo = make_ticket_repo()
    performer_repo.find_by_id.return_value = None

    start, end = make_window()
    with pytest.raises(EventConflictError):
        CreateEvent().execute(
            event_repo,
            performer_repo,
            venue_repo,
            ticket_repo,
            uuid4(),
            "Concert",
            "desc",
            start,
            end,
            "active",
            [uuid4()],
        )

    event_repo.save.assert_not_called()
    venue_repo.find_by_id.assert_not_called()


def test_update_event_success() -> None:
    event_repo = make_event_repo()
    performer_repo = make_performer_repo()
    event = make_event()
    event_repo.find_by_id.return_value = event
    performer = make_performer()
    performer_repo.find_by_id.return_value = performer
    event_repo.save.return_value = event

    start, end = make_window()
    result = UpdateEvent().execute(
        event_repo,
        performer_repo,
        event.id,
        uuid4(),
        "New",
        "new",
        start,
        end,
        "sold_out",
        [performer.id],
    )

    assert result.id == event.id
    assert event.status == "sold_out"
    event_repo.save.assert_called_once()


def test_update_event_not_found_raises() -> None:
    event_repo = make_event_repo()
    event_repo.find_by_id.return_value = None

    start, end = make_window()
    with pytest.raises(EventNotFoundError):
        UpdateEvent().execute(
            event_repo,
            make_performer_repo(),
            uuid4(),
            uuid4(),
            "New",
            "new",
            start,
            end,
            "active",
            [],
        )


def test_delete_event_success() -> None:
    repo = make_event_repo()
    event = make_event()
    repo.find_by_id.return_value = event

    DeleteEvent().execute(repo, event.id)

    repo.delete.assert_called_once_with(event)


def test_delete_event_not_found_raises() -> None:
    repo = make_event_repo()
    repo.find_by_id.return_value = None

    with pytest.raises(EventNotFoundError):
        DeleteEvent().execute(repo, uuid4())
