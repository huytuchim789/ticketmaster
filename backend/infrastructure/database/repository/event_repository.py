from dataclasses import dataclass
from datetime import date, datetime, time

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, selectinload

from infrastructure.database.models import Event as EventModel
from infrastructure.database.models import Performer as PerformerModel


@dataclass
class EventRepository:
    db: Session

    def find_all(
        self,
        search: str = "",
        genre: str = "",
        from_date: date | None = None,
        to_date: date | None = None,
        status: str = "active",
        page: int = 1,
        limit: int = 12,
    ) -> tuple[list[EventModel], int]:
        offset = (page - 1) * limit
        query = (
            select(EventModel)
            .outerjoin(EventModel.performers)
            .distinct()
            .offset(offset)
            .limit(limit)
        )
        count_query = select(func.count(EventModel.id.distinct())).outerjoin(EventModel.performers)

        conditions = [EventModel.status == status]

        if search:
            pattern = f"%{search}%"
            conditions.append(
                or_(
                    EventModel.name.ilike(pattern),
                    EventModel.description.ilike(pattern),
                    PerformerModel.name.ilike(pattern),
                )
            )
        if genre:
            conditions.append(func.lower(PerformerModel.genre) == genre.lower())
        if from_date:
            conditions.append(EventModel.start_date >= datetime.combine(from_date, time.min))
        if to_date:
            conditions.append(EventModel.end_date <= datetime.combine(to_date, time.max))

        query = query.where(and_(*conditions))
        count_query = count_query.where(and_(*conditions))

        total = self.db.execute(count_query).scalar_one()
        items = list(
            self.db.execute(
                query.options(selectinload(EventModel.venue)).order_by(EventModel.start_date)
            ).scalars()
        )
        return items, total

    def find_by_id(self, event_id: str) -> EventModel | None:
        return self.db.get(EventModel, event_id)

    def save(self, event: EventModel) -> EventModel:
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def replace_performers(self, event: EventModel, performers: list[PerformerModel]) -> EventModel:
        event.performers = performers
        self.db.commit()
        self.db.refresh(event)
        return event

    def delete(self, event: EventModel) -> None:
        self.db.delete(event)
        self.db.commit()
