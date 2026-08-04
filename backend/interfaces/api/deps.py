from collections.abc import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from application.services.auth_service import GetCurrentUser
from application.services.event_cache import EventCache
from domain.entities import User
from domain.interfaces.repositories.booking_repository import BookingRepository
from domain.interfaces.repositories.event_repository import EventRepository
from domain.interfaces.repositories.performer_repository import PerformerRepository
from domain.interfaces.repositories.ticket_repository import TicketRepository
from domain.interfaces.repositories.user_repository import UserRepository
from domain.interfaces.repositories.venue_repository import VenueRepository
from domain.interfaces.services.cache import DistributedLock, KVStore
from domain.interfaces.services.payment import PaymentGateway
from domain.interfaces.services.seat_bus import SeatEventBus
from domain.interfaces.services.security import SecurityService
from infrastructure.cache import NoopDistributedLock, NoopKVStore, build_redis_adapters
from infrastructure.config import settings
from infrastructure.database.repository.booking_repository import (
    BookingRepository as BookingRepositoryImpl,
)
from infrastructure.database.repository.event_repository import (
    EventRepository as EventRepositoryImpl,
)
from infrastructure.database.repository.performer_repository import (
    PerformerRepository as PerformerRepositoryImpl,
)
from infrastructure.database.repository.ticket_repository import (
    TicketRepository as TicketRepositoryImpl,
)
from infrastructure.database.repository.user_repository import UserRepository as UserRepositoryImpl
from infrastructure.database.repository.venue_repository import (
    VenueRepository as VenueRepositoryImpl,
)
from infrastructure.database.session import SessionLocal
from infrastructure.events import build_seat_event_bus
from infrastructure.external.stripe import StripeClient
from infrastructure.security import SecurityService as SecurityServiceImpl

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
    return UserRepositoryImpl(db)


def get_venue_repo(db: Session = Depends(get_db)) -> VenueRepository:
    return VenueRepositoryImpl(db)


def get_performer_repo(db: Session = Depends(get_db)) -> PerformerRepository:
    return PerformerRepositoryImpl(db)


def get_event_repo(db: Session = Depends(get_db)) -> EventRepository:
    return EventRepositoryImpl(db)


def get_ticket_repo(db: Session = Depends(get_db)) -> TicketRepository:
    return TicketRepositoryImpl(db)


def get_booking_repo(db: Session = Depends(get_db)) -> BookingRepository:
    return BookingRepositoryImpl(db)


def get_stripe_client() -> PaymentGateway:
    return StripeClient()


def get_security_service() -> SecurityService:
    return SecurityServiceImpl()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    repo: UserRepository = Depends(get_user_repo),
    security: SecurityService = Depends(get_security_service),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
        )
    return GetCurrentUser(security).execute(repo, credentials.credentials)
