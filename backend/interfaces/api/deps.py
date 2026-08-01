from collections.abc import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from application.use_cases.users import GetCurrentUser
from infrastructure.database.models import User as UserModel
from infrastructure.database.repository.event_repository import EventRepository
from infrastructure.database.repository.performer_repository import PerformerRepository
from infrastructure.database.repository.user_repository import UserRepository
from infrastructure.database.repository.venue_repository import VenueRepository
from infrastructure.database.session import SessionLocal

_bearer_scheme = HTTPBearer(auto_error=False)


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
