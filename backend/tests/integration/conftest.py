from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import Session

from application.services.event_cache import EventCache
from infrastructure.cache import NoopDistributedLock, NoopKVStore
from infrastructure.config import settings
from infrastructure.database import models  # noqa: F401
from infrastructure.database.base import Base
from infrastructure.database.repository.user_repository import UserRepository
from interfaces.api.deps import get_db, get_event_cache
from main import app

TEST_DB_NAME = "ticketmaster_test"


def _test_db_url() -> URL:
    url = make_url(settings.database_url)
    return url.set(database=TEST_DB_NAME)


@pytest.fixture(scope="session", autouse=True)
def _ensure_test_db() -> Generator[None, None, None]:
    admin_url = make_url(settings.database_url).set(database="postgres")
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT", pool_pre_ping=True)
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": TEST_DB_NAME},
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    admin_engine.dispose()
    yield


@pytest.fixture(scope="session")
def test_engine() -> Generator:
    engine = create_engine(_test_db_url())
    # Drop first so schema drift (new columns/tables from later migrations)
    # never leaves the test DB stale across runs.
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    # Full-text + fuzzy search (pg_trgm) mirror the production extension/index.
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
        conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_events_name_trgm_idx "
                "ON events USING GIN (name gin_trgm_ops)"
            )
        )
        conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_events_name_trgm_lower "
                "ON events USING GIN (lower(name) gin_trgm_ops)"
            )
        )
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(test_engine) -> Generator[Session, None, None]:
    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture()
def user_repo(db_session: Session) -> UserRepository:
    return UserRepository(db_session)


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    def override_get_event_cache() -> EventCache:
        # Tests never touch Redis: cache is a no-op passthrough.
        return EventCache(NoopKVStore(), NoopDistributedLock())

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_event_cache] = override_get_event_cache
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
