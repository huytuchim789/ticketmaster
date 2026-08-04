from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from application.services.venue_service import (
    CreateVenue,
    DeleteVenue,
    GetVenue,
    ListVenues,
    UpdateVenue,
    VenueNotFoundError,
)
from domain.entities import Venue
from domain.interfaces.repositories.venue_repository import VenueRepository


def make_repo() -> Any:
    return MagicMock(spec=VenueRepository)


def make_seat_map() -> dict:
    return {"sections": [{"name": "VIP", "price": 1000, "rows": [{"letter": "A", "seats": 2}]}]}


def make_venue() -> Venue:
    return Venue(
        id=uuid4(),
        name="Stadium",
        address="1 ABC",
        city="HCM",
        state=None,
        capacity=1000,
    )


def test_list_venues_calls_repo() -> None:
    repo = make_repo()
    repo.find_all.return_value = ([make_venue()], 1)

    items, total = ListVenues().execute(repo, "search")

    assert total == 1
    repo.find_all.assert_called_once_with(search="search")


def test_get_venue_success() -> None:
    repo = make_repo()
    venue = make_venue()
    repo.find_by_id.return_value = venue

    found = GetVenue().execute(repo, venue.id)

    assert found.id == venue.id


def test_get_venue_not_found_raises() -> None:
    repo = make_repo()
    repo.find_by_id.return_value = None

    with pytest.raises(VenueNotFoundError):
        GetVenue().execute(repo, uuid4())


def test_create_venue_success() -> None:
    repo = make_repo()
    created = make_venue()
    repo.save.return_value = created

    seat_map = make_seat_map()
    result = CreateVenue().execute(repo, "Stadium", "1 ABC", "HCM", 1000, None, seat_map)

    assert result.id == created.id
    repo.save.assert_called_once()
    assert repo.save.call_args.args[0].seat_map == seat_map


def test_update_venue_success() -> None:
    repo = make_repo()
    venue = make_venue()
    repo.find_by_id.return_value = venue
    repo.save.return_value = venue

    seat_map = make_seat_map()
    result = UpdateVenue().execute(repo, venue.id, "New", "2 XYZ", "HN", 500, None, seat_map)

    assert result.name == "New"
    assert result.capacity == 500
    assert venue.seat_map == seat_map


def test_update_venue_not_found_raises() -> None:
    repo = make_repo()
    repo.find_by_id.return_value = None

    with pytest.raises(VenueNotFoundError):
        UpdateVenue().execute(repo, uuid4(), "New", "2 XYZ", "HN", 500, None, None)


def test_delete_venue_success() -> None:
    repo = make_repo()
    venue = make_venue()
    repo.find_by_id.return_value = venue

    DeleteVenue().execute(repo, venue.id)

    repo.delete.assert_called_once_with(venue)


def test_delete_venue_not_found_raises() -> None:
    repo = make_repo()
    repo.find_by_id.return_value = None

    with pytest.raises(VenueNotFoundError):
        DeleteVenue().execute(repo, uuid4())
