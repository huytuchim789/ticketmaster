from dataclasses import dataclass
from uuid import UUID

from application.exceptions import NotFoundError
from domain.interfaces.repositories.performer_repository import PerformerRepository
from infrastructure.database.models import Performer as PerformerModel
from interfaces.schemas.generated import PerformerCreateRequest, PerformerUpdateRequest


class PerformerNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Performer not found")


@dataclass
class ListPerformers:
    def execute(
        self, repo: PerformerRepository, search: str, genre: str
    ) -> tuple[list[PerformerModel], int]:
        return repo.find_all(search=search, genre=genre)


@dataclass
class GetPerformer:
    def execute(self, repo: PerformerRepository, performer_id: UUID) -> PerformerModel:
        performer = repo.find_by_id(str(performer_id))
        if performer is None:
            raise PerformerNotFoundError()
        return performer


@dataclass
class CreatePerformer:
    def execute(self, repo: PerformerRepository, body: PerformerCreateRequest) -> PerformerModel:
        performer = PerformerModel(
            name=body.name,
            genre=body.genre,
            description=body.description,
        )
        return repo.save(performer)


@dataclass
class UpdatePerformer:
    def execute(
        self, repo: PerformerRepository, performer_id: UUID, body: PerformerUpdateRequest
    ) -> PerformerModel:
        performer = repo.find_by_id(str(performer_id))
        if performer is None:
            raise PerformerNotFoundError()
        performer.name = body.name
        performer.genre = body.genre
        performer.description = body.description
        return repo.save(performer)


@dataclass
class DeletePerformer:
    def execute(self, repo: PerformerRepository, performer_id: UUID) -> None:
        performer = repo.find_by_id(str(performer_id))
        if performer is None:
            raise PerformerNotFoundError()
        repo.delete(performer)
