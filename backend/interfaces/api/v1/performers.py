from uuid import UUID

from fastapi import APIRouter, Depends, status

from application.services.performer_service import (
    CreatePerformer,
    DeletePerformer,
    GetPerformer,
    ListPerformers,
    UpdatePerformer,
)
from domain.interfaces.repositories.performer_repository import PerformerRepository
from infrastructure.database.models import Performer as PerformerModel
from interfaces.api.deps import get_performer_repo
from interfaces.schemas.generated import (
    Performer,
    PerformerCreateRequest,
    PerformerListResponse,
    PerformerUpdateRequest,
)

router = APIRouter(prefix="/performers", tags=["performers"])


def _to_performer_response(performer: PerformerModel) -> Performer:
    return Performer(
        id=performer.id,
        name=performer.name,
        genre=performer.genre,
        description=performer.description,
    )


@router.get("", response_model=PerformerListResponse)
def list_performers(
    search: str = "",
    genre: str = "",
    repo: PerformerRepository = Depends(get_performer_repo),
) -> PerformerListResponse:
    items, total = ListPerformers().execute(repo, search, genre)
    return PerformerListResponse(items=[_to_performer_response(p) for p in items], total=total)


@router.post("", response_model=Performer, status_code=status.HTTP_201_CREATED)
def create_performer(
    body: PerformerCreateRequest,
    repo: PerformerRepository = Depends(get_performer_repo),
) -> Performer:
    return _to_performer_response(CreatePerformer().execute(repo, body))


@router.get("/{performer_id}", response_model=Performer)
def get_performer(
    performer_id: UUID,
    repo: PerformerRepository = Depends(get_performer_repo),
) -> Performer:
    return _to_performer_response(GetPerformer().execute(repo, performer_id))


@router.put("/{performer_id}", response_model=Performer)
def update_performer(
    performer_id: UUID,
    body: PerformerUpdateRequest,
    repo: PerformerRepository = Depends(get_performer_repo),
) -> Performer:
    return _to_performer_response(UpdatePerformer().execute(repo, performer_id, body))


@router.delete("/{performer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_performer(
    performer_id: UUID,
    repo: PerformerRepository = Depends(get_performer_repo),
) -> None:
    DeletePerformer().execute(repo, performer_id)
