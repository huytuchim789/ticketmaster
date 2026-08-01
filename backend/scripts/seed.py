"""Seed the development database with venues, performers and events.

Usage:
    PYTHONPATH=. uv run python scripts/seed.py
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from infrastructure.database.models import Event, Performer, Venue
from infrastructure.database.session import SessionLocal


def _date(days_from_now: int, hour: int = 19) -> datetime:
    d = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    d = d + timedelta(days=days_from_now)
    return d.replace(hour=hour, minute=0, second=0, microsecond=0)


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
            ),
            Venue(
                name="Lan Anh Stadium",
                address="56 Hoang Van Thu",
                city="Ho Chi Minh City",
                state=None,
                capacity=5000,
            ),
            Venue(
                name="Hanoi Opera House",
                address="1 Trang Tien",
                city="Hanoi",
                state=None,
                capacity=600,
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

        events = [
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
        db.add_all(events)
        db.commit()
        print(f"Seeded {len(venues)} venues, {len(performers)} performers, {len(events)} events.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
