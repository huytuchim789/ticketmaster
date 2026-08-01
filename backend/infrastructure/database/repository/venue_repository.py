from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from infrastructure.database.models import Venue as VenueModel


@dataclass
class VenueRepository:
    db: Session

    def find_all(self, search: str = "") -> tuple[list[VenueModel], int]:
        query = select(VenueModel)
        count_query = select(func.count(VenueModel.id))

        if search:
            pattern = f"%{search}%"
            condition = or_(
                VenueModel.name.ilike(pattern),
                VenueModel.city.ilike(pattern),
            )
            query = query.where(condition)
            count_query = count_query.where(condition)

        total = self.db.execute(count_query).scalar_one()
        items = list(self.db.execute(query.order_by(VenueModel.name)).scalars())
        return items, total

    def find_by_id(self, venue_id: str) -> VenueModel | None:
        return self.db.get(VenueModel, venue_id)

    def save(self, venue: VenueModel) -> VenueModel:
        self.db.add(venue)
        self.db.commit()
        self.db.refresh(venue)
        return venue

    def delete(self, venue: VenueModel) -> None:
        self.db.delete(venue)
        self.db.commit()
