from dataclasses import dataclass

from application.exceptions import ConflictError, UnauthorizedError
from domain.interfaces.repositories.user_repository import UserRepository
from infrastructure.database.models import User as UserModel
from infrastructure.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


class EmailAlreadyExistsError(ConflictError):
    def __init__(self) -> None:
        super().__init__("Email already exists")


class InvalidCredentialsError(UnauthorizedError):
    def __init__(self) -> None:
        super().__init__("Invalid credentials")


class InvalidTokenError(UnauthorizedError):
    def __init__(self) -> None:
        super().__init__("Invalid or expired token")


@dataclass
class RegisterUser:
    def execute(
        self, repo: UserRepository, name: str, email: str, password: str
    ) -> tuple[str, UserModel]:
        if repo.find_by_email(email) is not None:
            raise EmailAlreadyExistsError()

        user = UserModel(
            email=email,
            name=name,
            password_hash=hash_password(password),
        )
        user = repo.save(user)

        token = create_access_token(str(user.id))
        return token, user


@dataclass
class LoginUser:
    def execute(self, repo: UserRepository, email: str, password: str) -> tuple[str, UserModel]:
        user = repo.find_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentialsError()

        token = create_access_token(str(user.id))
        return token, user


@dataclass
class GetCurrentUser:
    def execute(self, repo: UserRepository, token: str) -> UserModel:
        user_id = decode_access_token(token)
        if user_id is None:
            raise InvalidTokenError()
        user = repo.find_by_id(user_id)
        if user is None:
            raise InvalidTokenError()
        return user
