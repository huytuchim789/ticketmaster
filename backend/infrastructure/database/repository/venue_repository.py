from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from domain.entities import Venue
from infrastructure.database.mappers import venue_to_domain
from infrastructure.database.models import Venue as VenueModel


@dataclass
class VenueRepository:
    db: Session

    def find_all(self, search: str = "") -> tuple[list[Venue], int]:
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
        return [venue_to_domain(v) for v in items], total

    def find_by_id(self, venue_id: str) -> Venue | None:
        venue = self.db.get(VenueModel, venue_id)
        return venue_to_domain(venue) if venue is not None else None

    def save(self, venue: Venue) -> Venue:
        model = self.db.get(VenueModel, venue.id)
        if model is None:
            model = VenueModel(id=venue.id)
            self.db.add(model)
        model.name = venue.name
        model.address = venue.address
        model.city = venue.city
        model.state = venue.state
        model.capacity = venue.capacity
        model.seat_map = venue.seat_map
        self.db.commit()
        self.db.refresh(model)
        return venue_to_domain(model)

    def delete(self, venue: Venue) -> None:
        model = self.db.get(VenueModel, venue.id)
        if model is not None:
            self.db.delete(model)
            self.db.commit()
