from sqlalchemy.orm import Session

from infrastructure.database.models import User as UserModel
from infrastructure.database.repository.user_repository import UserRepository
from infrastructure.security import hash_password


def _make_user(email: str) -> UserModel:
    return UserModel(email=email, name="Repo User", password_hash=hash_password("secret"))


def test_save_assigns_id_and_commits(
    db_session: Session, user_repo: UserRepository
) -> None:
    user = user_repo.save(_make_user("save@example.com"))
    assert user.id is not None


def test_find_by_email_roundtrip(db_session: Session, user_repo: UserRepository) -> None:
    user_repo.save(_make_user("find-email@example.com"))
    found = user_repo.find_by_email("find-email@example.com")
    assert found is not None
    assert found.email == "find-email@example.com"


def test_find_by_email_missing_returns_none(
    db_session: Session, user_repo: UserRepository
) -> None:
    assert user_repo.find_by_email("nobody@example.com") is None


def test_find_by_id_roundtrip(db_session: Session, user_repo: UserRepository) -> None:
    saved = user_repo.save(_make_user("find-id@example.com"))
    found = user_repo.find_by_id(str(saved.id))
    assert found is not None
    assert found.id == saved.id


def test_find_by_id_missing_returns_none(
    db_session: Session, user_repo: UserRepository
) -> None:
    assert user_repo.find_by_id("00000000-0000-0000-0000-000000000000") is None
