"""Seed the development database with venues, performers and events.

Usage:
    PYTHONPATH=. uv run python scripts/seed.py
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from infrastructure.database.models import Event, Performer, Venue
from infrastructure.database.repository.ticket_repository import TicketRepository
from infrastructure.database.session import SessionLocal


def _date(days_from_now: int, hour: int = 19) -> datetime:
    d = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    d = d + timedelta(days=days_from_now)
    return d.replace(hour=hour, minute=0, second=0, microsecond=0)


def _seat_map(vip_price: int, standard_price: int) -> dict:
    return {
        "sections": [
            {
                "name": "VIP",
                "price": vip_price,
                "rows": [{"letter": letter, "seats": 12} for letter in ["A", "B", "C", "D"]],
            },
            {
                "name": "Standard",
                "price": standard_price,
                "rows": [{"letter": letter, "seats": 16} for letter in ["E", "F", "G", "H", "I"]],
            },
        ]
    }


def seed() -> None:
    db = SessionLocal()
    try:
        if db.execute(select(Venue).limit(1)).first() is not None:
            print("Database already seeded. Skipping.")
            return

        venues = [
            Venue(
                name="Tan Binh Convention Center",
                address="1 Hoang Van Thu",
                city="Ho Chi Minh City",
                state=None,
                capacity=2000,
                seat_map=_seat_map(2000000, 800000),
            ),
            Venue(
                name="Lan Anh Stadium",
                address="56 Hoang Van Thu",
                city="Ho Chi Minh City",
                state=None,
                capacity=5000,
                seat_map=_seat_map(1500000, 600000),
            ),
            Venue(
                name="Hanoi Opera House",
                address="1 Trang Tien",
                city="Hanoi",
                state=None,
                capacity=600,
                seat_map=_seat_map(3000000, 1200000),
            ),
        ]
        db.add_all(venues)
        db.flush()

        performers = [
            Performer(
                name="Son Tung M-TP", genre="V-Pop", description="Vietnam's biggest pop star."
            ),
            Performer(name="Den Vau", genre="Hip-Hop", description="Legendary rapper from Hanoi."),
            Performer(name="My Tam", genre="V-Pop", description="Queen of Vietnamese pop."),
            Performer(name="Coldplay", genre="Rock", description="British rock band."),
            Performer(
                name="Bich Phuong", genre="V-Pop", description="Singer-songwriter from Hanoi."
            ),
            Performer(name="Suboi", genre="Hip-Hop", description="Vietnam's first female rapper."),
        ]
        db.add_all(performers)
        db.flush()

        # Core seed events (hand-authored, mirrors frontend mock data).
        events_seed = [
            Event(
                venue_id=venues[0].id,
                name="Sky Tour 2026",
                description="Son Tung M-TP brings his biggest tour ever to Saigon with 20 songs.",
                start_date=_date(14, 19),
                end_date=_date(14, 22),
                status="active",
                performers=[performers[0]],
            ),
            Event(
                venue_id=venues[1].id,
                name="Den Vau Live: Tri Thuc Me Di",
                description="A night of hip-hop poetry with one of Vietnam's greatest rappers.",
                start_date=_date(21, 20),
                end_date=_date(21, 23),
                status="active",
                performers=[performers[1], performers[5]],
            ),
            Event(
                venue_id=venues[2].id,
                name="My Tam — 25 Years of Love",
                description="Anniversary concert celebrating 25 years of My Tam's music career.",
                start_date=_date(7, 20),
                end_date=_date(7, 22),
                status="active",
                performers=[performers[2]],
            ),
            Event(
                venue_id=venues[1].id,
                name="Coldplay: Music of the Spheres",
                description="The global phenomenon finally lands in Vietnam.",
                start_date=_date(35, 19),
                end_date=_date(35, 22),
                status="sold_out",
                performers=[performers[3]],
            ),
            Event(
                venue_id=venues[0].id,
                name="Bich Phuong Acoustic Night",
                description="An intimate acoustic set with Bich Phuong.",
                start_date=_date(3, 20),
                end_date=_date(3, 22),
                status="active",
                performers=[performers[4]],
            ),
            Event(
                venue_id=venues[2].id,
                name="Classical Gala: Hanoi Symphony",
                description="A grand classical evening with the Hanoi Symphony Orchestra.",
                start_date=_date(28, 19),
                end_date=_date(28, 21),
                status="active",
                performers=[],
            ),
        ]

        # Additional randomly-generated events to reach 50 total for realistic
        # search/pagination testing (incl. the "mtp" -> "M-TP" fuzzy edge case).
        import random

        random.seed(42)
        prefixes = ["Night", "Live", "Tour", "Symphony", "Acoustic", "Festival", "Showcase"]
        venues_pool = list(venues)
        while len(events_seed) < 50:
            v = random.choice(venues_pool)
            day = random.randint(1, 60)
            hour = random.choice([18, 19, 20])
            performer = random.choice(performers)
            city = v.city
            num = "".join(str(random.randint(10, 99)) for _ in range(2))
            event_obj = Event(
                venue_id=v.id,
                name=f"{performer.name} {random.choice(prefixes)} {num}",
                description=f"A concert in {city} featuring {performer.name}.",
                start_date=_date(day, hour),
                end_date=_date(day, hour + 2 if hour <= 20 else hour + 1),
                status=random.choice(["active", "active", "active", "sold_out"]),
                performers=[performer],
            )
            events_seed.append(event_obj)

        db.add_all(events_seed)
        db.flush()
        ticket_repo = TicketRepository(db)
        for event in events_seed:
            venue = next(v for v in venues if v.id == event.venue_id)
            ticket_repo.create_for_event(event.id, venue.seat_map or {})
        db.commit()
        print(
            f"Seeded {len(venues)} venues, {len(performers)} performers, "
            f"{len(events_seed)} events with tickets."
        )
    finally:
        db.close()


if __name__ == "__main__":
    seed()
