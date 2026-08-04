from dataclasses import dataclass
from datetime import date, datetime, time
from typing import cast

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.orm import Session, selectinload

from domain.entities import Event, Performer
from infrastructure.database.mappers import event_to_domain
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
    ) -> tuple[list[Event], int]:
        offset = (page - 1) * limit
        query = select(EventModel).offset(offset).limit(limit)
        count_query = select(func.count(EventModel.id)).where(EventModel.status == status)

        conditions: list = [EventModel.status == status]
        search_rank = None

        if search:
            ts_query = func.plainto_tsquery("simple", search)
            # Full-text match (uses GIN index ix_events_terms_gin_idx)
            ft_cond = EventModel.terms.op("@@")(ts_query)
            # Fuzzy fallback via pg_trgm word_similarity (uses GIN index
            # ix_events_name_trgm_lower). Case-insensitive; <% matches the query
            # against a word inside the name (so long names do not dilute the
            # trigram similarity).
            # The <% operator compares against pg_trgm.word_similarity_threshold
            # (default 0.6, too strict for typos); relax it for this transaction.
            self.db.execute(text("SET LOCAL pg_trgm.word_similarity_threshold = 0.3"))
            trgm_cond = func.lower(search).op("<%")(func.lower(EventModel.name))
            conditions.append(or_(ft_cond, trgm_cond))
            search_rank = func.ts_rank_cd(EventModel.terms, ts_query).label("rank")

        if genre:
            conditions.append(
                EventModel.performers.any(func.lower(PerformerModel.genre) == func.lower(genre))
            )
        if from_date:
            conditions.append(EventModel.start_date >= datetime.combine(from_date, time.min))
        if to_date:
            conditions.append(EventModel.end_date <= datetime.combine(to_date, time.max))

        query = query.where(and_(*conditions))
        count_query = count_query.where(and_(*conditions))

        if search_rank is not None:
            query = query.add_columns(search_rank).order_by(
                text("rank DESC"), EventModel.start_date
            )
        else:
            query = query.order_by(EventModel.start_date)

        total = self.db.execute(count_query).scalar_one()
        result = self.db.execute(
            query.options(selectinload(EventModel.venue), selectinload(EventModel.performers))
        ).scalars()
        items = cast(list[EventModel], list(result))
        return [event_to_domain(e) for e in items], total

    def find_by_id(self, event_id: str) -> Event | None:
        event = self.db.get(EventModel, event_id)
        return event_to_domain(event) if event is not None else None

    def save(self, event: Event) -> Event:
        model = self.db.get(EventModel, event.id)
        if model is None:
            model = EventModel(id=event.id)
            self.db.add(model)
        model.venue_id = event.venue_id
        model.name = event.name
        model.description = event.description
        model.start_date = event.start_date
        model.end_date = event.end_date
        model.status = event.status
        model.performers = self._resolve_performers(event.performers)
        self.db.commit()
        self.db.refresh(model)
        return event_to_domain(model)

    def add_and_flush(self, event: Event) -> None:
        model = EventModel(
            id=event.id,
            venue_id=event.venue_id,
            name=event.name,
            description=event.description,
            start_date=event.start_date,
            end_date=event.end_date,
            status=event.status,
            performers=self._resolve_performers(event.performers),
        )
        self.db.add(model)
        self.db.flush()

    def _resolve_performers(self, performers: list[Performer]) -> list[PerformerModel]:
        if not performers:
            return []
        ids = [p.id for p in performers]
        return list(self.db.query(PerformerModel).filter(PerformerModel.id.in_(ids)))

    def replace_performers(self, event: Event, performers: list[Performer]) -> Event:
        model = self.db.get(EventModel, event.id)
        if model is None:
            raise ValueError(f"Event {event.id} not found")
        model.performers = self._resolve_performers(performers)
        self.db.commit()
        self.db.refresh(model)
        return event_to_domain(model)

    def delete(self, event: Event) -> None:
        model = self.db.get(EventModel, event.id)
        if model is not None:
            self.db.delete(model)
            self.db.commit()
