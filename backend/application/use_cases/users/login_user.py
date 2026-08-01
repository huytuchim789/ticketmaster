from dataclasses import dataclass

from application.exceptions import UnauthorizedError
from infrastructure.database.models import User as UserModel
from infrastructure.database.repository.user_repository import UserRepository
from infrastructure.security import create_access_token, verify_password


class InvalidCredentialsError(UnauthorizedError):
    def __init__(self) -> None:
        super().__init__("Invalid credentials")


@dataclass
class LoginUser:
    def execute(self, repo: UserRepository, email: str, password: str) -> tuple[str, UserModel]:
        user = repo.find_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentialsError()

        token = create_access_token(str(user.id))
        return token, user
