from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from domain.entities import Performer
from infrastructure.database.mappers import performer_to_domain
from infrastructure.database.models import Performer as PerformerModel


@dataclass
class PerformerRepository:
    db: Session

    def find_all(self, search: str = "", genre: str = "") -> tuple[list[Performer], int]:
        query = select(PerformerModel)
        count_query = select(func.count(PerformerModel.id))

        if search:
            pattern = f"%{search}%"
            condition = or_(
                PerformerModel.name.ilike(pattern),
                PerformerModel.genre.ilike(pattern),
            )
            query = query.where(condition)
            count_query = count_query.where(condition)
        if genre:
            query = query.where(func.lower(PerformerModel.genre) == genre.lower())
            count_query = count_query.where(func.lower(PerformerModel.genre) == genre.lower())

        total = self.db.execute(count_query).scalar_one()
        items = list(self.db.execute(query.order_by(PerformerModel.name)).scalars())
        return [performer_to_domain(p) for p in items], total

    def find_by_id(self, performer_id: str) -> Performer | None:
        performer = self.db.get(PerformerModel, performer_id)
        return performer_to_domain(performer) if performer is not None else None

    def save(self, performer: Performer) -> Performer:
        model = self.db.get(PerformerModel, performer.id)
        if model is None:
            model = PerformerModel(id=performer.id)
            self.db.add(model)
        model.name = performer.name
        model.genre = performer.genre
        model.description = performer.description
        self.db.commit()
        self.db.refresh(model)
        return performer_to_domain(model)

    def delete(self, performer: Performer) -> None:
        model = self.db.get(PerformerModel, performer.id)
        if model is not None:
            self.db.delete(model)
            self.db.commit()
