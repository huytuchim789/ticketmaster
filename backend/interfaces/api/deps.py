from collections.abc import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from application.services.event_cache import EventCache
from application.use_cases.users import GetCurrentUser
from domain.interfaces.services.cache import DistributedLock, KVStore
from domain.interfaces.services.seat_bus import SeatEventBus
from infrastructure.cache import NoopDistributedLock, NoopKVStore, build_redis_adapters
from infrastructure.config import settings
from infrastructure.database.models import User as UserModel
from infrastructure.database.repository.booking_repository import BookingRepository
from infrastructure.database.repository.event_repository import EventRepository
from infrastructure.database.repository.performer_repository import PerformerRepository
from infrastructure.database.repository.ticket_repository import TicketRepository
from infrastructure.database.repository.user_repository import UserRepository
from infrastructure.database.repository.venue_repository import VenueRepository
from infrastructure.database.session import SessionLocal
from infrastructure.events import build_seat_event_bus
from infrastructure.external.stripe import StripeClient

_bearer_scheme = HTTPBearer(auto_error=False)

_event_cache: EventCache | None = None
_seat_event_bus: SeatEventBus | None = None


def get_event_cache() -> EventCache:
    """Composition root: build the Redis-backed event cache once per process."""
    global _event_cache
    if _event_cache is None:
        kv: KVStore
        lock: DistributedLock
        if settings.redis_url:
            kv, lock = build_redis_adapters(settings.redis_url)
        else:
            kv, lock = NoopKVStore(), NoopDistributedLock()
        _event_cache = EventCache(kv, lock)
    return _event_cache


def close_event_cache() -> None:
    global _event_cache
    if _event_cache is not None:
        _event_cache.close()
        _event_cache = None


def get_seat_event_bus() -> SeatEventBus:
    """Composition root: build the Redis-backed seat event bus once per process."""
    global _seat_event_bus
    if _seat_event_bus is None:
        _seat_event_bus = build_seat_event_bus(settings.redis_url)
    return _seat_event_bus


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_user_repo(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


def get_venue_repo(db: Session = Depends(get_db)) -> VenueRepository:
    return VenueRepository(db)


def get_performer_repo(db: Session = Depends(get_db)) -> PerformerRepository:
    return PerformerRepository(db)


def get_event_repo(db: Session = Depends(get_db)) -> EventRepository:
    return EventRepository(db)


def get_ticket_repo(db: Session = Depends(get_db)) -> TicketRepository:
    return TicketRepository(db)


def get_booking_repo(db: Session = Depends(get_db)) -> BookingRepository:
    return BookingRepository(db)


def get_stripe_client() -> StripeClient:
    return StripeClient()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    repo: UserRepository = Depends(get_user_repo),
) -> UserModel:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
        )
    return GetCurrentUser().execute(repo, credentials.credentials)
