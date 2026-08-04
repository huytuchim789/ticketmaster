from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from application.services.performer_service import (
    CreatePerformer,
    DeletePerformer,
    GetPerformer,
    ListPerformers,
    PerformerNotFoundError,
    UpdatePerformer,
)
from infrastructure.database.models import Performer as PerformerModel
from infrastructure.database.repository.performer_repository import PerformerRepository
from interfaces.schemas.generated import PerformerCreateRequest, PerformerUpdateRequest


def make_repo() -> Any:
    return MagicMock(spec=PerformerRepository)


def make_performer() -> PerformerModel:
    return PerformerModel(id=uuid4(), name="Singer", genre="V-Pop", description=None)


def test_list_performers_calls_repo() -> None:
    repo = make_repo()
    repo.find_all.return_value = ([make_performer()], 1)

    items, total = ListPerformers().execute(repo, "search", "v-pop")

    assert total == 1
    repo.find_all.assert_called_once_with(search="search", genre="v-pop")


def test_get_performer_success() -> None:
    repo = make_repo()
    performer = make_performer()
    repo.find_by_id.return_value = performer

    found = GetPerformer().execute(repo, performer.id)

    assert found.id == performer.id


def test_get_performer_not_found_raises() -> None:
    repo = make_repo()
    repo.find_by_id.return_value = None

    with pytest.raises(PerformerNotFoundError):
        GetPerformer().execute(repo, uuid4())


def test_create_performer_success() -> None:
    repo = make_repo()
    created = make_performer()
    repo.save.return_value = created

    body = PerformerCreateRequest(name="Singer", genre="V-Pop")
    result = CreatePerformer().execute(repo, body)

    assert result.id == created.id
    repo.save.assert_called_once()


def test_update_performer_success() -> None:
    repo = make_repo()
    performer = make_performer()
    repo.find_by_id.return_value = performer
    repo.save.return_value = performer

    body = PerformerUpdateRequest(name="New", genre="Rock", description="x")
    result = UpdatePerformer().execute(repo, performer.id, body)

    assert result.name == "New"
    assert result.genre == "Rock"


def test_update_performer_not_found_raises() -> None:
    repo = make_repo()
    repo.find_by_id.return_value = None

    body = PerformerUpdateRequest(name="New", genre="Rock")
    with pytest.raises(PerformerNotFoundError):
        UpdatePerformer().execute(repo, uuid4(), body)


def test_delete_performer_success() -> None:
    repo = make_repo()
    performer = make_performer()
    repo.find_by_id.return_value = performer

    DeletePerformer().execute(repo, performer.id)

    repo.delete.assert_called_once_with(performer)


def test_delete_performer_not_found_raises() -> None:
    repo = make_repo()
    repo.find_by_id.return_value = None

    with pytest.raises(PerformerNotFoundError):
        DeletePerformer().execute(repo, uuid4())
