from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from infrastructure.database.models import Performer as PerformerModel


@dataclass
class PerformerRepository:
    db: Session

    def find_all(self, search: str = "", genre: str = "") -> tuple[list[PerformerModel], int]:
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
        return items, total

    def find_by_id(self, performer_id: str) -> PerformerModel | None:
        return self.db.get(PerformerModel, performer_id)

    def save(self, performer: PerformerModel) -> PerformerModel:
        self.db.add(performer)
        self.db.commit()
        self.db.refresh(performer)
        return performer

    def delete(self, performer: PerformerModel) -> None:
        self.db.delete(performer)
        self.db.commit()
