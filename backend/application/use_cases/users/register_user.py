from dataclasses import dataclass

from application.exceptions import ConflictError
from infrastructure.database.models import User as UserModel
from infrastructure.database.repository.user_repository import UserRepository
from infrastructure.security import create_access_token, hash_password


class EmailAlreadyExistsError(ConflictError):
    def __init__(self) -> None:
        super().__init__("Email already exists")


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
