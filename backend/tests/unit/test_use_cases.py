from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from application.services.auth_service import (
    EmailAlreadyExistsError,
    GetCurrentUser,
    InvalidCredentialsError,
    InvalidTokenError,
    LoginUser,
    RegisterUser,
)
from domain.entities import User
from domain.interfaces.repositories.user_repository import UserRepository
from infrastructure.security import SecurityService

security = SecurityService()


def make_repo() -> Any:
    return MagicMock(spec=UserRepository)


def make_user(email: str = "jane@example.com", password: str = "secret123") -> User:
    return User(
        id=uuid4(),
        email=email,
        name="Jane",
        password_hash=security.hash_password(password),
    )


def test_register_user_success() -> None:
    repo = make_repo()
    repo.find_by_email.return_value = None
    saved_user = make_user()
    repo.save.return_value = saved_user

    token, user = RegisterUser(security).execute(repo, "Jane", "jane@example.com", "secret123")

    assert token
    assert user.id == saved_user.id
    assert user.email == "jane@example.com"
    repo.find_by_email.assert_called_once_with("jane@example.com")
    repo.save.assert_called_once()


def test_register_user_duplicate_email_raises() -> None:
    repo = make_repo()
    repo.find_by_email.return_value = make_user()

    with pytest.raises(EmailAlreadyExistsError):
        RegisterUser(security).execute(repo, "Jane", "jane@example.com", "secret123")

    repo.save.assert_not_called()


def test_login_user_success() -> None:
    repo = make_repo()
    repo.find_by_email.return_value = make_user(password="secret123")

    token, user = LoginUser(security).execute(repo, "jane@example.com", "secret123")

    assert token
    assert user.email == "jane@example.com"
    repo.find_by_email.assert_called_once_with("jane@example.com")


def test_login_user_wrong_password_raises() -> None:
    repo = make_repo()
    repo.find_by_email.return_value = make_user(password="correct")

    with pytest.raises(InvalidCredentialsError):
        LoginUser(security).execute(repo, "jane@example.com", "wrongpass")


def test_login_user_unknown_email_raises() -> None:
    repo = make_repo()
    repo.find_by_email.return_value = None

    with pytest.raises(InvalidCredentialsError):
        LoginUser(security).execute(repo, "ghost@example.com", "secret123")


def test_get_current_user_success() -> None:
    repo = make_repo()
    user = make_user()
    repo.find_by_id.return_value = user

    found = GetCurrentUser(security).execute(repo, security.create_access_token(str(user.id)))

    assert found.id == user.id
    repo.find_by_id.assert_called_once_with(str(user.id))


def test_get_current_user_invalid_token_raises() -> None:
    with pytest.raises(InvalidTokenError):
        GetCurrentUser(security).execute(make_repo(), "garbage-token")
