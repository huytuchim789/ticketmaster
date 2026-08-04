from dataclasses import dataclass
from uuid import UUID

from application.exceptions import NotFoundError
from domain.entities import Performer
from domain.interfaces.repositories.performer_repository import PerformerRepository


class PerformerNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Performer not found")


@dataclass
class ListPerformers:
    def execute(
        self, repo: PerformerRepository, search: str, genre: str
    ) -> tuple[list[Performer], int]:
        return repo.find_all(search=search, genre=genre)


@dataclass
class GetPerformer:
    def execute(self, repo: PerformerRepository, performer_id: UUID) -> Performer:
        performer = repo.find_by_id(str(performer_id))
        if performer is None:
            raise PerformerNotFoundError()
        return performer


@dataclass
class CreatePerformer:
    def execute(
        self,
        repo: PerformerRepository,
        name: str,
        genre: str,
        description: str | None = None,
    ) -> Performer:
        performer = Performer(name=name, genre=genre, description=description)
        return repo.save(performer)


@dataclass
class UpdatePerformer:
    def execute(
        self,
        repo: PerformerRepository,
        performer_id: UUID,
        name: str,
        genre: str,
        description: str | None = None,
    ) -> Performer:
        performer = repo.find_by_id(str(performer_id))
        if performer is None:
            raise PerformerNotFoundError()
        performer.name = name
        performer.genre = genre
        performer.description = description
        return repo.save(performer)


@dataclass
class DeletePerformer:
    def execute(self, repo: PerformerRepository, performer_id: UUID) -> None:
        performer = repo.find_by_id(str(performer_id))
        if performer is None:
            raise PerformerNotFoundError()
        repo.delete(performer)
