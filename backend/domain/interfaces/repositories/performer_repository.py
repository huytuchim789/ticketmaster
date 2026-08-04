from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from infrastructure.database.models import Performer as PerformerModel


class PerformerRepository(Protocol):
    """Port for performer persistence. Implemented by
    ``infrastructure.database.repository.performer_repository``.
    """

    def find_all(self, search: str = "", genre: str = "") -> tuple[list[PerformerModel], int]: ...

    def find_by_id(self, performer_id: str) -> PerformerModel | None: ...

    def save(self, performer: PerformerModel) -> PerformerModel: ...

    def delete(self, performer: PerformerModel) -> None: ...
