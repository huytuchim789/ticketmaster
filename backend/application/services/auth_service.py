from dataclasses import dataclass

from application.exceptions import ConflictError, UnauthorizedError
from domain.entities import User
from domain.interfaces.repositories.user_repository import UserRepository
from domain.interfaces.services.security import SecurityService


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
    security: SecurityService

    def execute(
        self, repo: UserRepository, name: str, email: str, password: str
    ) -> tuple[str, User]:
        if repo.find_by_email(email) is not None:
            raise EmailAlreadyExistsError()

        user = User(
            email=email,
            name=name,
            password_hash=self.security.hash_password(password),
        )
        user = repo.save(user)

        token = self.security.create_access_token(str(user.id))
        return token, user


@dataclass
class LoginUser:
    security: SecurityService

    def execute(self, repo: UserRepository, email: str, password: str) -> tuple[str, User]:
        user = repo.find_by_email(email)
        if user is None or not self.security.verify_password(password, user.password_hash):
            raise InvalidCredentialsError()

        token = self.security.create_access_token(str(user.id))
        return token, user


@dataclass
class GetCurrentUser:
    security: SecurityService

    def execute(self, repo: UserRepository, token: str) -> User:
        user_id = self.security.decode_access_token(token)
        if user_id is None:
            raise InvalidTokenError()
        user = repo.find_by_id(user_id)
        if user is None:
            raise InvalidTokenError()
        return user
