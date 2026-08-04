from datetime import UTC, datetime, timedelta

import jwt

from infrastructure.config import settings
from infrastructure.security import SecurityService

security = SecurityService()


def test_hash_and_verify_password_roundtrip() -> None:
    password = "super-secret"
    password_hash = security.hash_password(password)
    assert password_hash != password
    assert security.verify_password(password, password_hash)


def test_verify_password_rejects_wrong_password() -> None:
    password_hash = security.hash_password("correct")
    assert not security.verify_password("wrong", password_hash)


def test_create_and_decode_token_roundtrip() -> None:
    user_id = "123e4567-e89b-12d3-a456-426614174000"
    token = security.create_access_token(user_id)
    assert security.decode_access_token(token) == user_id


def test_decode_token_returns_none_for_garbage() -> None:
    assert security.decode_access_token("not-a-jwt") is None


def test_decode_token_returns_none_for_expired() -> None:
    expired_payload = {
        "sub": "123e4567-e89b-12d3-a456-426614174000",
        "exp": datetime.now(UTC) - timedelta(minutes=5),
    }
    token = jwt.encode(expired_payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    assert security.decode_access_token(token) is None
