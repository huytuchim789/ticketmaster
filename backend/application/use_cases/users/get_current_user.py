from dataclasses import dataclass

from application.exceptions import UnauthorizedError
from infrastructure.database.models import User as UserModel
from infrastructure.database.repository.user_repository import UserRepository
from infrastructure.security import decode_access_token


class InvalidTokenError(UnauthorizedError):
    def __init__(self) -> None:
        super().__init__("Invalid or expired token")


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
