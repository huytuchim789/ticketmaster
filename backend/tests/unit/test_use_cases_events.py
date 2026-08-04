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
from infrastructure.database.models import Event as EventModel
from infrastructure.database.models import Performer as PerformerModel
from infrastructure.database.models import Venue as VenueModel
from infrastructure.database.repository.event_repository import EventRepository
from infrastructure.database.repository.performer_repository import PerformerRepository
from infrastructure.database.repository.ticket_repository import TicketRepository
from infrastructure.database.repository.venue_repository import VenueRepository
from interfaces.schemas.generated import EventCreateRequest, EventUpdateRequest, Status


def make_event_repo() -> Any:
    return MagicMock(spec=EventRepository)


def make_performer_repo() -> Any:
    return MagicMock(spec=PerformerRepository)


def make_venue_repo() -> Any:
    return MagicMock(spec=VenueRepository)


def make_ticket_repo() -> Any:
    return MagicMock(spec=TicketRepository)


def make_venue() -> VenueModel:
    return VenueModel(
        id=uuid4(),
        name="Venue",
        address="addr",
        city="City",
        capacity=100,
        seat_map={
            "sections": [{"name": "VIP", "price": 1000, "rows": [{"letter": "A", "seats": 2}]}]
        },
    )


def make_event(status: str = "active") -> EventModel:
    return EventModel(
        id=uuid4(),
        venue_id=uuid4(),
        name="Concert",
        description="desc",
        start_date="2026-09-01T19:00:00Z",
        end_date="2026-09-01T22:00:00Z",
        status=status,
    )


def make_performer() -> PerformerModel:
    return PerformerModel(id=uuid4(), name="Singer", genre="V-Pop")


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

    body = EventCreateRequest(
        venueId=venue.id,
        name="Concert",
        description="desc",
        startDate="2026-09-01T19:00:00Z",
        endDate="2026-09-01T22:00:00Z",
        performerIds=[performer.id],
    )
    result = CreateEvent().execute(event_repo, performer_repo, venue_repo, ticket_repo, body)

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

    body = EventCreateRequest(
        venueId=uuid4(),
        name="Concert",
        description="desc",
        startDate="2026-09-01T19:00:00Z",
        endDate="2026-09-01T22:00:00Z",
        performerIds=[performer.id],
    )
    with pytest.raises(EventConflictError):
        CreateEvent().execute(event_repo, performer_repo, venue_repo, ticket_repo, body)

    event_repo.save.assert_not_called()
    ticket_repo.create_for_event.assert_not_called()


def test_create_event_missing_performer_raises() -> None:
    event_repo = make_event_repo()
    performer_repo = make_performer_repo()
    venue_repo = make_venue_repo()
    ticket_repo = make_ticket_repo()
    performer_repo.find_by_id.return_value = None

    body = EventCreateRequest(
        venueId=uuid4(),
        name="Concert",
        description="desc",
        startDate="2026-09-01T19:00:00Z",
        endDate="2026-09-01T22:00:00Z",
        performerIds=[uuid4()],
    )
    with pytest.raises(EventConflictError):
        CreateEvent().execute(event_repo, performer_repo, venue_repo, ticket_repo, body)

    event_repo.save.assert_not_called()
    venue_repo.find_by_id.assert_not_called()


def test_update_event_success() -> None:
    event_repo = make_event_repo()
    performer_repo = make_performer_repo()
    event = make_event()
    event_repo.find_by_id.return_value = event
    performer = make_performer()
    performer_repo.find_by_id.return_value = performer
    event_repo.replace_performers.return_value = event

    body = EventUpdateRequest(
        venueId=uuid4(),
        name="New",
        description="new",
        startDate="2026-10-01T19:00:00Z",
        endDate="2026-10-01T22:00:00Z",
        status=Status.sold_out,
        performerIds=[performer.id],
    )
    result = UpdateEvent().execute(event_repo, performer_repo, event.id, body)

    assert result.id == event.id
    assert event.status == "sold_out"
    event_repo.replace_performers.assert_called_once()


def test_update_event_not_found_raises() -> None:
    event_repo = make_event_repo()
    event_repo.find_by_id.return_value = None

    body = EventUpdateRequest(
        venueId=uuid4(),
        name="New",
        description="new",
        startDate="2026-10-01T19:00:00Z",
        endDate="2026-10-01T22:00:00Z",
        performerIds=[],
    )
    with pytest.raises(EventNotFoundError):
        UpdateEvent().execute(event_repo, make_performer_repo(), uuid4(), body)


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
